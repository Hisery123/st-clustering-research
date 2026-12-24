#!/usr/bin/env python3
"""Third development round on animal 4: attribute the gain, and give every representation
(scVI, PCA, z-scored PCA, spatial axes) the same pooling so no baseline is handicapped."""
from screen2 import *


def zpca(X, d):
    n = np.asarray(X.sum(1)).ravel(); Y = np.log1p(sps.diags((np.median(n) / n).astype(np.float32)) @ X); m = np.asarray(Y.mean(0)).ravel(); C = (Y.T @ Y).toarray() / Y.shape[0] - np.outer(m, m); s = 1 / np.sqrt(np.maximum(np.diag(C), 1e-8))
    return np.asarray(Y @ (s[:, None] * np.linalg.eigh(s[:, None] * C * s[None])[1][:, ::-1][:, :d]), np.float32)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--scvi", default=""); ap.add_argument("--out"); ap.add_argument("--section"); ap.add_argument("--thin", type=float, default=1); ap.add_argument("--seeds", type=int, default=3); a = ap.parse_args()
    X, M = load(a.data, a.thin); i = np.array([s.endswith(a.section) for s in M["section"]]); X = X[i]; m = {k: v[i] for k, v in M.items()}; A = graph(m["xy"], m["section"]); W = rings(A, 3); V = {}
    Z = {"PCA10": log_pca(X, 10), "zPCA20": zpca(X, 20), "spatial20": embed(X, A, "logz", 20)}
    if a.scvi: Z["scVI10"] = np.load(a.scvi)["z"][i]
    for k, z in Z.items():
        P = pyramid(z, A, (2, 8, 32)); V[k + "|ring3+self"] = [z] + pool(z, W); V[k + "|2,8,32+self"] = [z] + P; V[k + "|2,8,32"] = P; V[k + "|2,16"] = pyramid(z, A, (2, 16))
    R = [dict(section=a.section, thin=a.thin, variant=k, **q) for k, F in V.items() for q in score(np.hstack(F), m, a.seeds)]; pd.DataFrame(R).to_csv(a.out, sep="\t", index=False)
