"""LMSD (working name): Landmark Multi-Scale Domains. Training-free, CPU-only spatial domains for
single-cell-resolution data with up to millions of cells.

1 normalise    counts / total, log1p, z-score per gene
2 axes         top-d eigenvectors of the between-neighbour gene covariance (measurement noise that is
               independent between cells is absent from its expectation)
3 diffusion    random-walk means of the d scores after each scale t in `steps`; the unsmoothed cell is left out
4 landmarks    per scale, M k-means centres; every cell links to its r nearest centres
5 graph        W = Z'Z over the landmarks of ALL scales (edge = number of cells shared), Leiden on W
6 labels       each cell takes the majority domain of its r x len(steps) landmarks
K selection    mean pairwise ARI of cell labels between Leiden seeds, over a range of K (graph is reused)
Memory: genes x cells is held dense for one section at a time; everything global is cells x d or M x M."""
import igraph as ig, leidenalg as la, numpy as np, scipy.sparse as sps
from sklearn.cluster import MiniBatchKMeans
from core import graph, pyramid

DEFAULT = dict(d=20, steps=(4, 16, 64), M=4000, r=5, axes="spatial", self_block=False, head="multi", scale=True)


def features(parts, d=20, steps=(4, 16, 64), axes="spatial", self_block=False, scale=True, **_):
    """parts: list of (counts csr, xy), one per section. Returns per-scale features stacked over sections."""
    tot = [np.asarray(X.sum(1)).ravel() for X, _ in parts]; med = np.median(np.concatenate(tot)); N = sum(map(len, tot)); L = []; m = v = 0
    for (X, _), n in zip(parts, tot):
        Y = (sps.diags((med / np.maximum(n, 1)).astype(np.float32)) @ X).tocsr(); Y.data = np.log1p(Y.data); m = m + np.asarray(Y.sum(0), np.float64).ravel(); Q = Y.copy(); Q.data **= 2; v = v + np.asarray(Q.sum(0), np.float64).ravel(); L.append(Y)
    m /= N; sd = np.sqrt(np.maximum(v / N - m ** 2, 1e-8)) if scale else np.ones_like(m); As = [graph(xy, np.zeros(len(xy), int)) for _, xy in parts]; C = q = w = 0; s = (1 / sd).astype(np.float32)
    for Y, A in zip(L, As):
        D = Y.toarray() * s; g = np.asarray(A.sum(1)).ravel() if axes == "spatial" else np.ones(len(D)); C = C + (D.T @ (A @ D if axes == "spatial" else D)).astype(np.float64); q = q + D.T.astype(np.float64) @ g; w += g.sum()
    V = np.linalg.eigh((C + C.T) / 2 / w - np.outer(q / w, q / w))[1][:, ::-1][:, :d]; B = (s[:, None] * V).astype(np.float32); mu = (m @ B).astype(np.float32); P = []
    for Y, A in zip(L, As): z = np.asarray(Y @ B) - mu; P.append(([z] if self_block else []) + pyramid(z, A, steps))
    return [np.vstack(p).astype(np.float32) for p in zip(*P)]


def nearest(F, C, r, block=20000):
    c = (C ** 2).sum(1); J = np.empty((len(F), r), np.int32); e = np.empty(len(F), np.float32)
    for i in range(0, len(F), block): D = c - 2 * F[i:i + block] @ C.T; j = np.argpartition(D, r, 1)[:, :r]; J[i:i + block] = j
    return J


class Landmarks:
    def __init__(self, Fs, M=4000, r=5, head="multi", seed=0, fit_cells=200000, **_):
        if head != "multi": Fs = [np.hstack(Fs)]
        n = len(Fs[0]); M = min(M, n // 20); sub = np.random.default_rng(seed).choice(n, min(n, fit_cells), replace=False); J = []
        for q, F in enumerate(Fs): J.append(nearest(F, MiniBatchKMeans(M, n_init=1, max_iter=10, batch_size=8192, random_state=seed).fit(F[sub]).cluster_centers_, r) + q * M)
        j = np.hstack(J); T = M * len(Fs); self.Z = sps.csr_matrix((np.full(j.size, 1 / r, np.float32), j.ravel(), np.arange(0, j.size + 1, j.shape[1])), shape=(n, T)); W = (self.Z.T @ self.Z).tocoo(); k = W.row < W.col; self.g = ig.Graph(n=T, edges=np.c_[W.row[k], W.col[k]], edge_attrs={"weight": W.data[k]}); self.T = T

    def leiden(self, res, seed=0): return np.array(la.find_partition(self.g, la.RBConfigurationVertexPartition, weights="weight", resolution_parameter=res, n_iterations=-1, seed=seed).membership)

    def landmark_labels(self, K, seed=0, it=20):
        lo, hi, best = 1e-3, 20.0, None
        for _ in range(it):
            res = np.sqrt(lo * hi); y = self.leiden(res, seed); m = y.max() + 1
            if best is None or abs(m - K) < abs(best.max() + 1 - K): best = y
            if m == K: break
            lo, hi = (res, hi) if m < K else (lo, res)
        return best

    def cells(self, y): return np.asarray((self.Z @ sps.csr_matrix((np.ones(len(y), np.float32), (np.arange(len(y)), y)))).toarray().argmax(1)).ravel() if self.Z.shape[0] < 300000 else np.concatenate([(self.Z[i:i + 200000] @ np.eye(y.max() + 1, dtype=np.float32)[y]).argmax(1) for i in range(0, self.Z.shape[0], 200000)])

    def fit(self, K, seed=0): return self.cells(self.landmark_labels(K, seed))

    def select(self, Ks, seeds=4, cells=20000):
        from sklearn.metrics import adjusted_rand_score as ari
        i = np.random.default_rng(0).choice(self.Z.shape[0], min(cells, self.Z.shape[0]), replace=False); Z = self.Z[i]; S = {}
        for K in Ks: L = [(Z @ np.eye(y.max() + 1, dtype=np.float32)[y]).argmax(1) for y in (self.landmark_labels(K, s) for s in range(seeds))]; S[K] = np.mean([ari(L[a], L[b]) for a in range(seeds) for b in range(a)])
        return S
