#!/usr/bin/env python3
"""PWA-1: precision-weighted neighbourhood aggregation for CellCharter (development pilot).

train   scVI exactly as SACCELERATOR CellCharter.py (n_latent=10, min_counts=3, seed),
        but also keeps the posterior variance that the official script discards.
        --thin T (>0) first thins a random half of the cells to 10% depth.
fit     ring means with cell weights, then the same sklearn full-covariance GMM.
score   reads reference labels; the only step that does.

Weights (fixed, no tuning), for neighbour j with posterior variance v_j (mean over dims)
and between-cell latent variance tau2:  w_j = 1 / (tau2 + v_j).
"""
import argparse, json
from pathlib import Path
import numpy as np, pandas as pd, scipy.sparse as sps
from edge_aware_aggregation_pilot import build_graph, ring_matrices, row_normalise

VARIANTS = ("mean", "posterior_precision", "posterior_shuffled", "depth_precision")


def train(a):
    import anndata as ad, scanpy as sc, scipy.io, scvi
    obs = pd.read_table(a.observations, index_col=0); var = pd.read_table(a.features, index_col=0)
    xy = pd.read_table(a.coordinates, index_col=0).iloc[:, :2].loc[obs.index].to_numpy(float)
    X = sps.csr_matrix(scipy.io.mmread(a.matrix))
    for m, axis in ((obs, 0), (var, 1)):
        if "selected" in m:
            k = m["selected"].astype(str).str.lower().eq("true").to_numpy()
            if axis == 0: X, obs, xy = X[k], obs[k], xy[k]
            else: X, var = X[:, k], var[k]
    X = X.toarray()
    # Exact duplicate records (same coordinates AND counts) are kept once.
    _, i = np.unique(np.c_[xy, X], axis=0, return_index=True); i.sort()
    n_dup = len(X) - len(i); X, obs, xy = X[i], obs.iloc[i], xy[i]
    if a.thin:
        r = np.random.default_rng(a.thin)
        X = r.binomial(np.rint(X).astype(int), np.where(r.random(len(X)) < 0.5, 0.1, 1.0)[:, None])
    k = X.sum(1) > 0; n_empty = int((~k).sum()); X, obs, xy = X[k], obs[k], xy[k]
    adata = ad.AnnData(sps.csr_matrix(X.astype(np.float32)), obs=obs[[]].copy(), var=var[[]].copy())
    sc.pp.filter_genes(adata, min_counts=3); adata.layers["counts"] = adata.X.copy()
    if adata.n_vars > 2000: raise SystemExit("More than 2000 genes: add the official HVG step first")
    scvi.settings.seed = a.seed
    scvi.model.SCVI.setup_anndata(adata, layer="counts")
    model = scvi.model.SCVI(adata, n_latent=10); model.train(early_stopping=True, enable_progress_bar=False)
    z, v = model.get_latent_representation(return_dist=True)
    np.savez(Path(a.out) / "latent.npz", z=z, v=v, depth=X.sum(1), xy=xy, ids=np.array(obs.index, str))
    print(json.dumps(dict(thin=a.thin, n=len(z), duplicates_removed=n_dup, empty_removed=n_empty, genes=adata.n_vars)))


def fit(a):
    from sklearn.mixture import GaussianMixture
    from threadpoolctl import threadpool_limits
    d = np.load(a.latent); z, v = d["z"].astype(float), d["v"].astype(float).mean(1); depth = d["depth"].astype(float)
    rings = ring_matrices(build_graph(d["xy"]), 3)
    if a.variant == "mean": w = np.ones(len(z))
    elif a.variant == "depth_precision": w = depth / (depth + np.median(depth))
    else: w = 1 / (z.var(0).mean() + v)
    out = {"id": d["ids"]}; cv = w.std() / w.mean()
    for s in map(int, a.seeds.split(",")):
        ws = np.random.default_rng(s).permutation(w) if a.variant == "posterior_shuffled" else w
        F = np.hstack([z] + [row_normalise(r @ sps.diags(ws)) @ z for r in rings])
        with threadpool_limits(1):
            g = GaussianMixture(a.k, covariance_type="full", reg_covar=1e-6, tol=1e-3, max_iter=200, random_state=s).fit(F)
            out[str(s)] = g.predict(F)
    pd.DataFrame(out).to_csv(Path(a.out) / f"labels__{a.thin}__{a.variant}.tsv", sep="\t", index=False)
    print(f"thin={a.thin} {a.variant}: weight CV={cv:.3f} corr(v,log depth)={np.corrcoef(v, np.log(depth))[0, 1]:.2f}")


def score(a):
    from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score
    truth = pd.read_table(a.truth, index_col=0)[a.truth_column]; truth.index = truth.index.astype(str)
    rows = []
    for f in a.labels:
        _, thin, variant = Path(f).stem.split("__")
        p = pd.read_table(f, dtype={"id": str}).set_index("id"); y = truth.loc[p.index]
        ok = y.notna() & (y != "Excluded")
        rows += [dict(thin=int(thin), variant=variant, seed=int(s), ARI=adjusted_rand_score(y[ok], p.loc[ok, s]),
                      NMI=normalized_mutual_info_score(y[ok], p.loc[ok, s])) for s in p.columns]
    d = pd.DataFrame(rows); d.to_csv(Path(a.out) / "pwa1_by_seed.tsv", sep="\t", index=False)
    w = d.pivot(index=["thin", "seed"], columns="variant", values=["ARI", "NMI"]); t = []
    for thin, g in w.groupby(level=0):
        for var in VARIANTS:
            r = dict(thin=thin, variant=var, ARI=g["ARI"][var].median(), NMI=g["NMI"][var].median())
            for ref, tag in (("mean", "mean"), ("posterior_shuffled", "shuf")):
                for m in ("ARI", "NMI"):
                    q = g[m][var] - g[m][ref]; r[f"d{m}_{tag}"] = q.median(); r[f"w{m}_{tag}"] = f"{(q > 0).sum()}/{len(q)}"
            t.append(r)
    t = pd.DataFrame(t).round(4); t.to_csv(Path(a.out) / "pwa1_summary.tsv", sep="\t", index=False); print(t.to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("train")
    for o in ("--matrix", "--observations", "--features", "--coordinates"): p.add_argument(o, required=True)
    p.add_argument("--seed", type=int, default=2023)
    q = sp.add_parser("fit"); q.add_argument("--latent", required=True); q.add_argument("--variant", choices=VARIANTS, required=True)
    q.add_argument("--k", type=int, required=True); q.add_argument("--seeds", default=",".join(map(str, range(20))))
    for x in (p, q): x.add_argument("--thin", type=int, default=0)
    r = sp.add_parser("score"); r.add_argument("--truth", required=True); r.add_argument("--truth-column", default="Region"); r.add_argument("--labels", nargs="+", required=True)
    for x in (p, q, r): x.add_argument("--out", default=".")
    a = ap.parse_args(); globals()[a.cmd](a)
