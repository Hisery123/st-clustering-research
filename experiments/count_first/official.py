#!/usr/bin/env python3
"""Run ONE official method on ONE section in its own process; save embedding, labels, cost.

Uses the authors' code (commit ids in OFFICIAL_BENCHMARK.md). Deviations, all forced:
  jsPCA    : its mutual-kNN builder allocates two dense n x n float64 arrays and compute_spca densifies the
             graph. `sparse_mutual_knn` returns the same matrix (checked by --selftest). Its script picks the
             number of components by ground truth; here the number is fixed in advance (label-free).
  BANKSY   : k (cluster number) is reached with bisection over the authors' LeidenPartition instead of
             their +-0.05 linear walk, which often stops short. AGF loop, PCA, SNN graph are theirs.
  RASP     : authors' R-free 'gmm' option (tied covariance = mclust EEE).
  SpatialLeiden: authors' search_resolution as documented.
Cost: wall time per stage and peak RSS of this process; data loading excluded from time."""
import argparse, contextlib, io, json, sys, threading, time, warnings
import numpy as np, psutil, scipy.sparse as sps
warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--section"); ap.add_argument("--method"); ap.add_argument("--param", type=json.loads, default={}); ap.add_argument("--K", type=lambda s: [int(v) for v in s.split(",") if v], default=[]); ap.add_argument("--out"); ap.add_argument("--threads", type=int, default=8); ap.add_argument("--platform", default="cell"); ap.add_argument("--selftest", action="store_true"); a = ap.parse_args()
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"): os.environ[v] = str(a.threads)
import anndata as ad, pandas as pd, scanpy as sc
sys.path.insert(0, os.environ.get("JSPCA", "D:/dl_eff/official/jsPCA"))
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
T, P = {}, dict(a.param); proc = psutil.Process(); peak = [0]


def watch():
    while True: peak[0] = max(peak[0], proc.memory_info().rss); time.sleep(0.1)


@contextlib.contextmanager
def lap(k):
    t = time.perf_counter()
    with contextlib.redirect_stdout(io.StringIO()): yield
    T[k] = T.get(k, 0) + time.perf_counter() - t


def sparse_mutual_knn(xy, k):
    from sklearn.neighbors import NearestNeighbors
    j = NearestNeighbors(n_neighbors=k, algorithm="auto").fit(xy).kneighbors(xy)[1]; A = sps.csr_matrix((np.ones(j.size), j.ravel(), np.arange(0, j.size + 1, k)), shape=(len(xy),) * 2); return A.multiply(A.T).tocsr()


def lib(d): sc.pp.normalize_total(d); sc.pp.log1p(d); return d


def bisect(fn, k, lo=0.01, hi=3.0, it=18):
    """Largest-effort search for exactly k clusters; returns the closest partition found and the number of runs."""
    best = None; n = 0
    while n < it:
        r = np.sqrt(lo * hi); y = np.asarray(fn(r)); m = len(np.unique(y)); n += 1
        if best is None or abs(m - k) < abs(best[1] - k): best = (y, m, r)
        if m == k: break
        lo, hi = (r, hi) if m < k else (lo, r)
    return (*best, n)


def run(X, xy, M):
    d = ad.AnnData(X, obs=pd.DataFrame({"x": xy[:, 0], "y": xy[:, 1]}, index=np.arange(len(xy)).astype(str)), obsm={"spatial": xy}); d.obs["celltype"] = "a"; L, N, F = {}, {}, None; m = a.method
    if m == "banksy":
        from banksy.initialize_banksy import initialize_banksy
        from banksy.embed_banksy import generate_banksy_matrix
        from banksy_utils.umap_pca import pca_umap
        from banksy.main import LeidenPartition
        lam, kg = P.get("lam", 0.8), P.get("k_geom", 15)
        with lap("features"):
            lib(d); d.X = d.X.tocsr() if P.get("sparse") else d.X.toarray(); b = initialize_banksy(d, ("x", "y", "spatial"), kg, nbr_weight_decay="scaled_gaussian", max_m=1, plt_edge_hist=False, plt_nbr_weights=False, plt_theta=False)
            b, _ = generate_banksy_matrix(d, b, [lam], 1, verbose=False); pca_umap(b, pca_dims=[20], plt_remaining_var=False); F = np.asarray(b["scaled_gaussian"][lam]["adata"].obsm["reduced_pc_20"]); del b, _
        if a.K:
            with lap("graph"): lp = LeidenPartition(F, num_nn=50, nns_have_weights=True, compute_shared_nn=True, filter_shared_nn=True, verbose=False)
            for k in a.K:
                with lap(f"cluster{k}"): L[k], g, r, n = bisect(lambda r: lp.partition(resolution=r, n_iterations=-1, seed=1234)[0].dense, k)
                N[k] = [int(g), float(r), n]
    elif m == "rasp":
        from rasp import RASP
        with lap("features"): lib(d); RASP.reduce(d, n_pcs=20, n_neighbors=P.get("knn", 6), beta=P.get("beta", 2), platform="visium" if a.platform == "visium" else "merfish"); F = d.obsm["X_pca_smoothed"]
        for k in a.K:
            with lap(f"cluster{k}"): RASP.clustering(d, n_clusters=k, method="gmm")
            L[k] = d.obs["RASP_gmm_clusters"].astype(int).to_numpy(); N[k] = [len(np.unique(L[k])), 0, 1]
    elif m == "jspca":
        from utils.adjacency_matrix_knn import estimate_optimal_k
        from utils.eigen_utils import compute_sorted_eigen
        from utils.projection_utils import project_components
        from utils.clustering_utils import perform_gmm_clustering
        from scipy.sparse.linalg import LinearOperator
        with lap("features"):
            sc.pp.filter_genes(d, min_cells=20); d.X = d.X.toarray().astype(np.float64); sc.experimental.pp.normalize_pearson_residuals(d); sc.pp.scale(d); A = sparse_mutual_knn(xy, P.get("knn") or estimate_optimal_k(xy)); W = sps.diags(1 / np.asarray(A.sum(1)).ravel()) @ A; S = 0.5 * (W + W.T); Y = d.X; f = lambda v: Y.T @ (S @ (Y @ v))
            V = compute_sorted_eigen(LinearOperator((Y.shape[1],) * 2, matvec=f, rmatvec=f), P.get("dims", 20))[1]; F = project_components(Y, np.real(V), V.shape[1]).to_numpy()
        for k in a.K:
            with lap(f"cluster{k}"): y = perform_gmm_clustering(F, k, random_state=42)
            with lap("refine"): L[k] = refine(y, xy)
            N[k] = [len(np.unique(L[k])), 0, 1]
    elif m == "spatialleiden":
        import spatialleiden as sl, squidpy as sq
        with lap("features"):
            lib(d); sc.pp.pca(d, random_state=42); sc.pp.neighbors(d, random_state=42); F = d.obsm["X_pca"][:, :20]
            if a.platform == "visium": sq.gr.spatial_neighbors(d, coord_type="grid", n_neighs=6)
            else: sq.gr.spatial_neighbors(d, coord_type="generic", n_neighs=P.get("knn", 10)); d.obsp["spatial_connectivities"] = sl.distance2connectivity(d.obsp["spatial_distances"])
        q = P.get("ratio", 1.8); D = (False, True)
        for k in a.K:
            with lap(f"cluster{k}"): sl.search_resolution(d, k, latent_kwargs={"random_state": 42, "n_iterations": P.get("iters", -1)}, spatial_kwargs={"layer_ratio": q, "random_state": 42, "directed": D, "n_iterations": P.get("iters", -1)})
            L[k] = d.obs["spatialleiden"].astype(int).to_numpy(); N[k] = [len(np.unique(L[k])), 0, 0]
    elif m == "ours":
        from core import graph, pyramid
        with lap("features"):
            n = np.asarray(X.sum(1)).ravel(); Y = np.log1p(sps.diags((np.median(n) / n).astype(np.float32)) @ X).toarray(); mu = Y.mean(0); sd = np.sqrt(np.maximum(Y.var(0), 1e-8)); Y = ((Y - mu) / sd).astype(np.float32); A = graph(xy, np.zeros(len(xy), int)); g = np.asarray(A.sum(1)).ravel(); w = g.sum(); q = Y.T @ g / w; C = (Y.T @ (A @ Y)).astype(np.float64) / w; C = (C + C.T) / 2 - np.outer(q, q)
            z = Y @ np.linalg.eigh(C)[1][:, ::-1][:, :P.get("dims", 20)].astype(np.float32); del Y; F = np.hstack(pyramid(z, A, tuple(P.get("steps", [2, 8, 32])))); r = P.get("out", 30)
            if F.shape[1] > r: F -= F.mean(0); F = (F @ np.linalg.eigh(F.T @ F)[1][:, ::-1][:, :r]).astype(np.float32)
        if a.K:
            sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent / "efficiency_route"))
            from sklearn.cluster import MiniBatchKMeans
            from prescreen_gmm_kscan import moments, squashed_em
            with lap("graph"): D = F.astype(np.float64); mo = moments(D, np.unique(MiniBatchKMeans(min(4000, len(F) // 20), n_init=1, max_iter=10, batch_size=8192, random_state=0).fit_predict(F), return_inverse=True)[1])
            for k in a.K:
                with lap(f"cluster{k}"): L[k] = max((squashed_em(*mo, k, s) for s in range(4)), key=lambda g: g.score(D[:: max(1, len(D) // 20000)])).predict(D)
                N[k] = [len(np.unique(L[k])), 0, 4]
    elif m == "lmsd":
        import lmsd
        with lap("features"): Fs = lmsd.features([(X, xy)], **{**lmsd.DEFAULT, **P}); F = np.hstack(Fs)
        if a.K:
            with lap("graph"): G = lmsd.Landmarks(Fs, **{**lmsd.DEFAULT, **P})
            for k in a.K:
                with lap(f"cluster{k}"): L[k] = G.fit(k)
                N[k] = [len(np.unique(L[k])), 0, 1]
    return F, L, N


def refine(y, xy):
    """SpaGCN refine(shape='hexagon') without the n x n distance matrix: 6 nearest others, majority vote."""
    from scipy.spatial import cKDTree
    j = cKDTree(xy).query(xy, 7)[1]; o = np.unique(y, return_inverse=True)[1]; B = np.stack([(o[j] == c).sum(1) for c in range(o.max() + 1)], 1); own = B[np.arange(len(o)), o]; new = B.argmax(1); return np.where((own < 3) & (B.max(1) > 3), new, o)


if a.selftest:
    from utils.adjacency_matrix_knn import compute_mutual_knn_matrices
    from utils.spca_utils import compute_spca
    g = np.random.default_rng(0); xy = g.normal(size=(600, 2)); d = ad.AnnData(g.normal(size=(600, 40)), obsm={"spatial": xy}); A = compute_mutual_knn_matrices(d, 9)[1]; B = sparse_mutual_knn(xy, 9); d.obsp["connectivities"] = A; O = compute_spca(d) @ np.eye(40); W = sps.diags(1 / np.asarray(B.sum(1)).ravel()) @ B; print("graph equal", abs(A - B).max() == 0, "operator max diff", np.abs(O - d.X.T @ (0.5 * (W + W.T) @ d.X)).max()); raise SystemExit
f = np.load(a.data); i = np.flatnonzero(f["section"] == a.section); X = sps.csr_matrix((f["data"], f["indices"], f["indptr"]), shape=f["shape"])[i].astype(np.float32); xy = f["xy"][i].astype(float); del f
base = proc.memory_info().rss; threading.Thread(target=watch, daemon=True).start(); F, L, N = run(X, xy, None); time.sleep(0.2)
r = dict(section=a.section, n=len(i), method=a.method, param=json.dumps(P), threads=a.threads, peak_gb=round(peak[0] / 1e9, 3), base_gb=round(base / 1e9, 3), **{f"s_{k}": round(v, 2) for k, v in T.items()}, **{f"k{k}": v for k, v in N.items()}); np.savez(a.out, F=np.asarray(F, np.float32), meta=json.dumps(r), **{f"L{k}": np.asarray(v, np.int32) for k, v in L.items()}); print(json.dumps(r))
