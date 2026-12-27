"""Spatial maps. Section rule, independent of results: for each confirmation animal the section with the
most CCF divisions of >=0.5% (ties: smallest label). Cluster colours: Hungarian matching to CCF divisions
by cell overlap, for reading only; clusters left over are grey."""
import json, sys
import numpy as np
from scipy.optimize import linear_sum_assignment
from sklearn.metrics import adjusted_rand_score as ari
from style import *
O = "D:/dl_eff/off/"; TAG = {"lmsd": "def", "banksy": "lam0.95_k_geom50", "rasp": "knn400_beta0", "spatialleiden": "ratio4_knn30", "jspca": "dims30"}
PAL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647", "#6b4b2a", "#8fd0ff", "#b5d334", "#111111", "#c9a2ff", "#ffc9a3", "#00707a"]
rows = [("m1", "fin_m1", "1 号鼠"), ("al", "fin_al", "艾伦小鼠")]; f, ax = plt.subplots(2, 6, figsize=(9.2, 3.5), layout="constrained")
for r, (q, d, nm) in enumerate(rows):
    z = np.load(f"D:/dl_eff/abca/{q}.npz"); sec, dv = z["section"], z["division"]; best = None
    for s in np.unique(sec):
        e = dv[sec == s]; e = e[(np.char.find(e, "unassigned") < 0) & (e != "nan")]; v, n = np.unique(e, return_counts=True); k = (n >= .005 * len(e)).sum()
        if best is None or k > best[1]: best = (s, k)
    s, K = best; i = sec == s; e, xy = dv[i], z["xy"][i]; ok = (np.char.find(e, "unassigned") < 0) & (e != "nan"); v, n = np.unique(e[ok], return_counts=True); v = v[np.argsort(-n)]; code = np.full(len(e), -1)
    for j, w in enumerate(v): code[e == w] = j
    ms = .8 if i.sum() < 40000 else .25
    def draw(a, c, t): a.scatter(xy[:, 0], -xy[:, 1], s=ms, c=[PAL[j] if 0 <= j < len(PAL) else "#d0d0d0" for j in c], lw=0, rasterized=True); a.set_aspect("equal"); a.axis("off"); a.set_title(t, fontsize=7.2)
    draw(ax[r, 0], code, f"{nm}：解剖参考"); H = [plt.Line2D([], [], marker="o", ls="", ms=4, mfc=PAL[j] if j < len(PAL) else "#d0d0d0", mec="none", label=w) for j, w in enumerate(v[:min(len(v), len(PAL))])]
    ax[r, 5].legend(handles=H, loc="center left", bbox_to_anchor=(1.02, .5), fontsize=5.6, labelspacing=.25, handletextpad=.2, title=s, title_fontsize=6)
    for a, m in zip(ax[r, 1:], TAG):
        try: y = np.load(f"{O}{d}/{s}_{m}_{TAG[m]}.npz")[f"L{K}"]
        except FileNotFoundError: a.axis("off"); print("missing", s, m); continue
        M = np.zeros((y.max() + 1, len(v))); np.add.at(M, (y[ok], code[ok]), 1); p, c = linear_sum_assignment(-M); mp = np.full(y.max() + 1, -1); mp[p] = c; draw(a, mp[y], f"{NAME[m]}（ARI {ari(e[ok], y[ok]):.2f}）")
save(f, "fig_maps")
