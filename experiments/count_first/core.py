"""Building blocks: graph, linear count embeddings, depth-weighted multi-scale pooling."""
import numpy as np, scipy.sparse as sps
from scipy.spatial import Delaunay


def graph(xy, section, trim=99):
    R, C = [], []
    for s in np.unique(section):
        i = np.flatnonzero(section == s); t = Delaunay(xy[i]).simplices
        e = np.unique(np.sort(np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [0, 2]]]), 1), axis=0)
        d = np.linalg.norm(xy[i[e[:, 0]]] - xy[i[e[:, 1]]], axis=1); e = i[e[d <= np.percentile(d, trim)]]
        R += [e[:, 0], e[:, 1]]; C += [e[:, 1], e[:, 0]]
    R, C = np.concatenate(R), np.concatenate(C)
    return sps.csr_matrix((np.ones(len(R), np.float32), (R, C)), shape=(len(xy),) * 2)


def rings(A, L=3):
    """CellCharter's hop rings (binary)."""
    A = A.astype(bool); hop = A; seen = (A + sps.identity(A.shape[0], dtype=bool, format="csr")).astype(bool); out = [hop.astype(np.float32)]
    for _ in range(L - 1):
        hop = (hop @ A) > seen; seen = seen + hop; out.append(hop.astype(np.float32))
    return out


def log_pca(X, d, seed=0):
    n = np.asarray(X.sum(1)).ravel(); Y = np.log1p(sps.diags((np.median(n) / n).astype(np.float32)) @ X)
    m = np.asarray(Y.mean(0)).ravel(); C = (Y.T @ Y).toarray() / Y.shape[0] - np.outer(m, m)
    return (Y @ np.linalg.eigh(C)[1][:, ::-1][:, :d] - m @ np.linalg.eigh(C)[1][:, ::-1][:, :d]).astype(np.float32)


def ca(X, d, A=None):
    """Correspondence-analysis row coordinates of cells, z_i = (x_i/n_i - p) V.

    Linear in counts, hence pooling counts over any set S and embedding the pool equals
    sum_S n_i z_i / sum_S n_i. If A is given, axes maximise covariance BETWEEN neighbouring
    cells (count noise is independent across cells, so it does not enter) instead of variance."""
    n = np.asarray(X.sum(1)).ravel().astype(np.float64); g = np.asarray(X.sum(0)).ravel(); p = g / g.sum(); keep = g > 0; s = np.where(keep, 1 / np.sqrt(np.maximum(p, 1e-12)), 0)
    if A is None:
        Y = sps.diags(1 / np.sqrt(n)) @ X; C = (Y.T @ Y).toarray(); C = C / n.sum() - np.outer(p, p)
    else:
        AX = A @ X; C = (X.T @ AX).toarray(); w = A @ n; t = n @ w; m = np.asarray(X.T @ w).ravel() / t; C = C / t; C = (C + C.T) / 2 - np.outer(m, m)
    V = np.linalg.eigh(s[:, None] * C * s[None])[1][:, ::-1][:, :d]; B = s[:, None] * V
    return ((sps.diags(1 / n) @ X) @ B - p @ B).astype(np.float32)


def pool(z, W, w=None):
    """Mean of z over each operator in W, weighted by w (counts per cell) if given."""
    w = np.ones(len(z), np.float32) if w is None else w.astype(np.float32); out = []
    for M in W:
        q = M @ w; out.append((M @ (z * w[:, None])) / np.maximum(q, 1e-9)[:, None])
    return out


def pyramid(z, A, steps, w=None):
    """Random-walk smoothing after the given cumulative step counts; O(edges x dims) per step."""
    w = np.ones(len(z), np.float32) if w is None else w.astype(np.float32); B = A + sps.identity(A.shape[0], dtype=np.float32, format="csr")
    P = (sps.diags(1 / np.asarray(B.sum(1)).ravel()).astype(np.float32) @ B).tocsr(); a, q, out = z * w[:, None], w, []
    for t in range(1, max(steps, default=0) + 1):
        a, q = P @ a, P @ q
        if t in steps: out.append(a / q[:, None])
    return out
