#!/usr/bin/env python3
"""Same LMSD features, different last stage. Question: what does the landmark graph cost in accuracy and
save in time compared with the usual graph over all cells?
  landmark   LMSD (landmarks per scale, one graph)
  cell_knn   exact-size alternative: 15-NN graph over all cells (UMAP weights), Leiden, resolution search
  gmm        full-covariance GMM on all cells (k-means start, 1 init)
  kmeans     k-means on all cells
Resolution search, Leiden library, K and seeds are identical for landmark and cell_knn."""
import argparse, json, sys, time
import igraph as ig, numpy as np, pandas as pd, scipy.sparse as sps
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score as ari, normalized_mutual_info_score as nmi
from sklearn.mixture import GaussianMixture
from threadpoolctl import threadpool_limits
import lmsd
ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--sections"); ap.add_argument("--out"); a = ap.parse_args(); f = np.load(a.data); D = {k: f[k] for k in f.files}; X0 = sps.csr_matrix((D["data"], D["indices"], D["indptr"]), shape=D["shape"]); R = []


class Cells(lmsd.Landmarks):
    def __init__(self, F):
        import scanpy as sc, anndata as ad
        d = ad.AnnData(F); sc.pp.neighbors(d, n_neighbors=15, use_rep="X", random_state=0); W = sps.triu(d.obsp["connectivities"], 1).tocoo(); self.g = ig.Graph(n=len(F), edges=np.c_[W.row, W.col], edge_attrs={"weight": W.data})
    def fit(self, K, seed=0): return self.landmark_labels(K, seed)


with threadpool_limits(8):
    Cells(np.random.default_rng(0).normal(size=(9000, 60)).astype(np.float32))  # compile once, not timed
    for s in a.sections.split(","):
        i = np.flatnonzero(D["section"] == s); d, u = D["division"][i], D["substructure"][i]; ok = (np.char.find(d, "unassigned") < 0) & (d != "nan"); oks = (np.char.find(u, "unassigned") < 0) & (u != "nan"); K = int((np.unique(d[ok], return_counts=True)[1] >= 0.005 * ok.sum()).sum()); Fs = lmsd.features([(X0[i].astype(np.float32), D["xy"][i])], **lmsd.DEFAULT); F = np.hstack(Fs)
        for h in ("landmark", "cell_knn", "kmeans", "gmm"):
            t = time.perf_counter(); g = lmsd.Landmarks(Fs, **lmsd.DEFAULT) if h == "landmark" else Cells(F) if h == "cell_knn" else None; tg = time.perf_counter() - t; L = {}; tc = {}
            for k in (K, 25):
                t = time.perf_counter(); L[k] = g.fit(k) if g else KMeans(k, n_init=4, random_state=0).fit_predict(F) if h == "kmeans" else GaussianMixture(k, random_state=0, max_iter=100, reg_covar=1e-4).fit_predict(F.astype(np.float64)); tc[k] = time.perf_counter() - t
            R.append(dict(section=s, n=len(i), head=h, K=K, got=len(np.unique(L[K])), got25=len(np.unique(L[25])), ari_div=ari(d[ok], L[K][ok]), nmi_sub=nmi(u[oks], L[25][oks]), graph_s=tg, cluster25_s=tc[25], total25_s=tg + tc[25])); print(json.dumps(R[-1]), flush=True)
        pd.DataFrame(R).to_csv(a.out, sep="\t", index=False)
