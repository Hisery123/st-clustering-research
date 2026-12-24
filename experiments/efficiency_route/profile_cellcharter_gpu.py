#!/usr/bin/env python3
"""Time the real CellCharter GMM (torchgmm) on GPU for all cells vs random cells.

Real CellCharter code path (cc.tl.Cluster, library defaults); PCA-based features from
prescreen_gmm_kscan.py, tiled with small jitter to reach larger N (timing only, never
used for quality claims).
"""
import argparse, time
import anndata as ad, numpy as np, pandas as pd, torch
import cellcharter as cc

ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--n", default="16000,161985,1000000"); ap.add_argument("--k", default="5,10,20"); a = ap.parse_args()
F = np.load(a.cache)["F"].astype(np.float32); rng = np.random.default_rng(0); rows = []
gpu = dict(accelerator="gpu", devices=1, enable_progress_bar=False, logger=False, enable_model_summary=False)
print(cc.__version__, torch.__version__, torch.cuda.get_device_name(0), flush=True)
for n in map(int, a.n.split(",")):
    X = F[rng.choice(len(F), n, replace=n > len(F))]
    if n > len(F): X = X + rng.normal(0, 1e-3, X.shape).astype(np.float32)
    d = ad.AnnData(np.zeros((n, 1), np.float32)); d.obsm["X_cellcharter"] = X
    for k in map(int, a.k.split(",")):
        for rep in range(3 if n <= 200000 else 1):
            m = cc.tl.Cluster(n_clusters=k, random_state=rep, trainer_params=gpu); torch.cuda.reset_peak_memory_stats()
            t = time.perf_counter(); m.fit(d, use_rep="X_cellcharter"); f = time.perf_counter() - t; t = time.perf_counter(); m.predict(d, use_rep="X_cellcharter")
            rows.append(dict(n=n, K=k, rep=rep, fit_s=f, predict_s=time.perf_counter() - t, gpu_peak_gb=torch.cuda.max_memory_allocated() / 1e9)); print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(a.out, sep="\t", index=False)
