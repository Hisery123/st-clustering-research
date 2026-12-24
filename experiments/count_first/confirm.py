#!/usr/bin/env python3
"""FROZEN confirmation on animal 2 (never inspected before this file was committed).

Sections: 10, evenly spaced over the sorted section labels that hold >=8,000 cells.
Primary method  spatial20|2,8,32 : log-normalise, z-score genes, top-20 axes of between-neighbour
                covariance, random-walk means at 2/8/32 steps, centre-cell block dropped, CellCharter GMM.
H1 vs official CellCharter (scVI10|ring3+self): median paired dARI_division >= +0.03, wins >= 8/10,
   median dNMI_substructure >= 0.
H2 vs scVI10|2,8,32: median paired dARI_division >= -0.03.
H3 pooling alone, scVI10|2,8,32 vs scVI10|ring3+self: dARI_division >= +0.03, wins >= 8/10.
Cost: feature preparation >= 10x faster than scVI training on the same cells.
Secondary, no gate: scVI10|ring3 (drop centre only), scVI10|ring6+self (wider official rings),
   zPCA20|2,8,32 (no spatial axes), spatial20|8 (single scale), PCA10|ring3+self.
Per section: median over 3 GMM seeds. No parameter may change after results are seen.
"""
from screen3 import *


def chosen(M):
    s, n = np.unique(M["section"], return_counts=True); s = s[n >= 8000]; return s[np.linspace(0, len(s) - 1, 10).round().astype(int)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--scvi", default=""); ap.add_argument("--out"); ap.add_argument("--part", type=int, default=0); ap.add_argument("--parts", type=int, default=1); ap.add_argument("--list", action="store_true"); a = ap.parse_args()
    X, M = load(a.data); S = chosen(M)
    if a.list: print(",".join(S)); raise SystemExit
    keep = np.isin(M["section"], S); X = X[keep]; M = {k: v[keep] for k, v in M.items()}; Zs = np.load(a.scvi)["z"]; assert len(Zs) == X.shape[0]; R = []
    for s in S[a.part::a.parts]:
        i = M["section"] == s; m = {k: v[i] for k, v in M.items()}; x = X[i]; A = graph(m["xy"], m["section"]); W = rings(A, 6); T = {}
        t = time.perf_counter(); z = embed(x, A, "logz", 20); V = {"spatial20|2,8,32": pyramid(z, A, (2, 8, 32))}; prep = time.perf_counter() - t; q = Zs[i]
        V["scVI10|ring3+self"] = [q] + pool(q, W[:3]); V["scVI10|2,8,32"] = pyramid(q, A, (2, 8, 32)); V["scVI10|ring3"] = pool(q, W[:3]); V["scVI10|ring6+self"] = [q] + pool(q, W)
        V["zPCA20|2,8,32"] = pyramid(zpca(x, 20), A, (2, 8, 32)); V["spatial20|8"] = pyramid(z, A, (8,)); p = log_pca(x, 10); V["PCA10|ring3+self"] = [p] + pool(p, W[:3])
        for k, F in V.items(): R += [dict(section=s, n=x.shape[0], variant=k, prep_s=prep if k == "spatial20|2,8,32" else np.nan, **r) for r in score(np.hstack(F), m, 3)]
        pd.DataFrame(R).to_csv(a.out, sep="\t", index=False)
