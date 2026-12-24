#!/usr/bin/env python3
"""Does error-guided splitting beat plain k-means micro-clusters of the same size?

For any GMM theta, log-sum-exp is convex, so mean_i LSE(l_i) >= LSE(mean_i l_i) inside each
micro-cluster: the squashed log-likelihood is a lower bound of the full one and the gap is
computable per micro-cluster. adaptive: start at M=1000, fit K=13 (ONE pilot model), split the
micro-clusters with the largest total gap until M=2000. kmeans: M=2000 directly.
Gate fixed before running: for K=6,10,13 on both sections, gap (nats/cell, measured at models
fitted on the respective compression, median of 4 seeds) >=30% lower than kmeans at equal M,
AND median ARI to the full-data fits not lower by more than 0.02. Otherwise no adaptive claim.
"""
import argparse, glob, time
import numpy as np, pandas as pd
from sklearn.cluster import KMeans, MiniBatchKMeans
from sklearn.metrics import adjusted_rand_score as ari
from threadpoolctl import threadpool_limits
from prescreen_gmm_kscan import moments, squashed_em
from prescreen_kselect import EVAL
ap = argparse.ArgumentParser(); ap.add_argument("--cache"); ap.add_argument("--full"); ap.add_argument("--name"); ap.add_argument("--out"); a = ap.parse_args()
F = np.load(a.cache)["F"]; ev = np.random.default_rng(999).choice(len(F), EVAL, replace=False)
A = {}
for f in glob.glob(f"{a.full}_0_*.npz"):
    z = np.load(f); A.update({tuple(map(int, x.split("_"))): z[x] for x in z.files if x != "T"})
km = lambda M: np.unique(MiniBatchKMeans(M, n_init=1, max_iter=10, batch_size=8192, random_state=0).fit_predict(F), return_inverse=True)[1]
lse = lambda L: (m := L.max(1)) + np.log(np.exp(L - m[:, None]).sum(1))


def gap(g, lab):
    L = g._estimate_weighted_log_prob(F); n = np.bincount(lab); mean = np.stack([np.bincount(lab, L[:, k]) / n for k in range(L.shape[1])], 1)
    return np.bincount(lab, lse(L)) - n * lse(mean)          # exact, >= 0 up to rounding


rows = []
with threadpool_limits(4):
    t = time.perf_counter(); lab = km(1000); g = squashed_em(*moments(F, lab), 13, 0)
    while lab.max() + 1 < 2000:
        d = gap(g, lab); w = np.argsort(-d)[:min(250, 2000 - lab.max() - 1)]; new = lab.max() + 1
        for c in w:
            i = np.flatnonzero(lab == c)
            if len(i) < 4: continue
            s = KMeans(2, n_init=1, random_state=0).fit_predict(F[i]); lab[i[s == 1]] = new; new += 1
    ta = time.perf_counter() - t; t = time.perf_counter(); lk = km(2000); tk = time.perf_counter() - t
    for nm, l, tc in (("adaptive", lab, ta), ("kmeans", lk, tk)):
        C = moments(F, l)
        for k in (6, 10, 13):
            for s in range(4):
                g = squashed_em(*C, k, s); d = gap(g, l); p = g.predict(F[ev])
                rows.append(dict(data=a.name, method=nm, M=len(C[0]), K=k, seed=s, gap=d.sum() / len(F), min_cluster_gap=d.min(), ari_full=np.median([ari(p, A[k, j]) for j in range(8)]), compress_s=tc))
r = pd.DataFrame(rows); r.to_csv(a.out, sep="\t", index=False); print(r.groupby(["data", "K", "method"])[["M", "gap", "min_cluster_gap", "ari_full", "compress_s"]].median().round(4).to_string())
