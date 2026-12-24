#!/usr/bin/env python3
"""Final confirmation data -> npz. Run only after the method and gates are committed.

--which zhuang1 : Zhuang-ABCA-1 (same laboratory and panel as development), 8 sections
--which allen   : Allen Institute MERFISH-C57BL6J-638850 (other laboratory, animal, 500-gene panel), 8 sections
Section rule (label counts only): >=8,000 cells inside named CCF divisions and >=5 divisions of
>=0.5%, then 8 evenly spaced over the sorted labels. Same cell filter as before (>=10 counts)."""
import argparse, glob
import h5py, numpy as np, pandas as pd, scipy.sparse as sps
ap = argparse.ArgumentParser(); ap.add_argument("--dir", default="D:/dl_eff/abca"); ap.add_argument("--which"); ap.add_argument("--out"); a = ap.parse_args(); D = a.dir
N, V, C = ("Zhuang-ABCA-1", "Zhuang-ABCA-1_20241115", "Zhuang-ABCA-1-CCF_20230830") if a.which == "zhuang1" else ("C57BL6J-638850", "MERFISH-C57BL6J-638850_20241115", "MERFISH-C57BL6J-638850-CCF_20231215")
m = pd.read_csv(f"{D}/metadata_{V}_cell_metadata.csv", dtype={"cell_label": str}, usecols=["cell_label", "brain_section_label", "x", "y"]); c = pd.read_csv(f"{D}/metadata_{C}_ccf_coordinates.csv", dtype={"cell_label": str}, usecols=["cell_label", "parcellation_index"]); p = pd.read_csv(f"{D}/metadata_Allen-CCF-2020_20230630_views_parcellation_to_parcellation_term_membership_acronym.csv")
o = m.merge(c, on="cell_label").merge(p, on="parcellation_index", how="left"); S = []
for s, g in o.groupby("brain_section_label"):
    e = g.division.dropna(); e = e[~e.str.contains("unassigned")]
    if len(e) >= 8000 and (e.value_counts() >= 0.005 * len(e)).sum() >= 5: S.append(s)
S = [S[i] for i in np.linspace(0, len(S) - 1, 8).round().astype(int)]; o = o[o.brain_section_label.isin(S)].set_index("cell_label"); XS, OS = [], []
for q in ([f"{D}/expression_matrices_Zhuang-ABCA-1_20230830_Zhuang-ABCA-1-raw.h5ad"] if a.which == "zhuang1" else [f"{D}/expression_matrices_MERFISH-C57BL6J-638850-sections_20240330_{s}-raw.h5ad" for s in S]):
    with h5py.File(q) as f:
        lab = f["obs"][f["obs"].attrs.get("_index", "cell_label")].asstr()[:]; sym = f["var"]["gene_symbol"].asstr()[:]; i = np.flatnonzero(pd.Index(lab).isin(o.index)); X = f["X"]
        if isinstance(X, h5py.Dataset): Y = sps.csr_matrix(X[:])[i]
        else:
            P = X["indptr"][:]; keep = np.zeros(len(lab), bool); keep[i] = True; Y = []
            for b in range(0, len(lab), 100000):
                e = min(b + 100000, len(lab))
                if keep[b:e].any(): u, v = P[b], P[e]; Y.append(sps.csr_matrix((X["data"][u:v].astype(np.float32), X["indices"][u:v].astype(np.int32), P[b:e + 1] - u), shape=(e - b, len(sym)))[keep[b:e]])
            Y = sps.vstack(Y).tocsr()
    assert np.allclose(Y.data[:100000], np.rint(Y.data[:100000])); Y = Y[:, ~pd.Series(sym).str.lower().str.contains("blank").to_numpy()].astype(np.float32).tocsr(); XS.append(Y); OS.append(o.loc[lab[i]])
X = sps.vstack(XS).tocsr(); o = pd.concat(OS); k = np.asarray(X.sum(1)).ravel() >= 10; X, o = X[k], o[k]
np.savez(a.out, data=X.data, indices=X.indices, indptr=X.indptr, shape=X.shape, xy=o[["x", "y"]].to_numpy(), section=o.brain_section_label.to_numpy(str), division=o.division.astype(str).to_numpy(str), structure=o.structure.astype(str).to_numpy(str), substructure=o.substructure.astype(str).to_numpy(str)); print(X.shape, S)
