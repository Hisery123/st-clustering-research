#!/usr/bin/env python3
"""Prescreen: Fisher-information-preserving gene merging for count-based deconvolution.

y_g ~ Poisson(b_g' x).  Summing genes within groups keeps counts Poisson with profile
sum(b_g), so any count model stays applicable. At a working point x0 (mu = B x0) the
information lost by merging is the weighted within-group scatter of r_g = b_g / mu_g
(weights mu_g); whitening by J^-1/2 makes weighted k-means minimise the RELATIVE loss
tr(J^-1 (J - J_merged)) / K. Zero loss iff profiles inside a group are proportional.

Simulation: real UMI references, cells split 50/50 into reference and spot-generating
pools (disjoint); spots = 10 cells of up to 4 types, thinned to a target depth, optional
gene-wise lognormal platform effect. Fixed before the first run (gate, both datasets):
  M<=200 merged features: median-over-conditions JSD within +2% of all genes and no
  condition worse than +5%; better than the best same-M selection; >=10x solver speed-up.

Round 2 (--fano, new replicates; same gate, reference = all genes with the same weights):
real cells are over-dispersed, so use v_g = mu_g * F_g with F_g the within-type Fano factor
of the reference cells, shrunk to the spot depth. The same identity holds with
r_g = b_g / v_g and weights v_g, so noisy and clean genes are no longer merged together.
"""
import argparse, time
import anndata as ad, numpy as np, pandas as pd, scipy.sparse as sps
from scipy.linalg import solve_triangular
from scipy.optimize import nnls
from sklearn.cluster import KMeans
from threadpoolctl import threadpool_limits


def irls(Y, B, F=1.0, T=5):
    """PR-NNLS style solver (OLS start, T Poisson reweightings), Gram form: O(G K^2) per spot/iteration."""
    P = np.empty((len(Y), B.shape[1])); eps = 1e-10 * np.trace(B.T @ B) / B.shape[1]
    for i, y in enumerate(Y):
        w = np.ones(len(B))
        for _ in range(T + 1):
            Bw = B * w[:, None]; A = Bw.T @ B; A.flat[::len(A) + 1] += eps if w[0] == 1 and w[-1] == 1 else 1e-9 * np.trace(A)
            R = np.linalg.cholesky(A); x = nnls(R.T, solve_triangular(R, Bw.T @ y, lower=True))[0]
            w = 1 / (np.maximum(B @ x, 1e-3) * F)
        P[i] = x / x.sum()
    return P


def em(Y, B, it=300):
    """Exact Poisson MLE by EM touching only non-zero counts: the strong sparse all-gene baseline."""
    s = B.sum(0); P = np.empty((len(Y), B.shape[1]))
    for i, y in enumerate(Y):
        nz = np.flatnonzero(y); b = B[nz]; v = y[nz]; x = np.full(B.shape[1], v.sum() / s.sum())
        for _ in range(it):
            x *= (v / np.maximum(b @ x, 1e-12)) @ b / s
        P[i] = x / x.sum()
    return P


def jsd(p, q):
    m = (p + q) / 2
    k = lambda a: np.where(a > 0, a * np.log2(np.maximum(a, 1e-300) / np.maximum(m, 1e-300)), 0).sum(1)
    return ((k(p) + k(q)) / 2).mean()


def info(B, x0, F=1.0):
    v = B @ x0 * F; return (B / v[:, None]).T @ B


def groups(B, x0, M, F=1.0, seed=0):
    mu = B @ x0 * F; L = np.linalg.cholesky(info(B, x0, F)); r = solve_triangular(L, (B / mu[:, None]).T, lower=True).T
    return KMeans(M, n_init=1, max_iter=50, random_state=seed).fit_predict(r, sample_weight=mu)


def fano_round(a, B, S, truth, x0, X, ref, t, types, keep, rng):
    K = len(types); mu = B @ x0; V = 0.0
    for c in types:
        Z = X[ref & (t == c)][:, keep]; m = np.asarray(Z.mean(0)).ravel(); V = V + (np.asarray(Z.multiply(Z).mean(0)).ravel() - m * m) / K
    F1 = np.maximum(V / mu, 1.0); rows = []
    with threadpool_limits(1):
        for depth in (500, 5000):
            F = 1 + (F1 - 1) * min(1.0, depth / np.median(S.sum(1))); J = info(B, x0, F); Ji = np.linalg.inv(J)
            contrib = np.einsum("gi,ij,gj->g", B, Ji, B) / (mu * F); I = sps.identity(len(B), format="csr"); red = {("all", len(B)): I}
            for M in (100, 200, 500):
                g = groups(B, x0, M, F); red["merge", M] = sps.csr_matrix((np.ones(len(g)), (g, np.arange(len(g)))), shape=(M, len(g)))
                red["select_info", M] = I[np.argsort(-contrib)[:M]]
            for sd in (0.0, 0.5):
                f = np.exp(rng.normal(0, sd, len(B))); Sd = S * f; Y = rng.poisson(Sd / Sd.sum(1, keepdims=True) * depth).astype(float)
                for (nm, M), R in red.items():
                    By = R @ B; my = By @ x0; ok = my > 0; Fy = np.where(ok, (R @ (mu * F)) / np.where(ok, my, 1), 1.0); Yr = (R @ Y.T).T
                    t1 = time.perf_counter(); P = irls(Yr, By, Fy); dt = time.perf_counter() - t1
                    rows.append(dict(data=a.name, rep=a.rep, depth=depth, platform_sd=sd, method=nm, M=M, jsd=jsd(truth, P), rmse=np.sqrt(((P - truth) ** 2).mean(1)).mean(),
                                     info_loss=1 - np.trace(Ji @ info(By[ok], x0, Fy[ok])) / K, ms_spot=dt / len(Y) * 1e3))
                P = irls(Y, B); rows.append(dict(data=a.name, rep=a.rep, depth=depth, platform_sd=sd, method="all_poisson", M=len(B), jsd=jsd(truth, P), rmse=np.sqrt(((P - truth) ** 2).mean(1)).mean(), info_loss=np.nan, ms_spot=np.nan))
    pd.DataFrame(rows).to_csv(a.out, sep="\t", index=False)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--h5ad", required=True); ap.add_argument("--name", required=True)
    ap.add_argument("--rep", type=int, default=0); ap.add_argument("--spots", type=int, default=150); ap.add_argument("--out", required=True)
    ap.add_argument("--fano", action="store_true")
    a = ap.parse_args(); rng = np.random.default_rng(100 + a.rep)
    d = ad.read_h5ad(a.h5ad); X = sps.csr_matrix(d.X).astype(float); t = d.obs["clusters"].astype(str).to_numpy(); types = np.unique(t); K = len(types)
    ref = np.zeros(len(t), bool)
    for c in types:
        i = rng.permutation(np.flatnonzero(t == c)); ref[i[: len(i) // 2]] = True
    B = np.column_stack([np.asarray(X[ref & (t == c)].mean(0)).ravel() for c in types]); keep = B.sum(1) > 0; B = B[keep]
    pool = {k: np.flatnonzero(~ref & (t == c)) for k, c in enumerate(types)}
    truth = np.zeros((a.spots, K)); S = np.zeros((a.spots, B.shape[0])); Xk = X[:, keep]
    for s in range(a.spots):
        k = rng.choice(K, rng.integers(1, 5), replace=False); n = rng.multinomial(10, rng.dirichlet(np.ones(len(k))))
        truth[s, k] = n / 10
        S[s] = np.asarray(Xk[np.concatenate([rng.choice(pool[j], m) for j, m in zip(k, n)])].sum(0)).ravel()
    x0 = np.full(K, 1 / K); mu = B @ x0
    if a.fano:
        return fano_round(a, B, S, truth, x0, X, ref, t, types, keep, rng)
    J = info(B, x0); Ji = np.linalg.inv(J)
    contrib = np.einsum("gi,ij,gj->g", B, Ji, B) / mu
    U = np.linalg.qr(np.log1p(B / B.sum(0) * 1e4))[0]; lev = (U ** 2).sum(1)
    red = {("all", len(B)): sps.identity(len(B), format="csr")}; tg = {}
    for M in (50, 100, 200, 500):
        t0 = time.perf_counter(); g = groups(B, x0, M); tg[M] = time.perf_counter() - t0
        for nm, lab in (("merge", g), ("random_merge", rng.permutation(g))):
            red[nm, M] = sps.csr_matrix((np.ones(len(lab)), (lab, np.arange(len(lab)))), shape=(M, len(lab)))
        for nm, sc in (("select_info", contrib), ("select_leverage", lev)):
            red[nm, M] = sps.identity(len(B), format="csr")[np.argsort(-sc)[:M]]
    rows = []
    with threadpool_limits(1):
        for depth in (500, 5000):
            for sd in (0.0, 0.5):
                f = np.exp(rng.normal(0, sd, len(B))); Sd = S * f; Y = rng.poisson(Sd / Sd.sum(1, keepdims=True) * depth).astype(float)
                for (nm, M), R in red.items():
                    By = R @ B; t0 = time.perf_counter(); Yr = (R @ Y.T).T; t1 = time.perf_counter(); P = irls(Yr, By); t2 = time.perf_counter()
                    r = dict(data=a.name, rep=a.rep, depth=depth, platform_sd=sd, method=nm, M=M, jsd=jsd(truth, P), rmse=np.sqrt(((P - truth) ** 2).mean(1)).mean(),
                             info_loss=1 - np.trace(Ji @ info(By[By @ x0 > 0], x0)) / K, ms_spot=(t2 - t1) / len(Y) * 1e3, reduce_ms_spot=(t1 - t0) / len(Y) * 1e3, group_s=tg.get(M, 0) if nm == "merge" else 0)
                    rows.append(r)
                t1 = time.perf_counter(); P = em(Y, B); rows.append(dict(data=a.name, rep=a.rep, depth=depth, platform_sd=sd, method="all_sparseEM", M=len(B), jsd=jsd(truth, P),
                            rmse=np.sqrt(((P - truth) ** 2).mean(1)).mean(), info_loss=0, ms_spot=(time.perf_counter() - t1) / len(Y) * 1e3, reduce_ms_spot=0, group_s=0))
    pd.DataFrame(rows).to_csv(a.out, sep="\t", index=False); print(a.name, a.rep, "genes", len(B), "nnz/spot", (Y > 0).sum(1).mean().round())


if __name__ == "__main__":
    main()
