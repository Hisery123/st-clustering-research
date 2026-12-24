#!/usr/bin/env python3
"""Official CellCharter representation: scVI (library defaults) latent for one animal."""
import argparse, time, numpy as np, anndata as ad, scvi, torch
from screen import load
ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--out"); ap.add_argument("--thin", type=float, default=1); ap.add_argument("--sections", default=""); a = ap.parse_args()
X, M = load(a.data, a.thin)
if a.sections: k = np.isin(M["section"], a.sections.split(",")); X = X[k]
scvi.settings.seed = 0; D = ad.AnnData(X); scvi.model.SCVI.setup_anndata(D); m = scvi.model.SCVI(D); torch.cuda.reset_peak_memory_stats(); t = time.perf_counter()
m.train(enable_progress_bar=False, early_stopping=False); t = time.perf_counter() - t; np.savez(a.out, z=m.get_latent_representation().astype(np.float32), train_s=t, gpu_gb=torch.cuda.max_memory_allocated() / 1e9); print("train_s", round(t, 1), X.shape)
