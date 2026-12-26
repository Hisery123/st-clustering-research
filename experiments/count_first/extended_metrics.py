#!/usr/bin/env python3
"""Extra read-outs from the labels already saved (no reruns). Exploratory: chosen after the ARI/NMI gates.
hom/com  homogeneity and completeness at the division K; low completeness = divisions cut into pieces
nmi_div, ari_sub, ami_sub; pas  share of cells whose label differs from >=6 of their 10 nearest cells
best_iou_<division>  best overlap (Jaccard) of each division with any single cluster"""
import argparse, glob, json
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from sklearn.metrics import adjusted_mutual_info_score as ami, adjusted_rand_score as ari, completeness_score as com, homogeneity_score as hom, normalized_mutual_info_score as nmi
ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--glob"); ap.add_argument("--out"); a = ap.parse_args(); f = np.load(a.data); sec, dv, sb, xy = f["section"], f["division"], f["substructure"], f["xy"]; R, U, nb = [], [], {}
for p in sorted(glob.glob(a.glob)):
    q = np.load(p); m = json.loads(str(q["meta"])); s = m["section"]; i = np.flatnonzero(sec == s); d, u = dv[i], sb[i]; ok = (np.char.find(d, "unassigned") < 0) & (d != "nan"); oks = (np.char.find(u, "unassigned") < 0) & (u != "nan"); v, n = np.unique(d[ok], return_counts=True); K = int((n >= 0.005 * ok.sum()).sum()); y, z = q[f"L{K}"], q["L25"]
    if s not in nb: nb[s] = cKDTree(xy[i]).query(xy[i], 11, workers=4)[1][:, 1:]
    pas = lambda l: float(((l[nb[s]] != l[:, None]).sum(1) >= 6).mean())
    R.append(dict(section=s, n=len(i), method=m["method"], param=m["param"], K=K, ari_div=ari(d[ok], y[ok]), nmi_div=nmi(d[ok], y[ok]), hom_div=hom(d[ok], y[ok]), com_div=com(d[ok], y[ok]), ari_sub=ari(u[oks], z[oks]), nmi_sub=nmi(u[oks], z[oks]), ami_sub=ami(u[oks], z[oks]), pas_div=pas(y), pas_sub=pas(z)))
    for w, c in zip(v, n):
        if c >= 0.005 * ok.sum(): t = d == w; k = np.bincount(y[t], minlength=y.max() + 1); U.append(dict(section=s, method=m["method"], param=m["param"], division=w, n=int(c), iou=float((k / (np.bincount(y[ok], minlength=len(k)) + c - k)).max())))
pd.DataFrame(R).to_csv(a.out + ".tsv", sep="\t", index=False); pd.DataFrame(U).to_csv(a.out + "_division.tsv", sep="\t", index=False)
