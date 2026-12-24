#!/usr/bin/env python3
"""Second development round on animal 4: axes, dimension, scales, dropping the centre cell."""
import argparse, time
from screen import *


def spatial_axes(Y, A, d):
    """Top eigenvectors of the symmetrised between-neighbour covariance of the columns of Y (sparse)."""
    w = np.asarray(A.sum(1)).ravel(); m = np.asarray(Y.T @ w).ravel() / w.sum(); C = (Y.T @ (A @ Y)).toarray() / w.sum(); return np.linalg.eigh((C + C.T) / 2 - np.outer(m, m))[1][:, ::-1][:, :d]


def embed(X, A, kind, d):
    n = np.asarray(X.sum(1)).ravel(); Y = sps.diags((np.median(n) / n).astype(np.float32)) @ X
    if kind.startswith("log"): Y = np.log1p(Y)
    if kind.endswith("z"):
        m = np.asarray(Y.mean(0)).ravel(); sd = np.sqrt(np.maximum(np.asarray(Y.multiply(Y).mean(0)).ravel() - m ** 2, 1e-8)); Y = Y @ sps.diags((1 / sd).astype(np.float32))
    elif not kind.startswith("log"): p = np.asarray(X.sum(0)).ravel(); Y = Y @ sps.diags((1 / np.sqrt(np.maximum(p / p.sum(), 1e-12))).astype(np.float32))
    return np.asarray(Y.tocsr() @ spatial_axes(Y.tocsr(), A, d), np.float32)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--out"); ap.add_argument("--section"); ap.add_argument("--thin", type=float, default=1); ap.add_argument("--seeds", type=int, default=2); a = ap.parse_args()
    X, M = load(a.data, a.thin); i = np.array([s.endswith(a.section) for s in M["section"]]); X = X[i]; m = {k: v[i] for k, v in M.items()}; A = graph(m["xy"], m["section"]); V = {}
    P = lambda z, s: pyramid(z, A, s)
    for k in ("chi", "log", "logz"):
        z = embed(X, A, k, 20)
        V[f"{k}10|2,8,32"] = [z[:, :10]] + P(z[:, :10], (2, 8, 32))
        if k != "log": V[f"{k}20|2,8,32"] = [z] + P(z, (2, 8, 32))
        V[f"{k}10|noself"] = P(z[:, :10], (2, 8, 32)); V[f"{k}20|8"] = P(z, (8,)); V[f"{k}20|2,16 noself"] = P(z, (2, 16)); V[f"{k}10|4,16,64 noself"] = P(z[:, :10], (4, 16, 64))
    z = log_pca(X, 20); V["logpca10|noself"] = P(z[:, :10], (2, 8, 32)); V["logpca20|2,16 noself"] = P(z, (2, 16))
    R = [dict(section=a.section, variant=k, **q) for k, F in V.items() for q in score(np.hstack(F), m, a.seeds)]; pd.DataFrame(R).to_csv(a.out, sep="\t", index=False)
