#!/usr/bin/env python3
"""GPU scaling: real CellCharter GMM fits vs one-off micro-cluster compression (timing only).

Cells are the mouse-brain features resampled with 1e-3 jitter to reach N; no quality claim.
Compression: k-means centres from 200k random cells (CPU), then assignment and exact
second moments of ALL cells on GPU in chunks.
"""
import argparse, time
import anndata as ad, numpy as np, pandas as pd, torch, cellcharter as cc
from sklearn.cluster import MiniBatchKMeans
ap = argparse.ArgumentParser(); ap.add_argument("--cache"); ap.add_argument("--out"); ap.add_argument("--n", default="161985,1000000,4000000"); a = ap.parse_args()
F = np.load(a.cache)["F"].astype(np.float32); rng = np.random.default_rng(0); rows = []; M = 4000
gpu = dict(accelerator="gpu", devices=1, enable_progress_bar=False, logger=False, enable_model_summary=False)
cc.tl.Cluster(n_clusters=3, random_state=0, trainer_params=gpu).fit(ad.AnnData(np.zeros((5000, 1), np.float32), obsm={"X_cellcharter": F[:5000]}), use_rep="X_cellcharter")
for n in map(int, a.n.split(",")):
    X = F if n == len(F) else F[rng.choice(len(F), n)]
    if n != len(F): X += rng.normal(0, 1e-3, X.shape).astype(np.float32)
    t = time.perf_counter(); C = MiniBatchKMeans(M, n_init=1, max_iter=10, batch_size=8192, random_state=0).fit(X[rng.choice(n, min(n, 200000), replace=False)]).cluster_centers_
    c = torch.tensor(C, device="cuda", dtype=torch.float32); d = X.shape[1]; S0 = torch.zeros(M, device="cuda", dtype=torch.float64); S1 = torch.zeros(M, d, device="cuda", dtype=torch.float64); S2 = torch.zeros(M, d * d, device="cuda", dtype=torch.float32)
    for i in range(0, n, 65536):
        x = torch.tensor(X[i:i + 65536], device="cuda"); l = torch.cdist(x, c).argmin(1); y = x - c[l]
        S0.index_add_(0, l, torch.ones(len(x), device="cuda", dtype=torch.float64)); S1.index_add_(0, l, y.double()); S2.index_add_(0, l, (y[:, :, None] * y[:, None, :]).reshape(len(x), -1))
    torch.cuda.synchronize(); rows.append(dict(n=n, step="compress", K=0, s=time.perf_counter() - t)); print(rows[-1], flush=True)
    A = ad.AnnData(np.zeros((n, 1), np.float32), obsm={"X_cellcharter": X})
    for k in (4, 8, 12, 16, 20):
        for r in range(3 if n <= 1000000 else 1):
            m = cc.tl.Cluster(n_clusters=k, random_state=r, trainer_params=gpu); t = time.perf_counter(); m.fit(A, use_rep="X_cellcharter"); f = time.perf_counter() - t
            t = time.perf_counter(); m.predict(A, use_rep="X_cellcharter"); rows.append(dict(n=n, step="fit", K=k, s=f)); rows.append(dict(n=n, step="predict", K=k, s=time.perf_counter() - t))
    print(pd.DataFrame(rows).query("n==@n").groupby(["step", "K"]).s.mean().round(2).to_dict(), flush=True)
pd.DataFrame(rows).to_csv(a.out, sep="\t", index=False)
