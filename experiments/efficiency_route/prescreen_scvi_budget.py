#!/usr/bin/env python3
"""How much scVI training does CellCharter's spatial aggregation actually need?

Hypothesis: 3-hop means average dozens of cells, so niche labels tolerate a latent from far
fewer optimisation steps than per-cell analysis does. One scVI run per seed (library
defaults, no early stopping) is snapshotted after increasing numbers of steps; each snapshot
goes through the same ring means and the real CellCharter GMM (GPU, fixed K).
Controls: PCA latent (no training) and an independent full-budget scVI seed (noise ceiling).
Gate fixed before running: at <=1/8 of the default steps, median ARI to a full-budget run of
ANOTHER seed >= the full-vs-full cross-seed ARI - 0.02, on both sections; and the budget
must beat PCA on the same measure, otherwise PCA is the simpler answer.
--loom adds osmFISH (development sample already seen in this project) for ARI to expert regions.
"""
import argparse, itertools as I, time
import anndata as ad, h5py, numpy as np, pandas as pd, scipy.sparse as sps, torch, scvi, cellcharter as cc
from lightning.pytorch.callbacks import Callback
from scipy.spatial import Delaunay
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score as ari

ap = argparse.ArgumentParser(); ap.add_argument("--h5"); ap.add_argument("--loom"); ap.add_argument("--cells"); ap.add_argument("--name"); ap.add_argument("--out")
ap.add_argument("--k", default="6,10,14"); ap.add_argument("--seeds", type=int, default=2); ap.add_argument("--gmm-seeds", type=int, default=3); a = ap.parse_args()
y = None
if a.loom:
    with h5py.File(a.loom) as f:
        X = sps.csr_matrix(np.rint(f["matrix"][:].T).astype(np.float32)); c = {k: f["col_attrs"][k][:] for k in ("X", "Y", "Region", "Valid")}
    y = np.array([v.decode() if isinstance(v, bytes) else str(v) for v in c["Region"]]); xy = np.c_[c["X"], c["Y"]].astype(float)
    q = (c["Valid"].astype(int) == 1) & (y != "Excluded"); X, xy, y = X[q], xy[q], y[q]; q = np.asarray(X.sum(1)).ravel() > 0; X, xy, y = X[q], xy[q], y[q]; n = np.asarray(X.sum(1)).ravel()
else:
    with h5py.File(a.h5) as f:
        m = f["matrix"]; X = sps.csc_matrix((m["data"][:], m["indices"][:], m["indptr"][:]), shape=m["shape"][:]).T.tocsr().astype(np.float32)
        X = X[:, np.flatnonzero(m["features/feature_type"][:] == b"Gene Expression")]
    xy = pd.read_csv(a.cells)[["x_centroid", "y_centroid"]].to_numpy(float); n = np.asarray(X.sum(1)).ravel(); q = n >= 10; X, xy, n = X[q], xy[q], n[q]
N = len(xy)
s = Delaunay(xy).simplices; e = np.unique(np.sort(np.vstack([s[:, [0, 1]], s[:, [1, 2]], s[:, [0, 2]]]), 1), axis=0); d = np.linalg.norm(xy[e[:, 0]] - xy[e[:, 1]], axis=1); e = e[d <= np.percentile(d, 99)]
A = sps.csr_matrix((np.ones(2 * len(e), bool), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(N, N)); hop = A.copy(); seen = (A + sps.identity(N, dtype=bool, format="csr")).astype(bool); W = []
for l in range(3):
    if l: hop = (hop @ A) > seen; seen = seen + hop
    w = hop.astype(np.float32); g = np.asarray(w.sum(1)).ravel(); W.append(sps.diags(np.where(g > 0, 1 / np.maximum(g, 1), 0).astype(np.float32)) @ w)
agg = lambda z: np.hstack([z] + [w @ z for w in W]).astype(np.float32)
gpu = dict(accelerator="gpu", devices=1, enable_progress_bar=False, logger=False, enable_model_summary=False); KS = list(map(int, a.k.split(",")))


def label(z):
    b = ad.AnnData(np.zeros((N, 1), np.float32)); b.obsm["X_cellcharter"] = agg(z); L = {}
    for k in KS:
        for r in range(a.gmm_seeds):
            c = cc.tl.Cluster(n_clusters=k, random_state=r, trainer_params=gpu); c.fit(b, use_rep="X_cellcharter"); L[k, r] = np.asarray(c.predict(b, use_rep="X_cellcharter")).astype(int)
    return L


class Snap(Callback):
    def __init__(s, model, at): s.m, s.at, s.z, s.off = model, sorted(at), {}, 0.0
    def on_train_start(s, *_): s.t = time.perf_counter()
    def on_train_batch_end(s, trainer, *_):
        if s.at and trainer.global_step >= s.at[0]:
            t = time.perf_counter(); b = s.at.pop(0); mod = s.m.module; mod.eval(); out = []
            with torch.no_grad():
                for i in range(0, N, 8192):
                    x = torch.log1p(torch.tensor(X[i:i + 8192].toarray(), device=mod.device)); out.append(mod.z_encoder(x, torch.zeros(len(x), 1, device=mod.device))[0].loc.cpu().numpy())
            mod.train(); s.z[b] = (np.vstack(out), t - s.t - s.off); s.off += time.perf_counter() - t


t = time.perf_counter(); lg = np.log1p(sps.diags(np.median(n) / n) @ X); z = PCA(10, svd_solver="covariance_eigh").fit_transform(lg.toarray()).astype(np.float32); T = {("pca", 0): time.perf_counter() - t}; L = {("pca", 0): label(z)}
ep = scvi.model._utils.get_max_epochs_heuristic(N) if hasattr(scvi.model._utils, "get_max_epochs_heuristic") else min(round(20000 / N * 400), 400)
S = int(np.ceil(N * 0.9 / 128)) * ep; B = [S // 64, S // 16, S // 8, S // 4, S]; print(a.name, "cells", N, "epochs", ep, "steps", S, flush=True)
for sd in range(a.seeds):
    scvi.settings.seed = sd; D = ad.AnnData(X.copy()); scvi.model.SCVI.setup_anndata(D); M = scvi.model.SCVI(D); c = Snap(M, B[:])
    M.train(max_epochs=ep, callbacks=[c], enable_progress_bar=False, early_stopping=False)
    for b, (z, sec) in c.z.items(): L[f"1/{round(S / b)}", sd] = label(z); T[f"1/{round(S / b)}", sd] = sec
    print("seed", sd, {b: round(v[1], 1) for b, v in c.z.items()}, flush=True)
rows = []
for (b, sd), lab in L.items():
    for k in KS:
        v = [ari(lab[k, r], L["1/1", o][k, u]) for o in range(a.seeds) if b == "pca" or o != sd for r in range(a.gmm_seeds) for u in range(a.gmm_seeds)]
        rows.append(dict(data=a.name, budget=b, seed=sd, K=k, ari_full_other_seed=np.median(v), train_s=T[b, sd], ari_reference=np.nan if y is None else np.median([ari(y, lab[k, r]) for r in range(a.gmm_seeds)])))
r = pd.DataFrame(rows); r.to_csv(a.out, sep="\t", index=False); print(r.groupby(["budget", "K"]).ari_full_other_seed.mean().unstack().round(3)); print(r.groupby("budget").train_s.mean().round(1))
if y is not None: print(r.groupby(["budget", "K"]).ari_reference.agg(["mean", "min", "max"]).round(3))
