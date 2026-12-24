#!/usr/bin/env python3
"""Where does CellCharter's K scan spend its time, and what is enough data to fit it?

Xenium mouse brain (public 10x section, ~160k cells, no reference labels): PCA-10 latent
(stand-in for scVI) -> Delaunay graph -> 3-hop ring means -> full-covariance GMM.
Compared with the full fit: random subsample; random subsample with the same k-means/EM
settings is the baseline any cleverer compression has to beat; k-means micro-clusters
with exact second moments (EM on sufficient statistics); spatially contiguous
micro-regions with the same moments.
Gate fixed before running, for every K: median ARI to full fits >= the seed-to-seed ARI
of full fits - 0.02, mean log-likelihood gap <= seed-to-seed SD (or 0.05 nats), >=10x
faster including prediction. A compression is only interesting if it beats random
subsampling at equal time.
"""
import argparse, time
import h5py, numpy as np, pandas as pd, scipy.sparse as sps
from pathlib import Path
from scipy.spatial import Delaunay
from sklearn.cluster import KMeans, MiniBatchKMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score as ari
from sklearn.mixture import GaussianMixture
from sklearn.mixture._gaussian_mixture import _compute_precision_cholesky, _estimate_log_gaussian_prob
from threadpoolctl import threadpool_limits


def prepare(h5, cells, cache):
    if Path(cache).exists():
        d = np.load(cache); return d["F"], d["xy"]
    T = {}; t = time.perf_counter()
    with h5py.File(h5) as f:
        m = f["matrix"]; X = sps.csc_matrix((m["data"][:], m["indices"][:], m["indptr"][:]), shape=m["shape"][:]).T.tocsr().astype(np.float32)
        X = X[:, np.flatnonzero(m["features/feature_type"][:] == b"Gene Expression")]
    c = pd.read_csv(cells); xy = c[["x_centroid", "y_centroid"]].to_numpy(float); n = np.asarray(X.sum(1)).ravel(); k = n >= 10; X, xy, n = X[k], xy[k], n[k]
    X = np.log1p(sps.diags(np.median(n) / n) @ X); T["load+norm"] = time.perf_counter() - t; t = time.perf_counter()
    z = PCA(10, svd_solver="covariance_eigh").fit_transform(X.toarray()).astype(np.float32); T["pca"] = time.perf_counter() - t; t = time.perf_counter()
    s = Delaunay(xy).simplices; e = np.unique(np.sort(np.vstack([s[:, [0, 1]], s[:, [1, 2]], s[:, [0, 2]]]), 1), axis=0)
    d = np.linalg.norm(xy[e[:, 0]] - xy[e[:, 1]], axis=1); e = e[d <= np.percentile(d, 99)]
    A = sps.csr_matrix((np.ones(2 * len(e), bool), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(xy),) * 2)
    T["graph"] = time.perf_counter() - t; t = time.perf_counter()
    hop = A.copy(); seen = (A + sps.identity(len(xy), dtype=bool, format="csr")).astype(bool); B = [z]
    for l in range(3):
        if l: hop = (hop @ A) > seen; seen = seen + hop
        W = hop.astype(np.float32); g = np.asarray(W.sum(1)).ravel(); B.append(sps.diags(np.where(g > 0, 1 / np.maximum(g, 1), 0).astype(np.float32)) @ W @ z)
    T["aggregate"] = time.perf_counter() - t; F = np.hstack(B).astype(np.float64)
    print("preprocess seconds", {k: round(v, 2) for k, v in T.items()}, F.shape, flush=True); np.savez(cache, F=F, xy=xy); return F, xy


def moments(F, lab):
    o = np.argsort(lab, kind="stable"); u, s = np.unique(lab[o], return_index=True); n = np.diff(np.r_[s, len(o)]); G = F[o]
    m = np.add.reduceat(G, s) / n[:, None]; C = np.stack([(g - a).T @ (g - a) / len(g) for g, a in zip(np.split(G, s[1:]), m)]); return n.astype(float), m, C


def squashed_em(n, m, C, K, seed, it=200, tol=1e-3):
    """EM for a GMM on micro-cluster (count, mean, covariance) triplets; lower-bounds the full likelihood."""
    d = m.shape[1]; lab = KMeans(K, n_init=1, random_state=seed).fit_predict(m, sample_weight=n); R = np.eye(K)[lab]; old = -np.inf; Cf = C.reshape(len(C), -1)
    for _ in range(it):
        w = R * n[:, None]; N = w.sum(0) + 1e-9; mu = w.T @ m / N[:, None]
        S = np.stack([(w[:, k][:, None] * (m - mu[k])).T @ (m - mu[k]) + (w[:, k] @ Cf).reshape(d, d) for k in range(K)]) / N[:, None, None] + 1e-6 * np.eye(d)
        P = _compute_precision_cholesky(S, "full"); prec = np.einsum("kij,klj->kil", P, P).reshape(K, -1)
        L = _estimate_log_gaussian_prob(m, mu, P, "full") - 0.5 * Cf @ prec.T + np.log(N / N.sum()); a = L.max(1, keepdims=True)
        ll = a[:, 0] + np.log(np.exp(L - a).sum(1)); R = np.exp(L - ll[:, None]); q = n @ ll / n.sum()
        if q - old < tol: break
        old = q
    g = GaussianMixture(K); g.weights_, g.means_, g.covariances_, g.precisions_cholesky_ = N / N.sum(), mu, S, P; return g


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--h5", required=True); ap.add_argument("--cells", required=True); ap.add_argument("--cache", required=True)
    ap.add_argument("--k", type=int, required=True); ap.add_argument("--seeds", type=int, default=5); ap.add_argument("--out"); a = ap.parse_args()
    F, xy = prepare(a.h5, a.cells, a.cache)
    if a.k == 0: return
    rows, full = [], []; gm = lambda s: GaussianMixture(a.k, reg_covar=1e-6, tol=1e-3, max_iter=200, random_state=s)
    with threadpool_limits(2):
        for s in range(a.seeds):
            t = time.perf_counter(); g = gm(s).fit(F); f = time.perf_counter() - t; p = g.predict(F); full.append(p)
            rows.append(dict(method="full", M=len(F), seed=s, fit_s=f, total_s=time.perf_counter() - t, ll=g.score(F), labels=p))
        comp = {}
        for M in (1000, 4000):
            t = time.perf_counter(); comp["kmeans_moments", M] = (*moments(F, MiniBatchKMeans(M, n_init=1, max_iter=10, batch_size=8192, random_state=0).fit_predict(F)), time.perf_counter() - t)
            t = time.perf_counter(); r = np.ptp(xy, axis=0); h = np.sqrt(r.prod() / M); q = ((xy - xy.min(0)) // h).astype(int); comp["spatial_moments", M] = (*moments(F, q[:, 0] * 100000 + q[:, 1]), time.perf_counter() - t)
        for s in range(a.seeds):
            for M in (1000, 4000, 16000):
                i = np.random.default_rng(s).choice(len(F), M, replace=False); t = time.perf_counter(); g = gm(s).fit(F[i]); f = time.perf_counter() - t; p = g.predict(F)
                rows.append(dict(method="random", M=M, seed=s, fit_s=f, total_s=time.perf_counter() - t, ll=g.score(F), labels=p))
            for (nm, M), (n, m, C, tc) in comp.items():
                t = time.perf_counter(); g = squashed_em(n, m, C, a.k, s); f = time.perf_counter() - t; p = g.predict(F)
                rows.append(dict(method=nm, M=M, seed=s, fit_s=f, total_s=time.perf_counter() - t, compress_s=tc, ll=g.score(F), labels=p))
    for r in rows:
        r["ari_full"] = np.median([ari(q, r["labels"]) for j, q in enumerate(full) if not (r["method"] == "full" and j == r["seed"])]); del r["labels"]; r["K"] = a.k
    pd.DataFrame(rows).to_csv(a.out, sep="\t", index=False)


if __name__ == "__main__":
    main()
