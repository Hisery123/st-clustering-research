#!/usr/bin/env python3
"""Development screen on animal 4 ONLY (3 sagittal sections, each clustered separately).

Real CellCharter GMM (torchgmm, GPU) for every variant, so only the features differ.
Scores: ARI vs CCF division at K = number of divisions >=0.5% of cells; NMI vs CCF
substructure at K=25. Unassigned cells are clustered but not scored."""
import argparse, itertools as I, time
import anndata as ad, numpy as np, pandas as pd, scipy.sparse as sps, cellcharter as cc
from sklearn.metrics import adjusted_rand_score as ari, normalized_mutual_info_score as nmi
from core import *
gpu = dict(accelerator="gpu", devices=1, enable_progress_bar=False, logger=False, enable_model_summary=False)


def load(p, thin=1.0, seed=0):
    f = np.load(p); X = sps.csr_matrix((f["data"], f["indices"], f["indptr"]), shape=f["shape"]).astype(np.float32); M = {k: f[k] for k in ("xy", "section", "division", "structure", "substructure")}
    if thin < 1:
        X.data = np.random.default_rng(seed).binomial(X.data.astype(int), thin).astype(np.float32); X.eliminate_zeros(); k = np.asarray(X.sum(1)).ravel() >= 5; X = X[k]; M = {a: b[k] for a, b in M.items()}
    return X, M


def bad(l): return np.char.find(l, "unassigned") >= 0


def cluster(F, k, seed):
    b = ad.AnnData(np.zeros((len(F), 1), np.float32), obsm={"X_cellcharter": np.asarray(F, np.float32)}); c = cc.tl.Cluster(n_clusters=k, random_state=seed, trainer_params=gpu); c.fit(b, use_rep="X_cellcharter"); return np.asarray(c.predict(b, use_rep="X_cellcharter")).astype(int)


def score(F, M, seeds):
    d, s = M["division"], M["substructure"]; ok, oks = ~bad(d) & (d != "nan"), ~bad(s) & (s != "nan"); u, n = np.unique(d[ok], return_counts=True); K = int((n >= 0.005 * ok.sum()).sum()); r = []
    for q in range(seeds):
        a, b = cluster(F, K, q), cluster(F, 25, q); r.append(dict(seed=q, K=K, ari_div=ari(d[ok], a[ok]), nmi_div=nmi(d[ok], a[ok]), nmi_sub25=nmi(s[oks], b[oks]), ari_sub25=ari(s[oks], b[oks])))
    return r


def features(X, xy, sec, d, steps):
    A = graph(xy, sec); W = rings(A, 3); n = np.asarray(X.sum(1)).ravel(); Z = {"logpca": log_pca(X, d), "ca": ca(X, d), "ca_spatial": ca(X, d, A)}
    for e, w, s in I.product(Z, ("equal", "depth"), ("ring3", "pyr")):
        z = Z[e]; ww = n if w == "depth" else None; yield f"{e}|{w}|{s}", np.hstack([z] + (pool(z, W, ww) if s == "ring3" else pyramid(z, A, steps, ww)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--out"); ap.add_argument("--thin", type=float, default=1); ap.add_argument("--d", type=int, default=10); ap.add_argument("--steps", default="2,8,32"); ap.add_argument("--seeds", type=int, default=3); ap.add_argument("--section", default=""); a = ap.parse_args()
    X, M = load(a.data, a.thin); R = []; t = time.time()
    for s in [q for q in np.unique(M["section"]) if q.endswith(a.section)]:
        i = M["section"] == s; m = {k: v[i] for k, v in M.items()}
        for name, F in features(X[i], m["xy"], m["section"], a.d, list(map(int, a.steps.split(",")))): R += [dict(section=s[-3:], variant=name, thin=a.thin, d=a.d, **q) for q in score(F, m, a.seeds)]
    r = pd.DataFrame(R); r.to_csv(a.out, sep="\t", index=False); g = r.groupby(["variant", "section"])[["ari_div", "nmi_div", "nmi_sub25"]].median().unstack(); g["mean"] = 0; print(r.groupby(["variant", "section"])[["ari_div", "nmi_div", "nmi_sub25"]].median().groupby("variant").mean().round(3)); print(g["ari_div"].round(3)); print("sec", round(time.time() - t))
