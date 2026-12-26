#!/usr/bin/env python3
"""LMSD on every section of one animal jointly: load -> labels at fixed K -> optional K scan.
Reports wall time per stage and peak memory of the process; run with nothing else on the machine."""
import argparse, json, threading, time
import numpy as np, psutil, scipy.sparse as sps
from threadpoolctl import threadpool_limits
import lmsd
ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--K", type=int, default=25); ap.add_argument("--scan", default="", help="e.g. 10,15,20,25,30"); ap.add_argument("--out"); ap.add_argument("--threads", type=int, default=8); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--by", default="section"); a = ap.parse_args()
pk = [0.0]; stop = threading.Event(); pr = psutil.Process()
def watch():
    while not stop.is_set(): pk[0] = max(pk[0], pr.memory_info().rss / 1e9); time.sleep(0.05)
threading.Thread(target=watch, daemon=True).start(); T = {}; t = time.perf_counter()
def lap(k):
    global t; n = time.perf_counter(); T[k] = round(n - t, 1); t = n; print(k, T[k], f"peak {pk[0]:.2f} GB", flush=True)
f = np.load(a.data); sec = f[a.by] if a.by in f.files else f["section"]; X = sps.csr_matrix((f["data"], f["indices"], f["indptr"]), shape=f["shape"]); xy = f["xy"]; S = np.unique(sec); order = np.concatenate([np.flatnonzero(sec == s) for s in S]); parts = [(X[np.flatnonzero(sec == s)].astype(np.float32), xy[sec == s]) for s in S]; del X; lap("load")
with threadpool_limits(a.threads):
    Fs = lmsd.features(parts, **lmsd.DEFAULT); del parts; lap("features"); G = lmsd.Landmarks(Fs, seed=a.seed, **lmsd.DEFAULT); del Fs; lap("graph"); y = np.empty(len(sec), np.int16); y[order] = G.fit(a.K, a.seed); lap("cluster"); scan = {}
    if a.scan: scan = G.select([int(k) for k in a.scan.split(",")]); lap("scan")
stop.set(); m = dict(data=a.data, n=len(sec), sections=len(S), K=a.K, got=int(y.max() + 1), threads=a.threads, seconds=T, total_fixed_K=round(sum(v for k, v in T.items() if k != "scan"), 1), peak_gb=round(pk[0], 2), stability={int(k): round(float(v), 4) for k, v in scan.items()}); print(json.dumps(m))
if a.out: np.savez_compressed(a.out, labels=y, meta=json.dumps(m))
