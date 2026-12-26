#!/usr/bin/env python3
"""Derived inputs. --thin: binomial thinning of counts to a fraction (six sections of mice 2-3 fixed in
advance: a small, a medium and a large one per animal). --joint: whole sections of mouse 3 put side by
side as one 'section' (coordinates shifted so sections never touch), nested sets of growing size."""
import argparse, numpy as np, scipy.sparse as sps
ap = argparse.ArgumentParser(); ap.add_argument("--thin", action="store_true"); ap.add_argument("--joint", action="store_true"); ap.add_argument("--dir", default="D:/dl_eff/abca"); a = ap.parse_args()
def load(p): f = np.load(p); return sps.csr_matrix((f["data"], f["indices"], f["indptr"]), shape=f["shape"]), {k: f[k] for k in ("xy", "section", "division", "structure", "substructure")}
def save(p, X, m): np.savez(p, data=X.data.astype(np.float32), indices=X.indices, indptr=X.indptr, shape=X.shape, **m); print(p, X.shape, flush=True)
if a.thin:
    S = ["Zhuang-ABCA-2.017", "Zhuang-ABCA-2.036", "Zhuang-ABCA-2.055", "Zhuang-ABCA-3.012", "Zhuang-ABCA-3.019", "Zhuang-ABCA-3.022"]; X, M = [], []
    for q in ("m2", "m3"): x, m = load(f"{a.dir}/{q}.npz"); i = np.flatnonzero(np.isin(m["section"], S)); X.append(x[i]); M.append({k: v[i] for k, v in m.items()}); del x
    X = sps.vstack(X).tocsr(); M = {k: np.concatenate([m[k] for m in M]) for k in M[0]}
    for f in (0.5, 0.25, 0.1): Y = X.copy(); Y.data = np.random.default_rng(0).binomial(np.rint(X.data).astype(int), f).astype(np.float32); Y.eliminate_zeros(); k = np.asarray(Y.sum(1)).ravel() >= 1; print(f, "kept", k.mean(), "median counts", np.median(np.asarray(Y.sum(1)))); save(f"{a.dir}/thin{f}.npz", Y[k], {q: v[k] for q, v in M.items()})
if a.joint:
    x, m = load(f"{a.dir}/m3.npz"); S, n = np.unique(m["section"], return_counts=True); o = np.random.default_rng(0).permutation(len(S)); c = np.cumsum(n[o])
    for t in (125000, 250000, 500000, 1000000, 2000000):
        T = S[o[: min(len(S), np.searchsorted(c, t) + 1)]]; i = np.flatnonzero(np.isin(m["section"], T)); q = {k: v[i].copy() for k, v in m.items()}; q["source"] = q["section"].copy(); j = np.searchsorted(np.sort(T), q["section"]); q["xy"] = q["xy"].astype(float) + np.c_[j % 10, j // 10] * 20.0; q["section"] = np.full(len(i), f"joint{t//1000}k"); save(f"{a.dir}/joint{t//1000}k.npz", x[i], q)
