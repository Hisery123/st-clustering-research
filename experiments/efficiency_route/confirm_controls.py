#!/usr/bin/env python3
"""Fairness checks for confirm_two_stage.py (written after its result was known).

ceiling : curve correlation between random halves of the full data's own 8 runs
solo    : uncontended full-fit seconds for run 0, K=4,8,12 vs the same fits timed while 4
          processes ran in parallel -> correction factor for the reported speed-up
subsample two-stage: K from the per-run 16k random-subsample scan, best subsample model by
          likelihood on held-out cells, one refinement on all cells
"""
import argparse, glob, itertools as I, time
import numpy as np, pandas as pd
from sklearn.metrics import adjusted_rand_score as ari
from sklearn.mixture import GaussianMixture
from threadpoolctl import threadpool_limits
from prescreen_kselect import EVAL, curve

ap = argparse.ArgumentParser(); ap.add_argument("--cache"); ap.add_argument("--full"); ap.add_argument("--name"); ap.add_argument("--out"); a = ap.parse_args()
def load(p):
    D, T = {}, []
    for f in glob.glob(p):
        z = np.load(f); T.append(z["T"]); D.update({tuple(map(int, x.split("_"))): z[x] for x in z.files if x != "T"})
    return D, np.vstack(T)
F = np.load(a.cache)["F"]; ev = np.random.default_rng(999).choice(len(F), EVAL, replace=False)
A, TA = load(f"{a.full}_0_*.npz"); S, TS = load(f"{a.full}_16000_*.npz"); R = range(8)
h = [np.corrcoef(curve(A, q), curve(A, [i for i in R if i not in q]))[0, 1] for q in I.combinations(R, 4) if 0 in q]
gm = lambda k, r, **kw: GaussianMixture(k, reg_covar=1e-6, tol=1e-3, max_iter=100, random_state=r, **kw)
with threadpool_limits(3):
    solo = {}
    for k in (4, 8, 12):
        t = time.perf_counter(); gm(k, 0).fit(F); solo[k] = time.perf_counter() - t
    par = {k: TA[(TA[:, 1] == 0) & (TA[:, 2] == k), 3][0] for k in solo}
    k = int(curve(S, R).idxmax()); t = time.perf_counter(); M = []
    for r in R:
        i = np.random.default_rng(1000 + r).choice(len(F), 16000, replace=False); M.append(gm(k, r).fit(F[i]))
    ho = np.random.default_rng(5).choice(len(F), 16000, replace=False); g = max(M, key=lambda g: g.score(F[ho])); t1 = time.perf_counter()
    b = gm(k, 0, weights_init=g.weights_, means_init=g.means_, precisions_init=g.precisions_).fit(F); ref = time.perf_counter() - t1
med = lambda p, k: np.median([ari(p, A[k, j]) for j in R]); kf = int(curve(A, R).idxmax())
r = dict(data=a.name, curve_r_half_vs_half_median=np.median(h), curve_r_half_vs_half_min=min(h), contention_factor=sum(par.values()) / sum(solo.values()), full_best_K=kf,
         subsample_K=k, subsample_curve_r=np.corrcoef(curve(S, R), curve(A, R))[0, 1], full_seed_ari_at_K=np.median([ari(A[k, i], A[k, j]) for i, j in I.combinations(R, 2)]), subsample_refined_ari=med(b.predict(F[ev]), k), subsample_scan_s=TS[:, 3].sum(), subsample_refine_s=ref)
pd.DataFrame([r]).to_csv(a.out, sep="\t", index=False); print(pd.Series(r).to_string())
