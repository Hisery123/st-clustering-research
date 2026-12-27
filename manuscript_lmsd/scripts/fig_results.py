"""Scale, ablation and depth figures; every number is read from experiments/count_first/results."""
import numpy as np, pandas as pd
from style import *
rd = lambda n: pd.read_csv(RES / n, sep="\t")
def scale():
    t = rd("timing_formal.tsv"); t = t[[SEL[m] == p for m, p in zip(t.method, t.param)]]; size = t.dropna(subset=["n"]).groupby("section").n.first(); t["n"] = t.section.map(size); f, ax = plt.subplots(1, 2, figsize=(7.2, 3.3), layout="constrained")
    for x, (k, lab) in zip(ax, (("total_s", "总时间（秒）"), ("peak_gb", "进程峰值内存（GB）"))):
        for i, m in enumerate(["jspca", "spatialleiden", "rasp", "banksy", "lmsd"]):
            g = t[t.method == m]; v = g[g.status == "ok"].groupby("n")[k].median(); x.plot(v.index, v, color=C[m], lw=2, marker="o", ms=4.5, label=NAME[m], zorder=3); b = g[g.status.str.startswith("stopped")]
            if len(b): x.plot([b.n.min()], [1.02 + .035 * i], marker="x", ms=6, mew=2, color=C[m], transform=x.get_xaxis_transform(), clip_on=False, ls="")
        x.set_xscale("log"); x.set_yscale("log"); x.set_xticks([1e4, 1e5, 1e6], ["1 万", "10 万", "100 万"]); x.set_xlabel("细胞数"); x.set_title(lab, pad=22); x.grid(**GRID); x.set_axisbelow(True); x.minorticks_off()
    ax[0].set_yticks([1, 10, 60, 600], ["1", "10", "60", "600"]); ax[1].set_yticks([.5, 1, 2, 5, 8], ["0.5", "1", "2", "5", "8"]); h, l = ax[0].get_legend_handles_labels(); h, l = h[::-1], l[::-1]; h.append(plt.Line2D([], [], marker="x", ls="", mew=2, color="#666666")); l.append("在该规模中止"); f.legend(h, l, loc="outside lower center", ncol=6); save(f, "fig_scale")
def ablation():
    a = rd("lmsd_ablation_mice23.tsv"); b = a[a.param == "{}"].set_index("section"); V = [('{"steps": [], "self_block": true}', "去掉多尺度平滑"), ('{"axes": "pca"}', "PCA 代替空间协方差"), ('{"self_block": true}', "加回未平滑特征"), ('{"scale": false}', "不做基因标准化"), ('{"steps": [16]}', "只用 16 步"), ('{"steps": [64]}', "只用 64 步"), ('{"head": "concat"}', "拼接代替跨尺度图")]; h = rd("head_ablation_mice23.tsv"); hb = h[h["head"] == "landmark"].set_index("section"); f, ax = plt.subplots(1, 2, figsize=(7.2, 3.7), sharey=True, layout="constrained")
    for x, k, hk, lab in ((ax[0], "native_nmi_sub", "nmi_sub", "细分区 NMI 差（完整版 − 变体）"), (ax[1], "native_ari_div", "ari_div", "大区 ARI 差（完整版 − 变体）")):
        x.axvline(0, color="#8a8a8a", lw=1); x.grid(axis="x", **GRID); x.set_axisbelow(True); D = [b[k] - a[a.param == p].set_index("section")[k] for p, _ in V] + [hb[hk] - h[h["head"] == q].set_index("section")[hk] for q in ("cell_knn", "gmm", "kmeans")]
        for i, d in enumerate(D): x.scatter(d, [i] * len(d), s=13, color=C["lmsd"] if i < 7 else "#6a4ce2", alpha=.45, lw=0); x.plot([d.median()] * 2, [i - .3, i + .3], color="#191919", lw=2)
        x.set_xlabel(lab); x.set_xlim(-.36, .56)
    ax[0].set_yticks(range(10), [n for _, n in V] + ["划分：全细胞近邻图", "划分：高斯混合", "划分：k 均值"]); ax[0].tick_params(axis="y", length=0); ax[0].set_ylim(9.5, -.5); save(f, "fig_ablation")
def depth():
    t = rd("low_depth_mice23.tsv"); f, ax = plt.subplots(1, 2, figsize=(7.2, 2.9), layout="constrained")
    for x, k, lab in ((ax[0], "native_nmi_sub", "细分区 NMI"), (ax[1], "native_ari_div", "大区 ARI")):
        for m in ("jspca", "spatialleiden", "rasp", "banksy", "lmsd"): g = t[t.method == m].groupby("depth")[k].median(); x.plot(g.index, g, color=C[m], lw=2, marker="o", ms=4.5, label=NAME[m])
        x.set_xscale("log"); x.set_xticks([.1, .25, .5, 1], ["10%", "25%", "50%", "100%"]); x.minorticks_off(); x.set_xlabel("保留的转录本比例"); x.set_title(lab); x.grid(**GRID); x.set_ylim(0, None)
    h, l = ax[0].get_legend_handles_labels(); f.legend(h[::-1], l[::-1], loc="outside upper center", ncol=5); save(f, "fig_depth")
scale(); ablation(); depth()
