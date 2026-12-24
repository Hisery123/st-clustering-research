#!/usr/bin/env python3
"""Development on animal 4: which clusterer on micro-clusters? BANKSY's advantage on section 001 came
from Leiden, not from its features, so the Gaussian mixture is the suspect.

landmark graph: every cell links to its r nearest micro-centroids; W = Z'Z counts shared cells, so edge
weights follow cell density. Leiden on W costs O(M r^2), independent of the number of cells."""
import argparse, itertools, sys, time
from pathlib import Path
import igraph as ig, leidenalg as la, numpy as np, pandas as pd, scipy.sparse as sps
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial import cKDTree
from sklearn.cluster import KMeans, MiniBatchKMeans
from sklearn.metrics import adjusted_rand_score as ari, normalized_mutual_info_score as nmi
from sklearn.mixture import GaussianMixture
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "efficiency_route"))
from core import graph, pyramid
from prescreen_gmm_kscan import moments, squashed_em


def spatial_axes(X, A, d):
    n = np.asarray(X.sum(1)).ravel(); Y = np.log1p(sps.diags((np.median(n) / n).astype(np.float32)) @ X).toarray(); Y -= Y.mean(0); Y /= np.maximum(Y.std(0), 1e-4); g = np.asarray(A.sum(1)).ravel(); q = Y.T @ g / g.sum(); C = (Y.T @ (A @ Y)).astype(np.float64) / g.sum(); return Y @ np.linalg.eigh((C + C.T) / 2 - np.outer(q, q))[1][:, ::-1][:, :d].astype(np.float32)


def pca(F, d): F = F - F.mean(0); return (F @ np.linalg.eigh(F.T @ F)[1][:, ::-1][:, :d]).astype(np.float32)


def landmark(F, C, r=5):
    j = cKDTree(C).query(F, r, workers=8)[1]; Z = sps.csr_matrix((np.full(j.size, 1 / r), j.ravel(), np.arange(0, j.size + 1, r)), shape=(len(F), len(C))); W = (Z.T @ Z).tocoo(); k = W.row < W.col
    return ig.Graph(n=len(C), edges=np.c_[W.row[k], W.col[k]], edge_attrs={"weight": W.data[k]}), j[:, 0]


def leiden_k(g, K, seed=0, it=20):
    lo, hi, best = 1e-3, 20.0, None
    for _ in range(it):
        r = np.sqrt(lo * hi); y = np.array(la.find_partition(g, la.RBConfigurationVertexPartition, weights="weight", resolution_parameter=r, n_iterations=-1, seed=seed).membership); m = y.max() + 1
        if best is None or abs(m - K) < abs(best.max() + 1 - K): best = y
        if m == K: break
        lo, hi = (r, hi) if m < K else (lo, r)
    return best


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--section"); ap.add_argument("--out"); a = ap.parse_args(); f = np.load(a.data); i = np.flatnonzero(np.char.endswith(f["section"], a.section)); X = sps.csr_matrix((f["data"], f["indices"], f["indptr"]), shape=f["shape"])[i].astype(np.float32); xy, d, s = f["xy"][i], f["division"][i], f["substructure"][i]; ok = (np.char.find(d, "unassigned") < 0) & (d != "nan"); oks = (np.char.find(s, "unassigned") < 0) & (s != "nan"); K = int((np.unique(d[ok], return_counts=True)[1] >= 0.005 * ok.sum()).sum())
    A = graph(xy, np.zeros(len(xy), int)); z = spatial_axes(X, A, 20); R = []; P = dict(zip((2, 4, 8, 16, 32, 64), pyramid(z, A, (2, 4, 8, 16, 32, 64))))
    for st in ((2, 8, 32), (16,), (32,), (4, 16, 64), (8, 32)):
        F = np.hstack([P[t] for t in st]); F = pca(F, 30) if F.shape[1] > 30 else F; t0 = time.perf_counter(); km = MiniBatchKMeans(min(4000, len(F) // 20), n_init=1, max_iter=10, batch_size=8192, random_state=0).fit(F); C = km.cluster_centers_; g, lab = landmark(F, C); t1 = time.perf_counter() - t0; D = F.astype(np.float64); u, lb = np.unique(lab, return_inverse=True); mo = moments(D, lb); E = D[:: max(1, len(D) // 20000)]; w = np.bincount(lb); LK = linkage(C[u], "ward")

        def ward(k): return fcluster(LK, k, "maxclust")[lb]
        T = {"gmm_micro": lambda k: max((squashed_em(*mo, k, q) for q in range(4)), key=lambda h: h.score(E)).predict(D), "leiden_landmark": lambda k: leiden_k(g, k)[lab], "kmeans": lambda k: KMeans(k, n_init=4, random_state=0).fit(C[u], sample_weight=w).labels_[lb], "ward": ward, "gmm_tied": lambda k: GaussianMixture(k, covariance_type="tied", random_state=0, n_init=1, max_iter=200).fit(D[:: max(1, len(D) // 30000)]).predict(D)}
        for c, h in T.items():
            t2 = time.perf_counter(); y, v = h(K), h(25); R.append(dict(section=a.section, steps=str(st), clusterer=c, K=K, got=len(np.unique(y)), got25=len(np.unique(v)), ari_div=ari(d[ok], y[ok]), nmi_div=nmi(d[ok], y[ok]), nmi_sub=nmi(s[oks], v[oks]), sec=time.perf_counter() - t2, micro_s=t1))
        pd.DataFrame(R).to_csv(a.out, sep="\t", index=False)
