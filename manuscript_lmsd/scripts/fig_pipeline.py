from style import *
from matplotlib.patches import FancyBboxPatch
f, a = plt.subplots(figsize=(7.4, 2.75)); a.set_xlim(0, 100); a.set_ylim(0, 37); a.axis("off")
B = [("1 归一化与邻接图", "计数、坐标\n每细胞定标、对数、\n逐基因标准化\nDelaunay 图", "$n \\times G$", 0), ("2 空间协方差投影", "相邻细胞的\n基因协方差\n取前 $d$=20 个\n特征向量", "$n \\times d$", 0), ("3 多尺度平滑", "随机游走\n4、16、64 步\n三份特征\n分别保存", "$S$ 份 $n \\times d$", 0), ("4 跨尺度地标图", "每尺度 $M$ 个地标\n细胞连最近 5 个\n边权 = 共享细胞数\n所有尺度一张图", "$MS$ 个节点", 1), ("5 划分与投票", "Leiden 搜索分辨率\n重复划分选区域数\n细胞按所连地标\n投票得标签", "$MS$ 个节点", 1)]
for i, (t, b, s, k) in enumerate(B):
    x = 1 + i * 20; c, bg = (("#257de0", "#eaf2fd"), ("#f47230", "#fef0e8"))[k]; a.add_patch(FancyBboxPatch((x, 5), 16.4, 27, boxstyle="round,pad=0,rounding_size=1.2", fc=bg, ec=c, lw=1)); a.text(x + 8.2, 28.6, t, ha="center", va="center", fontsize=8, fontweight="bold"); a.text(x + 8.2, 18.4, b, ha="center", va="center", fontsize=7.4, linespacing=1.55); a.text(x + 8.2, 7.8, s, ha="center", va="center", fontsize=7.4, color="#666666")
    if i < 4: a.annotate("", (x + 19.7, 18.5), (x + 16.7, 18.5), arrowprops=dict(arrowstyle="-|>", color="#666666", lw=1))
a.text(29.2, 2, "规模随细胞数线性增长，只算一次", ha="center", fontsize=7.4, color="#666666"); a.text(79.2, 2, "图的规模由地标数决定，划分可反复进行", ha="center", fontsize=7.4, color="#666666"); save(f, "fig_pipeline")
