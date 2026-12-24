#!/usr/bin/env python3
"""Zhuang MERFISH atlas (Allen ABC Atlas, public) -> compact per-animal npz with CCF labels.

Labels come from registration to the Allen CCF, not from clustering these features. They are
approximate at borders and the registration itself used cell-type landmarks."""
import argparse
import h5py, numpy as np, pandas as pd, scipy.sparse as sps
ap = argparse.ArgumentParser(); ap.add_argument("--dir", required=True); ap.add_argument("--animal", type=int, required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
D, A = a.dir, f"Zhuang-ABCA-{a.animal}"
with h5py.File(f"{D}/expression_matrices_{A}_20230830_{A}-raw.h5ad") as f:
    X = f["X"]
    X = sps.csr_matrix(X[:]) if isinstance(X, h5py.Dataset) else sps.csr_matrix((X["data"][:], X["indices"][:], X["indptr"][:]), shape=tuple(X.attrs["shape"]))
    lab = f["obs"][f["obs"].attrs.get("_index", "cell_label")].asstr()[:]; sym = f["var"]["gene_symbol"].asstr()[:]
assert np.allclose(X.data[:100000], np.rint(X.data[:100000]))
m = pd.read_csv(f"{D}/metadata_{A}_20241115_cell_metadata.csv", dtype={"cell_label": str}, usecols=["cell_label", "brain_section_label", "x", "y", "cluster_alias"])
c = pd.read_csv(f"{D}/metadata_{A}-CCF_20230830_ccf_coordinates.csv", dtype={"cell_label": str}, usecols=["cell_label", "parcellation_index"])
p = pd.read_csv(f"{D}/metadata_Allen-CCF-2020_20230630_views_parcellation_to_parcellation_term_membership_acronym.csv")
o = m.merge(c, on="cell_label").merge(p, on="parcellation_index", how="left").set_index("cell_label"); i = pd.Index(lab).get_indexer(o.index); o = o[i >= 0]; i = i[i >= 0]
X = X[i][:, ~pd.Series(sym).str.lower().str.contains("blank").to_numpy()].astype(np.float32).tocsr(); k = np.asarray(X.sum(1)).ravel() >= 10; X, o = X[k], o[k]
np.savez(a.out, data=X.data, indices=X.indices, indptr=X.indptr, shape=X.shape, xy=o[["x", "y"]].to_numpy(), section=o.brain_section_label.to_numpy(str), division=o.division.astype(str).to_numpy(str), structure=o.structure.astype(str).to_numpy(str), substructure=o.substructure.astype(str).to_numpy(str))
n = np.asarray(X.sum(1)).ravel(); print(X.shape, "depth quantiles", np.percentile(n, [5, 25, 50, 75, 95])); print(pd.crosstab(o.division, o.brain_section_label).iloc[:, :6]); print("structures", o.structure.nunique())
