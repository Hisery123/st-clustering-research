"""Paired per-section differences LMSD - selected rival; one row per rival, one marker shape per data set."""
import pandas as pd
from style import *
R = ["banksy", "rasp", "spatialleiden", "jspca"]
a = pd.read_csv(RES / "official_test_mice23.tsv", sep="\t"); a["d"] = "2、3 号鼠"; b = pd.read_csv(RES / "final_mouse1_allen.tsv", sep="\t"); b["d"] = ["1 号鼠" if s.startswith("Zhuang") else "艾伦小鼠" for s in b.section]
t = pd.concat([a, b]); D = {"2、3 号鼠": "o", "1 号鼠": "s", "艾伦小鼠": "^"}; f, ax = plt.subplots(1, 2, figsize=(7.2, 3.3), sharey=True, layout="constrained")
for x, (k, n) in zip(ax, (("native_nmi_sub", "细分区 NMI 差（LMSD − 对手）"), ("native_ari_div", "大区 ARI 差（LMSD − 对手）"))):
    w = {m: t[(t.method == m) & (t.param == SEL[m])].set_index("section") for m in SEL}; x.axvline(0, color="#8a8a8a", lw=1); x.grid(axis="x", **GRID); x.set_axisbelow(True)
    for i, m in enumerate(R):
        for j, (d, mk) in enumerate(D.items()):
            v = w["lmsd"][k] - w[m][k]; v = v[w[m].d == d].dropna(); y = i + (j - 1) * .26; x.scatter(v, [y] * len(v), s=15, marker=mk, color=C[m], alpha=.55, lw=0); x.plot([v.median()] * 2, [y - .11, y + .11], color="#191919", lw=2)
    x.set_xlabel(n); x.set_yticks(range(4), [NAME[m] for m in R]); x.tick_params(axis="y", length=0); x.set_ylim(3.5, -.5)
f.legend(handles=[plt.Line2D([], [], marker=mk, ls="", color="#666666", ms=5, label=d) for d, mk in D.items()] + [plt.Line2D([], [], color="#191919", lw=2, label="中位数")], loc="outside upper center", ncol=4); save(f, "fig_accuracy")
