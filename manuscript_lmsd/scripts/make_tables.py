"""LaTeX table bodies from the result TSVs; nothing is typed by hand."""
import json, sys
import numpy as np, pandas as pd
from style import SEL, NAME, RES, FIG
T = FIG.parent / "tables"; rd = lambda n: pd.read_csv(RES / n, sep="\t"); W = lambda n, L: (T / f"{n}.tex").write_text("\n".join(L) + "\n", encoding="utf-8")
a = rd("official_test_mice23.tsv"); a["g"] = "A"; b = rd("final_mouse1_allen.tsv"); b["g"] = ["B" if s.startswith("Zhuang") else "C" for s in b.section]; t = pd.concat([a, b]); A, N = "native_ari_div", "native_nmi_sub"; pm = lambda x: f"${x:+.3f}$"
O = [(m, p, n) for m in ("banksy", "rasp", "spatialleiden", "jspca") for p, n in ((SEL[m], "调参"), ("{}", "默认"))]; L = []; get = lambda g, m, p: t[t.g.isin(list(g)) & (t.method == m) & (t.param == p)].set_index("section")
def row(m, p, n):
    c = []
    for g in ("A", "B", "C"): x = get(g, m, p); c += [f"{x[N].median():.3f}", f"{x[A].median():.3f}"] if len(x) else ["--", "--"]
    return f"{NAME[m]}{'（' + n + '）' if n else ''} & " + " & ".join(c) + r" \\"
W("accuracy", [row("lmsd", "{}", "")] + [row(*o) for o in O]); L = []
for m, p, n in O:
    c = []
    for g in ("A", "BC"):
        x, y = get(list(g), "lmsd", "{}"), get(list(g), m, p); i = x.index.intersection(y.index)
        for k in (N, A):
            if len(i): d = x.loc[i, k] - y.loc[i, k]; c.append(f"{pm(d.median())} ({(d > 0).sum()}/{len(i)})")
            else: c.append("--")
    L.append(f"{NAME[m]}（{n}） & " + " & ".join(c) + r" \\")
W("paired", L)
s = rd("timing_formal.tsv"); size = s.dropna(subset=["n"]).groupby("section").n.first(); s["n"] = s.section.map(size); L = []
for n, g in s.groupby("n"):
    c = []
    for m in ("lmsd", "banksy", "rasp", "spatialleiden", "jspca"):
        x = g[(g.method == m) & (g.param == SEL[m])]; st = x.status.iloc[0]; c.append(f"{x.total_s.median():.1f} / {x.peak_gb.max():.1f}" if st == "ok" else "内存中止" if "memory" in st else "超时" if "time" in st else "未运行")
    L.append(f"{n / 1e4:.1f} & {'联合' if g.section.iloc[0].startswith('joint') else '单切片'} & " + " & ".join(c) + r" \\")
W("timing", L)
h = rd("head_ablation_mice23.tsv"); q = h[h["head"] == "landmark"].set_index("section"); L = []
for k, n in (("landmark", "跨尺度地标图（LMSD）"), ("cell_knn", "全细胞近邻图"), ("gmm", "高斯混合模型"), ("kmeans", "$k$ 均值")):
    x = h[h["head"] == k].set_index("section"); L.append(f"{n} & {x.nmi_sub.median():.3f} & {x.ari_div.median():.3f} & {x.total25_s.median():.1f} & {x.total25_s.max():.1f}" + (" & -- & --" if k == "landmark" else f" & {pm((q.nmi_sub - x.nmi_sub).median())} ({(q.nmi_sub > x.nmi_sub).sum()}/18) & {pm((q.ari_div - x.ari_div).median())} ({(q.ari_div > x.ari_div).sum()}/18)") + r" \\")
W("head", L)
e = rd("lmsd_ablation_mice23.tsv"); f = e[e.param == "{}"].set_index("section"); L = []
for p, z, n in (("{}", "✓✓✓", "完整版"), ('{"axes": "pca"}', "×✓✓", "PCA 代替空间协方差"), ('{"self_block": true}', "✓✓×", "加回未平滑特征"), ('{"axes": "pca", "self_block": true}', "×✓×", "只加平滑"), ('{"steps": [], "self_block": true}', "✓×–", "只加空间协方差"), ('{"axes": "pca", "self_block": true, "steps": []}', "××–", "基础版")):
    x = e[e.param == p].set_index("section"); y = [r"\checkmark" if c == "✓" else "--" for c in z]; L.append(f"{n} & {' & '.join(y)} & {x[N].median():.3f} & {x[A].median():.3f} & " + ("-- & --" if p == "{}" else f"{pm((f[N] - x[N]).median())} ({(f[N] > x[N]).sum()}/18) & {pm((f[A] - x[A]).median())} ({(f[A] > x[A]).sum()}/18)") + r" \\")
W("chain", L)
v = pd.concat([rd("lmsd_sensitivity_mouse4.tsv"), (lambda d: d[(d.method == "lmsd") & (d.param == "{}")])(rd("official_dev_mouse4.tsv"))]); print(v[v.param == "{}"][["section", A, N]]); L = []
for lab, P in ((r"默认", ["{}"]), ("地标数 $M$", ['{"M": 1000}', '{"M": 2000}', '{"M": 8000}']), ("近邻数 $r$", ['{"r": 3}', '{"r": 10}']), ("维数 $d$", ['{"d": 10}', '{"d": 40}']), (r"平滑步数 $\mathcal T$", ['{"steps": [2, 8, 32]}', '{"steps": [8, 32, 128]}'])):
    for i, p in enumerate(P):
        x = v[v.param == p]; val = "--" if p == "{}" else ",".join(map(str, y)) if isinstance(y := list(json.loads(p).values())[0], list) else str(y); L.append(f"{lab if i == 0 else ''} & {val} & {x[N].median():.3f} & {x[A].median():.3f}" + r" \\")
W("sensitivity", L)
u = rd("extended_metrics_34sections.tsv"); W("extended", [f"{NAME[m]} & " + " & ".join(f"{u[u.method == m][c].median():.3f}" for c in ("nmi_div", "hom_div", "com_div", "ari_sub", "ami_sub", "pas_div", "pas_sub")) + r" \\" for m in ("lmsd", "banksy", "rasp", "spatialleiden", "jspca")])
try:
    g = rd("head_scale_mouse3.tsv"); L = []
    for (st), x in g.groupby("order"):
        for _, r in x.iterrows(): L.append(f"{r.cells / 1e4:.1f} & {'地标图' if r['head'] == 'landmark' else '全细胞图'} & " + (f"{r.nodes / 1e4:.1f} & {r.edges / 1e4:.0f} & {r.graph_s:.1f} & {r.K25_s:.1f} & {r.one_leiden_s:.1f} & {r.peak_gb:.1f} & {r.nmi_sub:.3f} & {r.ari_div:.3f}" if r.status == "ok" else r"\multicolumn{8}{c}{" + ("内存中止" if "memory" in r.status else "超过 30 分钟" if "time" in r.status else "未运行（较小规模已中止）") + "}") + r" \\")
    W("headscale", L)
except FileNotFoundError: print("head_scale pending")
