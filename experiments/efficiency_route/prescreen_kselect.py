#!/usr/bin/env python3
"""Does CellCharter-style K selection (FMI stability between K and K+1) survive subsampled fits?

run    : 8 independent runs, K=2..13, GMM fitted on n random cells (n=0: all), a fresh
         subsample per run; labels predicted on ONE fixed evaluation set of 20,000 cells.
report : stability(K) = mean FMI over run pairs of (K,K+1) and (K-1,K), as in ClusterAutoK.
Gate fixed before running: curve Pearson r with the full-data curve >= 0.95; best K inside
the set of K values the full data itself selects when its 8 runs are split into halves;
median ARI to full labels >= full seed-to-seed ARI - 0.02 at every K; fit time >=10x lower.
Round 2 (added after per-run random subsampling failed the gate; same gate):
  moments   all cells squashed ONCE into M micro-clusters (count, mean, covariance), shared by
            every K and run; EM on these sufficient statistics (squashed_em)
  fixedsub  one random subsample shared by all runs (simple control)
  warm      per-run subsample fit, then EM on all cells from that solution (simple control)
"""
import argparse, itertools, time
import numpy as np, pandas as pd
from sklearn.metrics import adjusted_rand_score as ari, fowlkes_mallows_score as fmi
from sklearn.mixture import GaussianMixture
from threadpoolctl import threadpool_limits

KS = range(2, 14)
EVAL = 20000


def run(a):
    F = np.load(a.cache)["F"]; ev = np.random.default_rng(999).choice(len(F), EVAL, replace=False); L = {}; T = []
    with threadpool_limits(a.threads):
        for r in map(int, a.runs.split(",")):
            i = slice(None) if a.n == 0 else np.random.default_rng(1000 + r).choice(len(F), a.n, replace=False)
            for k in KS:
                t = time.perf_counter(); g = GaussianMixture(k, reg_covar=1e-6, tol=1e-3, max_iter=100, random_state=r).fit(F[i])
                T.append((a.n, r, k, time.perf_counter() - t)); L[f"{k}_{r}"] = g.predict(F[ev]).astype(np.int8)
    np.savez(f"{a.out}_{a.n}_{a.runs.replace(',', '')}.npz", T=np.array(T), **L)


def run2(a):
    from prescreen_gmm_kscan import moments, squashed_em
    from sklearn.cluster import MiniBatchKMeans
    F = np.load(a.cache)["F"]; ev = np.random.default_rng(999).choice(len(F), EVAL, replace=False); L = {}; T = []; tc = 0.0
    with threadpool_limits(a.threads):
        if a.method == "moments":
            t = time.perf_counter(); C = moments(F, MiniBatchKMeans(a.n, n_init=1, max_iter=10, batch_size=8192, random_state=0).fit_predict(F)); tc = time.perf_counter() - t
        for r in map(int, a.runs.split(",")):
            i = np.random.default_rng(1000 + (0 if a.method == "fixedsub" else r)).choice(len(F), a.n, replace=False)
            for k in KS:
                t = time.perf_counter()
                if a.method == "moments": g = squashed_em(*C, k, r)
                else:
                    g = GaussianMixture(k, reg_covar=1e-6, tol=1e-3, max_iter=100, random_state=r).fit(F[i])
                    if a.method == "warm":
                        g = GaussianMixture(k, reg_covar=1e-6, tol=1e-3, max_iter=100, weights_init=g.weights_, means_init=g.means_, precisions_init=g.precisions_, random_state=r).fit(F)
                T.append((a.n, r, k, time.perf_counter() - t)); L[f"{k}_{r}"] = g.predict(F[ev]).astype(np.int8)
    T[0] = (*T[0][:3], T[0][3] + tc)
    np.savez(f"{a.out}_{a.method}-{a.n}_{a.runs.replace(',', '')}.npz", T=np.array(T), **L)


def curve(L, runs):
    p = {k: [fmi(L[k, i], L[k + 1, j]) for i, j in itertools.permutations(runs, 2)] for k in KS if k + 1 in KS}
    return pd.Series({k: np.mean(p[k] + p[k - 1]) for k in KS if k in p and k - 1 in p})


def report(a):
    import glob
    D, T = {}, []
    for f in glob.glob(a.out + "_*_*.npz"):
        z = np.load(f); n = f.split("_")[-2]; n = int(n) if n.isdigit() else n; T += [(n, *q[1:]) for q in z["T"]]
        for x in z.files:
            if x != "T": D.setdefault(n, {})[tuple(map(int, x.split("_")))] = z[x]
    T = pd.DataFrame(T, columns=["n", "run", "K", "s"]); C = {n: curve(L, range(8)) for n, L in D.items()}
    halves = {int(curve(D[0], h).idxmax()) for h in itertools.combinations(range(8), 4)}
    print("full-data best K from random halves of its own runs:", sorted(halves))
    rows = []
    for n, L in sorted(D.items(), key=lambda q: str(q[0])):
        gaps = []; 
        for k in KS:
            base = np.median([ari(D[0][k, i], D[0][k, j]) for i, j in itertools.combinations(range(8), 2)])
            v = base if n == 0 else np.median([ari(L[k, i], D[0][k, j]) for i in range(8) for j in range(8)]); gaps.append(v - base)
        rows.append(dict(n=n or "all", best_K=int(C[n].idxmax()), curve_r=np.corrcoef(C[n], C[0])[0, 1], max_curve_gap=(C[n] - C[0]).abs().max(),
                         worst_ari_gap=min(gaps), median_ari_gap=np.median(gaps), fit_s=T[T.n == n].s.sum()))
    d = pd.DataFrame(rows); d["fit_speedup"] = d.fit_s.max() / d.fit_s; print(d.round(3).to_string(index=False)); print(pd.DataFrame(C).round(3).T.to_string())
    d.to_csv(a.out + "_summary.tsv", sep="\t", index=False); pd.DataFrame(C).to_csv(a.out + "_curves.tsv", sep="\t"); T.to_csv(a.out + "_times.tsv", sep="\t", index=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["run", "run2", "report"]); ap.add_argument("--cache"); ap.add_argument("--out", required=True)
    ap.add_argument("--method", choices=["moments", "fixedsub", "warm"])
    ap.add_argument("--n", type=int, default=0); ap.add_argument("--runs", default="0,1,2,3,4,5,6,7"); ap.add_argument("--threads", type=int, default=2); a = ap.parse_args(); globals()[a.cmd](a)
