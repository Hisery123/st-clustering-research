#!/usr/bin/env python3
"""Two-stage K selection: scan on M=4000 micro-clusters, then refine once on all cells.

Frozen after the mouse-brain development section, BEFORE looking at breast-cancer results:
M=4000, k-means micro-clusters, 8 runs, K=2..13. Gate on the breast section:
  (1) stability curve r >= 0.95 with the full-data curve
  (2) selected K inside the set chosen by random halves of the full data's own runs
  (3) at the selected K, refined labels: median ARI to the full fits >= full
      seed-to-seed ARI - 0.02
  (4) whole pipeline (compression + scan + refinement of the best run) >= 10x faster than
      the full scan, same CPU thread count
"""
import argparse, glob, itertools as I, time
import numpy as np, pandas as pd
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import adjusted_rand_score as ari
from sklearn.mixture import GaussianMixture
from threadpoolctl import threadpool_limits
from prescreen_gmm_kscan import moments, squashed_em
from prescreen_kselect import EVAL, KS, curve


def loglik(g, n, m, C):
    from sklearn.mixture._gaussian_mixture import _estimate_log_gaussian_prob
    P = g.precisions_cholesky_; q = np.einsum("kij,klj->kil", P, P).reshape(len(P), -1)
    L = _estimate_log_gaussian_prob(m, g.means_, P, "full") - 0.5 * C.reshape(len(C), -1) @ q.T + np.log(g.weights_)
    a = L.max(1); return n @ (a + np.log(np.exp(L - a[:, None]).sum(1))) / n.sum()


ap = argparse.ArgumentParser(); ap.add_argument("--cache"); ap.add_argument("--full"); ap.add_argument("--name"); ap.add_argument("--out"); a = ap.parse_args()
F = np.load(a.cache)["F"]; ev = np.random.default_rng(999).choice(len(F), EVAL, replace=False); A = {}; tf = 0.0
for f in glob.glob(f"{a.full}_0_*.npz"):
    z = np.load(f); tf += z["T"][:, 3].sum()
    A.update({tuple(map(int, x.split("_"))): z[x] for x in z.files if x != "T"})
with threadpool_limits(3):
    t0 = time.perf_counter(); C = moments(F, MiniBatchKMeans(4000, n_init=1, max_iter=10, batch_size=8192, random_state=0).fit_predict(F)); t1 = time.perf_counter()
    G = {(k, r): squashed_em(*C, k, r) for r in range(8) for k in KS}; t2 = time.perf_counter()
    L = {q: g.predict(F[ev]) for q, g in G.items()}; cm = curve(L, range(8)); k = int(cm.idxmax()); t3 = time.perf_counter()
    g = max((G[k, r] for r in range(8)), key=lambda g: loglik(g, *C))
    h = GaussianMixture(k, reg_covar=1e-6, tol=1e-3, max_iter=100, weights_init=g.weights_, means_init=g.means_, precisions_init=np.einsum("kij,klj->kil", g.precisions_cholesky_, g.precisions_cholesky_), random_state=0).fit(F); t4 = time.perf_counter()
cf = curve(A, range(8)); S = sorted({int(curve(A, q).idxmax()) for q in I.combinations(range(8), 4)})
b = np.median([ari(A[k, i], A[k, j]) for i, j in I.combinations(range(8), 2)]); med = lambda p: np.median([ari(p, A[k, j]) for j in range(8)])
r = dict(data=a.name, n=len(F), full_best_K=int(cf.idxmax()), full_half_split_K=str(S), two_stage_K=k, curve_r=np.corrcoef(cf, cm)[0, 1], full_seed_ari=b, scan_only_ari=med(g.predict(F[ev])), refined_ari=med(h.predict(F[ev])),
         full_scan_s=tf, compress_s=t1 - t0, scan_s=t2 - t1, stability_s=t3 - t2, refine_s=t4 - t3, refine_iter=h.n_iter_, speedup=tf / (t4 - t0))
pd.DataFrame([r]).to_csv(a.out, sep="\t", index=False); print(pd.Series(r).to_string()); print(pd.DataFrame(dict(full=cf, two_stage=cm)).round(3).T.to_string())
