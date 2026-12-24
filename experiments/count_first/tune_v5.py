#!/usr/bin/env python3
"""Last development round. Animal 4 (cell resolution) and DLPFC (Visium, 12 sections; from here on DLPFC
is development data). Question: one smoothing scale, concatenated scales, or a multi-scale landmark graph
(landmarks fitted per scale, one graph over all of them, cells vote)?"""
from tune_v4 import *


def fit_landmarks(F, M): return MiniBatchKMeans(M, n_init=1, max_iter=10, batch_size=8192, random_state=0).fit(F).cluster_centers_


def multi(Fs, M, r=5):
    J = [cKDTree(fit_landmarks(F, M)).query(F, r, workers=8)[1] + q * M for q, F in enumerate(Fs)]; j = np.hstack(J); Z = sps.csr_matrix((np.full(j.size, 1 / r), j.ravel(), np.arange(0, j.size + 1, j.shape[1])), shape=(len(j), M * len(Fs))); W = (Z.T @ Z).tocoo(); k = W.row < W.col; g = ig.Graph(n=M * len(Fs), edges=np.c_[W.row[k], W.col[k]], edge_attrs={"weight": W.data[k]})

    def lab(K): y = leiden_k(g, K); return np.asarray((Z @ sps.csr_matrix((np.ones(len(y)), (np.arange(len(y)), y)))).argmax(1)).ravel()
    return lab


def single(F, M, r=5):
    F = pca(F, 30) if F.shape[1] > 30 else F; g, l = landmark(F, fit_landmarks(F, M), r); return lambda K: leiden_k(g, K)[l]


def variants(z, A, n):
    S = (2, 4, 8, 16, 32, 64); P = dict(zip(S, pyramid(z, A, S))); M = min(4000, max(500, n // 20)) if n > 10000 else max(300, n // 8)
    for t in S: yield f"single {t}", single(P[t], M)
    for t in ((2, 8, 32), (4, 16, 64), (8, 32)): yield f"concat {t}", single(np.hstack([P[q] for q in t]), M); yield f"multi {t}", multi([P[q] for q in t], M)
    yield "single 32 r3", single(P[32], M, 3); yield "single 32 r10", single(P[32], M, 10); yield "single 32 M/2", single(P[32], M // 2)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--section", default=""); ap.add_argument("--dlpfc", default=""); ap.add_argument("--out"); a = ap.parse_args(); R = []
    if a.dlpfc:
        import h5py, anndata as ad, scanpy as sc
        L = pd.read_csv(f"{a.dlpfc}/layers.tsv", sep="\t", header=None, names=["bc", "s", "layer"], dtype=str)
        for s in a.section.split(","):
            with h5py.File(f"{a.dlpfc}/{s}.h5") as f: m = f[next(iter(f.keys()))]; X = sps.csc_matrix((m["data"][:], m["indices"][:], m["indptr"][:]), shape=m["shape"][:]).T.tocsr().astype(np.float32); bc = m["barcodes"].asstr()[:]
            xy = pd.read_csv(f"{a.dlpfc}/{s}.txt", header=None, index_col=0).loc[bc][[5, 4]].to_numpy(float); y = L[L.s == s].set_index("bc").layer.reindex(bc).fillna("unassigned").to_numpy(str); d = ad.AnnData(X.copy()); sc.pp.normalize_total(d); sc.pp.log1p(d); sc.pp.highly_variable_genes(d, n_top_genes=3000); X = X[:, d.var.highly_variable.to_numpy()]; ok = y != "unassigned"; K = len(np.unique(y[ok])); A = graph(xy, np.zeros(len(xy), int))
            for k, h in variants(spatial_axes(X, A, 20), A, len(xy)): c = h(K); R.append(dict(section=s, variant=k, K=K, got=len(np.unique(c)), ari_div=ari(y[ok], c[ok]), nmi_div=nmi(y[ok], c[ok])))
            pd.DataFrame(R).to_csv(a.out, sep="\t", index=False)
    else:
        f = np.load(a.data); i = np.flatnonzero(np.char.endswith(f["section"], a.section)); X = sps.csr_matrix((f["data"], f["indices"], f["indptr"]), shape=f["shape"])[i].astype(np.float32); xy, d, s = f["xy"][i], f["division"][i], f["substructure"][i]; ok = (np.char.find(d, "unassigned") < 0) & (d != "nan"); oks = (np.char.find(s, "unassigned") < 0) & (s != "nan"); K = int((np.unique(d[ok], return_counts=True)[1] >= 0.005 * ok.sum()).sum()); A = graph(xy, np.zeros(len(xy), int))
        for k, h in variants(spatial_axes(X, A, 20), A, len(xy)): c, v = h(K), h(25); R.append(dict(section=a.section, variant=k, K=K, got=len(np.unique(c)), ari_div=ari(d[ok], c[ok]), nmi_div=nmi(d[ok], c[ok]), nmi_sub=nmi(s[oks], v[oks]))); pd.DataFrame(R).to_csv(a.out, sep="\t", index=False)
