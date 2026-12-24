#!/usr/bin/env python3
"""Seed variability on animal 4: outer seed = landmark fit; inner = Leiden start. Does keeping the start
with the highest partition quality (label-free) reduce the spread?"""
import sys
from tune_v4 import *
import lmsd
sec, out = sys.argv[1:3]; f = np.load("D:/dl_eff/abca/m4.npz"); i = np.flatnonzero(np.char.endswith(f["section"], sec)); X = sps.csr_matrix((f["data"], f["indices"], f["indptr"]), shape=f["shape"])[i].astype(np.float32); xy, d, s = f["xy"][i], f["division"][i], f["substructure"][i]; ok = (np.char.find(d, "unassigned") < 0) & (d != "nan"); oks = (np.char.find(s, "unassigned") < 0) & (s != "nan"); K = int((np.unique(d[ok], return_counts=True)[1] >= 0.005 * ok.sum()).sum()); Fs = lmsd.features([(X, xy)], **lmsd.DEFAULT); R = []
for o in range(4):
    G = lmsd.Landmarks(Fs, seed=o)
    for k in (K, 25):
        for q in range(4):
            y = G.landmark_labels(k, q); c = G.cells(y); Q = G.g.modularity(y.tolist(), weights="weight"); R.append(dict(section=sec, k="div" if k == K else "sub", outer=o, inner=q, got=y.max() + 1, quality=Q, score=ari(d[ok], c[ok]) if k == K else nmi(s[oks], c[oks])))
pd.DataFrame(R).to_csv(out, sep="\t", index=False)
