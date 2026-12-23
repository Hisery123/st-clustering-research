#!/usr/bin/env python3
"""Exploratory candidate ranking on osmFISH (already-seen development sample).

NOT the CellCharter baseline: the latent is PCA-10 of log-normalised counts, not
scVI, and the Delaunay graph is built with SciPy (99th-percentile trim as in
cc.gr.remove_long_links). Purpose: discard weak candidates before asking for a
run on the frozen scVI embedding. Fixed before the first run:
  variants  VARIANTS below; bandwidths = median 1-hop distance, no tuning
  seeds     20 GMM k-means seeds, paired across variants
  screen    keep a candidate only if its median paired delta ARI vs `mean`
            is >= +0.02 with >=14/20 wins, AND it beats its shuffled control
Follow-up (added after round 1, --variants): window_random, window_worst, mean_L4 controls.
Round 3: precision / precision_shuffled, native depth and --thin (synthetic depth heterogeneity).
Reference labels are used for scoring only.
"""
import argparse, warnings
from pathlib import Path
import h5py, numpy as np, pandas as pd, scipy.sparse as sps
from scipy.spatial import Delaunay
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score
from sklearn.mixture import GaussianMixture
from threadpoolctl import threadpool_limits
from edge_aware_aggregation_pilot import ring_matrices, row_normalise

VARIANTS = ("mean", "mean_var", "distance", "self_sim", "self_sim_shuffled",
            "context_sim", "context_sim_shuffled", "kuwahara", "composition")


def graph(xy):
    t = Delaunay(xy).simplices
    e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [0, 2]]])
    e = np.unique(np.sort(e, 1), axis=0)
    d = np.linalg.norm(xy[e[:, 0]] - xy[e[:, 1]], axis=1)
    e = e[d <= np.percentile(d, 99)]
    r, c = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]
    return sps.csr_matrix((np.ones(len(r)), (r, c)), shape=(len(xy),) * 2)


def sim_weights(ring, f, h, rng=None):
    c = ring.tocoo()
    w = np.exp(-((f[c.row] - f[c.col]) ** 2).sum(1) / (2 * h * h))
    if rng is not None:
        w = rng.permutation(w)
    return sps.csr_matrix((w, (c.row, c.col)), shape=ring.shape)


def median_edge(ring, f):
    c = ring.tocoo()
    return float(np.median(np.linalg.norm(f[c.row] - f[c.col], axis=1)))


def features(name, z, xy, rings, seed=0, depth=None):
    rng = np.random.default_rng(seed)
    if name.startswith("precision"):
        # Inverse-variance style weight for a random-effects model var_j = tau^2 + s^2/n_j with
        # s^2/tau^2 fixed to the median depth (no tuning): w_j = n_j / (n_j + median n).
        w = depth / (depth + np.median(depth))
        if name.endswith("shuffled"):
            w = rng.permutation(w)
        return np.hstack([z] + [row_normalise(r @ sps.diags(w)) @ z for r in rings])
    means = [row_normalise(r) @ z for r in rings]
    if name in ("mean", "mean_L4"):  # mean_L4: one extra hop, matches the enlarged receptive field
        return np.hstack([z] + means)
    if name == "mean_var":
        return np.hstack([z] + [b for r, m in zip(rings, means) for b in (m, row_normalise(r) @ (z * z) - m * m)])
    if name == "composition":
        s = np.eye(20)[KMeans(20, n_init=5, random_state=seed).fit_predict(z)]
        blocks = np.hstack([s] + [row_normalise(r) @ s for r in rings])
        return PCA(40, random_state=0).fit_transform(blocks)
    if name.startswith("window_") or name == "kuwahara":
        # Each cell borrows ring means from the most homogeneous window that contains it.
        win = row_normalise(rings[0] + sps.eye(len(z)))
        var = (win @ (z * z) - (win @ z) ** 2).sum(1)
        n = (rings[0] + sps.eye(len(z))).tocsr()
        score = {"window_random": rng.random(len(z)), "window_worst": -var}.get(name, var)
        best = np.array([n.indices[a:b][np.argmin(score[n.indices[a:b]])] for a, b in zip(n.indptr[:-1], n.indptr[1:])])
        return np.hstack([z] + [m[best] for m in means])
    if name == "distance":
        ref = xy
    elif name.startswith("self_sim"):
        ref = z
    else:  # context similarity: compare neighbourhood profiles, not cell identity
        ref = row_normalise(rings[0] + rings[1] + sps.eye(len(z))) @ z
    h = median_edge(rings[0], ref)
    return np.hstack([z] + [row_normalise(sim_weights(r, ref, h, rng if name.endswith("shuffled") else None)) @ z for r in rings])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--loom", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--dedup", action="store_true", help="drop exact duplicate coordinate+count records")
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--pca", type=int, default=10)
    ap.add_argument("--thin", type=int, default=0, help="if >0: seed for binomial thinning of a random half of cells to 10%% depth")
    ap.add_argument("--variants", default=",".join(VARIANTS))
    a = ap.parse_args()
    with h5py.File(a.loom) as f:
        X = f["matrix"][:].T.astype(float)
        ca = {k: f["col_attrs"][k][:] for k in ("X", "Y", "Region", "Valid")}
    y = np.array([s.decode() if isinstance(s, bytes) else str(s) for s in ca["Region"]])
    xy = np.c_[ca["X"], ca["Y"]].astype(float)
    keep = (ca["Valid"].astype(int) == 1) & (y != "Excluded")
    X, xy, y = X[keep], xy[keep], y[keep]
    if a.dedup:
        _, i = np.unique(np.c_[xy, X], axis=0, return_index=True); i.sort()
        X, xy, y = X[i], xy[i], y[i]
    if a.thin:
        r = np.random.default_rng(a.thin)
        rate = np.where(r.random(len(X)) < 0.5, 0.1, 1.0)
        X = r.binomial(np.rint(X).astype(int), rate[:, None]).astype(float)
    depth = X.sum(1)
    lib = X.sum(1, keepdims=True); lib[lib == 0] = 1
    z = PCA(a.pca, random_state=0).fit_transform(np.log1p(X / lib * np.median(lib)))
    all_rings = ring_matrices(graph(xy), 4)
    rings = all_rings[:3]
    c = rings[0].tocoo()
    boundary = np.bincount(c.row, weights=(y[c.row] != y[c.col]), minlength=len(y)) > 0
    k = len(np.unique(y))
    print(f"n={len(y)} k={k} isolated={(np.diff(rings[0].indptr) == 0).sum()} boundary={boundary.sum()}", flush=True)
    rows = []
    for v in a.variants.split(","):
        for s in range(a.seeds):
            F = features(v, z, xy, all_rings if v == "mean_L4" else rings, s, depth)
            with threadpool_limits(1), warnings.catch_warnings():
                warnings.simplefilter("ignore")
                p = GaussianMixture(k, covariance_type="full", reg_covar=1e-6, tol=1e-3, max_iter=200, random_state=s).fit_predict(F)
            rows.append(dict(variant=v, seed=s, ARI=adjusted_rand_score(y, p), NMI=normalized_mutual_info_score(y, p),
                             boundary_ARI=adjusted_rand_score(y[boundary], p[boundary]), interior_ARI=adjusted_rand_score(y[~boundary], p[~boundary])))
        print(v, "done", flush=True)
    d = pd.DataFrame(rows); d.to_csv(a.out, sep="\t", index=False)
    b = d[d.variant == "mean"].set_index("seed")
    t = []
    for v, g in d.groupby("variant", sort=False):
        g = g.set_index("seed"); r = dict(variant=v)
        for m in ("ARI", "NMI", "boundary_ARI", "interior_ARI"):
            r[m] = g[m].median(); r["d_" + m] = (g[m] - b[m]).median()
        r["ARI_wins"] = int((g.ARI > b.ARI).sum()); r["ARI_sd"] = g.ARI.std(); t.append(r)
    t = pd.DataFrame(t); t.to_csv(Path(a.out).with_suffix(".summary.tsv"), sep="\t", index=False)
    print(t.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
