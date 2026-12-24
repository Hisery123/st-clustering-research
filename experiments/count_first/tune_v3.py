#!/usr/bin/env python3
"""Development on animal 4 only: can the 60-d multi-scale feature be compressed so that the K scan
is affordable, and does a second between-neighbour projection beat plain PCA for that?"""
from screen3 import *


def pca(F, d): F = F - F.mean(0); return (F @ np.linalg.eigh(F.T @ F)[1][:, ::-1][:, :d]).astype(np.float32)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--section"); ap.add_argument("--out"); a = ap.parse_args()
    X, M = load(a.data); i = np.array([s.endswith(a.section) for s in M["section"]]); X = X[i]; m = {k: v[i] for k, v in M.items()}; A = graph(m["xy"], m["section"]); z = embed(X, A, "logz", 20); P = pyramid(z, A, (2, 8, 32)); H = np.hstack(P); sc_ = np.hstack([p / np.sqrt((p ** 2).sum(1).mean()) for p in P])
    V = {"v1 60d": H, "v1>pca20": pca(H, 20), "v1>pca30": pca(H, 30), "balanced 60d": sc_, "balanced>pca20": pca(sc_, 20), "balanced>pca30": pca(sc_, 30), "z30|2,8,32>pca30": pca(np.hstack(pyramid(embed(X, A, "logz", 30), A, (2, 8, 32))), 30), "v2 16": pyramid(z, A, (16,))[0]}
    R = [dict(section=a.section, variant=k, **q) for k, F in V.items() for q in score(F, m, 3)]; pd.DataFrame(R).to_csv(a.out, sep="\t", index=False)
