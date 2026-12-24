#!/usr/bin/env python3
"""Transfer check on a different technology: 12 Visium DLPFC sections, 3 donors, expert layers.

Written before running. The frozen method is applied unchanged except that whole-transcriptome
data needs gene selection: 3,000 HVGs (seurat_v3 on pooled counts), the same genes for all
methods. scVI is trained jointly with section as batch, library defaults. K = number of layers.
No tuning on this data; descriptive, summarised per donor (n=3)."""
import argparse, time
import h5py, scanpy as sc
from screen3 import *
ap = argparse.ArgumentParser(); ap.add_argument("--dir"); ap.add_argument("--out"); a = ap.parse_args()
S = ["151507", "151508", "151509", "151510", "151669", "151670", "151671", "151672", "151673", "151674", "151675", "151676"]
lay = pd.read_csv(f"{a.dir}/layers.tsv", sep="\t", header=None, names=["bc", "s", "layer"], dtype=str); XS, xy, sec, y = [], [], [], []
for s in S:
    with h5py.File(f"{a.dir}/{s}.h5") as f:
        m = f[next(iter(f.keys()))]; X = sps.csc_matrix((m["data"][:], m["indices"][:], m["indptr"][:]), shape=m["shape"][:]).T.tocsr().astype(np.float32); bc = m["barcodes"].asstr()[:]
    p = pd.read_csv(f"{a.dir}/{s}.txt", header=None, index_col=0).loc[bc]; XS.append(X); xy.append(p[[5, 4]].to_numpy(float)); sec += [s] * len(bc); y.append(lay[lay.s == s].set_index("bc").layer.reindex(bc).fillna("unassigned").to_numpy(str))
X = sps.vstack(XS).tocsr(); xy = np.vstack(xy); sec = np.array(sec); y = np.concatenate(y); d = ad.AnnData(X.copy()); sc.pp.highly_variable_genes(d, flavor="seurat_v3", n_top_genes=3000); X = X[:, d.var.highly_variable.to_numpy()]
import scvi
scvi.settings.seed = 0; d = ad.AnnData(X.copy(), obs=pd.DataFrame({"b": sec}, index=np.arange(len(sec)).astype(str))); scvi.model.SCVI.setup_anndata(d, batch_key="b"); m = scvi.model.SCVI(d); t = time.time(); m.train(enable_progress_bar=False, early_stopping=False); Zs = m.get_latent_representation().astype(np.float32); print("train_s", round(time.time() - t), X.shape, flush=True); R = []
for s in S:
    i = sec == s; x = X[i]; A = graph(xy[i], sec[i]); W = rings(A, 3); q = Zs[i]; p = log_pca(x, 10); ok = y[i] != "unassigned"; K = len(np.unique(y[i][ok]))
    V = {"v2 spatial20|16": pyramid(embed(x, A, "logz", 20), A, (16,)), "v1 spatial20|2,8,32": pyramid(embed(x, A, "logz", 20), A, (2, 8, 32)), "scVI10|ring3+self": [q] + pool(q, W), "scVI10|2,8,32": pyramid(q, A, (2, 8, 32)), "PCA10|ring3+self": [p] + pool(p, W), "zPCA20|2,8,32": pyramid(zpca(x, 20), A, (2, 8, 32))}
    for k, F in V.items():
        for g in range(5):
            c = cluster(np.hstack(F), K, g); R.append(dict(section=s, donor=S.index(s) // 4 + 1, variant=k, seed=g, K=K, ari=ari(y[i][ok], c[ok]), nmi=nmi(y[i][ok], c[ok])))
r = pd.DataFrame(R); r.to_csv(a.out, sep="\t", index=False); g = r.groupby(["variant", "donor", "section"])[["ari", "nmi"]].median(); print(g.groupby("variant").median().round(3)); print(g.ari.groupby(["variant", "donor"]).mean().unstack().round(3)); print(g.ari.unstack([1, 2]).round(2).to_string())
