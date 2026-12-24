#!/usr/bin/env python3
"""Whole-animal, CPU-only run: closed-form features, micro-cluster K scan, labels for every cell.

Reports wall time per stage and peak memory. K range 10-30, 4 runs, M=4000 micro-clusters
(settings carried over unchanged from ../efficiency_route)."""
import argparse, sys, threading, time
import numpy as np, pandas as pd, psutil
from pathlib import Path
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import adjusted_rand_score as ari, fowlkes_mallows_score as fmi, normalized_mutual_info_score as nmi
from threadpoolctl import threadpool_limits
import scipy.sparse as sps
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "efficiency_route"))
from prescreen_gmm_kscan import moments, squashed_em
from core import graph, pyramid
ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--out"); ap.add_argument("--threads", type=int, default=8); a = ap.parse_args()
peak = [0]; stop = threading.Event(); pr = psutil.Process()
def watch():
    while not stop.wait(0.2): peak[0] = max(peak[0], pr.memory_info().rss)
threading.Thread(target=watch, daemon=True).start(); T = {}; t = time.perf_counter()
def lap(k):
    global t
    T[k] = time.perf_counter() - t; t = time.perf_counter(); print(k, round(T[k], 1), "peak GB", round(peak[0] / 1e9, 2), flush=True)
f = np.load(a.data); X = sps.csr_matrix((f["data"], f["indices"], f["indptr"]), shape=f["shape"]).astype(np.float32); xy, sec, div, sub = f["xy"], f["section"], f["division"], f["substructure"]; lap("load")
n = np.asarray(X.sum(1)).ravel(); X = np.log1p(sps.diags((np.median(n) / n).astype(np.float32)) @ X).tocsr(); m = np.asarray(X.mean(0)).ravel(); X2 = X.copy(); X2.data **= 2; sd = np.sqrt(np.maximum(np.asarray(X2.mean(0)).ravel() - m ** 2, 1e-8)); del X2; X = (X @ sps.diags((1 / sd).astype(np.float32))).tocsr(); lap("normalise")
with threadpool_limits(a.threads):
    S = np.unique(sec); I = {s: np.flatnonzero(sec == s) for s in S}; G = {s: graph(xy[I[s]], sec[I[s]]) for s in S}; lap("graph")
    C = 0; q = 0; w = 0
    for s in S:
        Y, A = X[I[s]].toarray(), G[s]; d = np.asarray(A.sum(1)).ravel(); C = C + (Y.T @ (A @ Y)).astype(np.float64); q = q + np.asarray(Y.T @ d).ravel(); w += d.sum()
    V = np.linalg.eigh((C + C.T) / 2 / w - np.outer(q / w, q / w))[1][:, ::-1][:, :20].astype(np.float32); z = np.asarray(X @ V, np.float32); lap("spatial_axes")
    F = np.empty((len(z), 20), np.float32)
    for s in S: F[I[s]] = pyramid(z[I[s]], G[s], (16,))[0]
    del X; lap("pool")
    km = MiniBatchKMeans(4000, n_init=1, max_iter=10, batch_size=8192, random_state=0).fit(F[np.random.default_rng(0).choice(len(F), 200000, replace=False)]); lab = km.predict(F); mo = moments(F.astype(np.float64), lab); lap("compress")
    ev = np.random.default_rng(1).choice(len(F), 20000, replace=False); E = F[ev].astype(np.float64); KS = range(9, 32); M = {(k, r): squashed_em(*mo, k, r) for k in KS for r in range(4)}; L = {b: g.predict(E) for b, g in M.items()}
    p = {k: np.mean([fmi(L[k, i], L[k + 1, j]) for i in range(4) for j in range(4) if i != j]) for k in KS if k + 1 in KS}; st = {k: (p[k] + p[k - 1]) / 2 for k in KS if k in p and k - 1 in p}; best = max(st, key=st.get); lap("k_scan")
    y = np.concatenate([M[best, 0].predict(F[i:i + 100000].astype(np.float64)) for i in range(0, len(F), 100000)]); lap("label_all")
stop.set(); ok = (np.char.find(div, "unassigned") < 0) & (div != "nan"); oks = (np.char.find(sub, "unassigned") < 0) & (sub != "nan")
r = dict(n=len(F), threads=a.threads, best_K=best, ari_div=ari(div[ok], y[ok]), nmi_div=nmi(div[ok], y[ok]), nmi_sub=nmi(sub[oks], y[oks]), total_s=sum(T.values()), peak_ram_gb=peak[0] / 1e9, **{f"s_{k}": v for k, v in T.items()}); pd.DataFrame([r]).to_csv(a.out, sep="\t", index=False); print(pd.Series(r).round(3).to_string())
