#!/usr/bin/env python3
"""Does the landmark graph pay off when cells grow? Same LMSD features on the nested joint sets of mouse 3,
then either the landmark graph or a 15-NN graph over all cells (ablate_head.Cells), same resolution search.
One process per run, 30-minute limit after features, <1.2 GB free stops the run, larger sizes of a failed
head are not tried. Also scored: joint labels at K=25 against CCF substructure, and at the division K."""
import argparse, json, subprocess, sys, time
from pathlib import Path
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--out"); ap.add_argument("--one", default=""); ap.add_argument("--head"); a = ap.parse_args()
N = {"joint125k": "joint125k", "joint250k": "joint250k", "joint500k": "joint500k", "joint1000k": "joint1000k", "joint2000k": "m3"}
if not a.one:
    import psutil; O = Path(a.out); O.mkdir(parents=True, exist_ok=True); bad = set()
    for s in N:
        for h in ("landmark", "cell_knn"):
            j = O / f"{s}_{h}.json"
            if j.exists(): bad |= {h} if json.loads(j.read_text())["status"] != "ok" else set(); continue
            if h in bad: j.write_text(json.dumps(dict(set=s, head=h, status="not run: smaller size failed"))); continue
            load = psutil.cpu_percent(5); t = time.time(); why = ""; r = subprocess.Popen([sys.executable, __file__, "--one", s, "--head", h, "--out", str(j)], stderr=subprocess.PIPE)
            while r.poll() is None:
                time.sleep(.2); why = "memory" if psutil.virtual_memory().available / 2**30 < 1.2 else "time" if time.time() - t > 1900 else ""
                if why:
                    for q in psutil.Process(r.pid).children(recursive=True) + [psutil.Process(r.pid)]: q.kill()
                    r.wait(); break
            if j.exists() and not why: d = json.loads(j.read_text()); d.update(status="ok", other_load_pct=load)
            else: d = dict(set=s, head=h, status="stopped: " + (why or r.stderr.read().decode(errors="replace")[-400:]), other_load_pct=load, wall_s=round(time.time() - t)); bad.add(h)
            j.write_text(json.dumps(d)); print(json.dumps(d), flush=True)
    sys.exit()
import threading, psutil, igraph as ig, scipy.sparse as sps, lmsd
from sklearn.metrics import adjusted_rand_score as ari, normalized_mutual_info_score as nmi
from threadpoolctl import threadpool_limits
class Cells(lmsd.Landmarks):
    def __init__(self, F):
        import scanpy as sc, anndata as ad
        W = sps.triu((lambda d: (sc.pp.neighbors(d, n_neighbors=15, use_rep="X", random_state=0), d)[1])(ad.AnnData(F)).obsp["connectivities"], 1).tocoo(); self.g = ig.Graph(n=len(F), edges=np.c_[W.row, W.col], edge_attrs={"weight": W.data})
    def fit(self, K, seed=0): return self.landmark_labels(K, seed)
pk = [0.]; pr = psutil.Process()
def watch():
    while True: pk[0] = max(pk[0], pr.memory_info().rss / 1e9); time.sleep(.05)
threading.Thread(target=watch, daemon=True).start()
f = np.load(f"D:/dl_eff/abca/{N[a.one]}.npz"); src = f["source"] if "source" in f.files else f["section"]; X = sps.csr_matrix((f["data"], f["indices"], f["indptr"]), shape=f["shape"]); xy = f["xy"]; I = [np.flatnonzero(src == s) for s in np.unique(src)]; o = np.concatenate(I); d, u = f["division"][o], f["substructure"][o]; parts = [(X[i].astype(np.float32), xy[i]) for i in I]; del X
with threadpool_limits(8):
    if a.head == "cell_knn": Cells(np.random.default_rng(0).normal(size=(9000, 60)).astype(np.float32))
    Fs = lmsd.features(parts, **lmsd.DEFAULT); del parts; ok = (np.char.find(d, "unassigned") < 0) & (d != "nan"); oks = (np.char.find(u, "unassigned") < 0) & (u != "nan"); K = int((np.unique(d[ok], return_counts=True)[1] >= .005 * ok.sum()).sum()); t = time.perf_counter()
    if a.head == "landmark": G = lmsd.Landmarks(Fs, **lmsd.DEFAULT)
    else: F = np.hstack(Fs); del Fs; G = Cells(F); del F
    tg = time.perf_counter() - t; t = time.perf_counter(); y = G.fit(25); tc = time.perf_counter() - t; t = time.perf_counter(); z = G.fit(K); tk = time.perf_counter() - t; t = time.perf_counter(); G.leiden(1.); t1 = time.perf_counter() - t
Path(a.out).write_text(json.dumps(dict(set=a.one, n=len(o), head=a.head, nodes=G.g.vcount(), edges=G.g.ecount(), graph_s=round(tg, 1), K25_s=round(tc, 1), K=K, K_s=round(tk, 1), one_leiden_s=round(t1, 1), peak_gb=round(pk[0], 2), got25=int(y.max() + 1), gotK=int(z.max() + 1), nmi_sub=round(nmi(u[oks], y[oks]), 4), ari_div=round(ari(d[ok], z[ok]), 4))))
