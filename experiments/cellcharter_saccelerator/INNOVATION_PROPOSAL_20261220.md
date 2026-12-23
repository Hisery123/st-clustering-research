> **已被取代（2026-12-24）**：EAA 预筛未通过，停止。本文的文献核对范围、CASTLE 描述和“边界 F1 单调下降”有误，更正见 [新版方案](INNOVATION_PROPOSAL_20261224.md)。原文保留备查，请勿再运行 `edge_aware_pilot.nf`。

# 2026-12-20 创新调研与候选方案：保边多尺度邻域聚合（EAA）

作者：Claude（受用户委托的独立调研）。状态：**方案与脚本已就绪，尚未在用户数据上运行**。本文件只记录调研判断与预设协议，不含任何新实测结果。

## 1. 从既有证据出发的问题定义

PR-NNLS 的经验是：保留成熟母体的全部输入与求解器，只改一个有统计含义的假设，再用统一基准量化收益与代价。按这个思路回看 CellCharter，可以把它拆成三步：scVI 潜表示 $z_i$ → 按跳数环（ring）对邻居取**等权均值**并拼接 $[z_i, \bar z^{(1)}_i, \bar z^{(2)}_i, \bar z^{(3)}_i]$ → 全协方差 GMM。

我们自己的数据已经给出等权均值的一个代价：
- DLPFC 12 切片（3 供体）Oracle-K 评价中，聚合层数增加时**严格边界 F1 单调下降**（0.1441→0.1179），而 2-hop 容差 F1 上升（0.2863→0.5333）（[证据表](../cellcharter_dlpfc/THESIS_WRITING_EVIDENCE_MAP_20261122.md)，事后评价）。即聚合提高了区域内一致性，却把边界“抹平”。
- osmFISH 基线中，最大错误是 Cluster0 合并了内囊尾壳核、脑室和白质（[交叉计数](osmfish_k11_region_cluster_counts.tsv)），且这三块空间相邻、单纯连通性拆分无效——与“跨边界的均值把相邻区域拉向同一中间值”一致，但不构成因果证明。

**研究问题：** 在不重训 scVI、不改图、不改 GMM 的前提下，只把环内等权均值换成“与中心细胞表达相似度加权”的均值，能否在保持区域内平滑收益的同时减少跨边界混合？

## 2. 近邻方法核对（论文 + 官方代码，2026-12-20）

| 方法 | 邻域表征方式 | 与本问题的关系 |
|---|---|---|
| CellCharter（Varrone et al., Nat Genet 2023, [10.1038/s41588-023-01588-4](https://doi.org/10.1038/s41588-023-01588-4)） | 官方源码 `cellcharter/gr/_aggr.py`：环邻接行归一化后 `adj @ x`，即等权均值；另内置 `aggregations="var"`（环内方差） | 母体。`mean+var` 是作者已有的现成选项，必须作为强对照，不能把“加方差”当作新贡献 |
| BANKSY（Singhal et al., Nat Genet 2024, [10.1038/s41588-024-01664-3](https://doi.org/10.1038/s41588-024-01664-3)） | 空间高斯核加权的邻居均值 + 方位 Gabor 梯度（AGF），λ 混合后 Leiden | 权重只依赖**物理距离**，梯度项显式表达边界；不按表达相似度降权 |
| MENDER（Yuan, Nat Commun 2024, [10.1038/s41467-023-44367-9](https://doi.org/10.1038/s41467-023-44367-9)） | 多半径**细胞类型组成**直方图 | 需要细胞类型（或先聚类）；“组成上下文”方向已被它占据，故不作为首选 |
| NicheCompass（Birk et al., Nat Genet 2025, [10.1038/s41588-025-02120-6](https://doi.org/10.1038/s41588-025-02120-6)） | 以细胞通讯程序为先验的图神经网络 | 训练成本高，偏可解释生态位，不适合低成本增量 |
| CASTLE（Wei et al., PLoS Genet 2026, [10.1371/journal.pgen.1012365](https://doi.org/10.1371/journal.pgen.1012365)） | 用细胞类型或表达相似度**修剪空间图**，再做局部对比学习 | **最接近的前作**：同样认为纯空间近邻会跨边界。区别：CASTLE 是图修剪 + 对比学习训练；EAA 是零训练的连续加权，嵌在 CellCharter 原流程内 |

关键技术判断：CellCharter 使用**全协方差 GMM**，它对拼接块的逐块线性缩放不变（仿射不变性）。因此 BANKSY 式 λ 缩放、块加权等在 CellCharter 中几乎不改变结果，有效的改动必须**改变特征内容**本身。这也解释了此前“块权重/尺度校准”类思路收益有限。

## 3. 候选方案（按推荐顺序）

| 编号 | 机制 | 成本 | 价值与风险 | 判断 |
|---|---|---|---|---|
| **EAA（推荐）** | 环内权重 $w_{ij}=\exp(-\lVert z_i-z_j\rVert^2/2h^2)$，$h$=1-hop 边上潜表示距离中位数（无标签、无调参），其余与官方完全相同 | 秒级；只需冻结的 embedding 与坐标 | 直接针对我们观察到的“深度↑ → 严格边界F1↓”；双边滤波思想成熟，贡献在于零训练嵌入成熟流程并系统量化；风险：可能只在边界子群有效、整体 ARI 变化小 | **首选** |
| B. 环内异质性特征 | 在均值外加环内离散度 | 秒级 | CellCharter 已内置 `var`，新颖性低；作为 EAA 的强对照保留 | 对照 |
| C. 软组成上下文 | 先无监督细分细胞状态，再统计多尺度软组成 | 低 | 与 MENDER 高度重叠 | 暂不做 |
| D. 物理距离核聚合 | BANKSY 式高斯距离权重替代跳数 | 低 | 与 BANKSY 重叠；Delaunay 图上与跳数差异有限 | 可作后续对照 |
| 已排除 | ridge/自适应正则、重复坐标补全、两阶段缺失感知、Potts/共关联平滑、种子共识 | — | 已有真实负结果（本仓库及 AWCST 仓库） | 不重复 |

EAA 的科学定位：把“空间平滑与边界保持之间的权衡”作为研究问题，以“表达相似度引导的保边聚合”作为最小机制。即使整体 ARI 提升有限，只要能在边界子群上稳定改善而区域内不变差，也是一个可写、可复现的发现；若无效，则作为负结果并入“深度—边界权衡”的评价章节。

## 4. 最小可行实验 EAA-1（开发）

- **数据：** osmFISH（已见开发样本），冻结的官方 K11 CellCharter embedding（4839×40，前 10 维为自身块）与 QC 坐标。不重训 scVI。
- **四个预设变体：** `mean_replica`（重算官方均值，必须与 embedding 一致，偏差>1e-3 即中止）、`mean_var`（CellCharter 内置强对照）、`edge_aware`（EAA）、`random_weight`（同一权重多重集随机打乱，排除“任意非均匀权重”解释）。
- **聚类：** 同一 sklearn 全协方差 GMM（K=11，kmeans 初始化，n_init=1，tol 1e-3，max_iter 200，reg_covar 1e-6），GMM 种子 2023–2027 共 5 个，各变体配对。
- **评价（仅评分进程读参考标签）：** 官方 SACCELERATOR ARI.py（与全覆盖 sklearn ARI 交叉核对）、NMI；按冻结掩码的分组 ARI：边界细胞（1-hop 邻居中有不同参考区域）、内部细胞、孤立细胞。掩码只依赖图与参考标签，不依赖预测。
- **开发信号门槛（运行前固定）：** 相对 `mean_replica`，EAA 的边界 ARI 配对差中位数 ≥ +0.02 且 ≥4/5 种子为正；内部 ARI 配对差中位数 ≥ −0.01；同时边界 ARI 必须优于 `random_weight`。若 `mean_var` 达到同等效果，则不把 EAA 作为贡献。
- **注意：** osmFISH 有 477 个孤立（重复坐标）细胞，EAA 不改变它们（与基线同样为零上下文），分组 ARI 会单独报告。

## 5. 若开发信号成立：冻结后的确认实验 EAA-2

在不调任何参数（h 规则、层数、K 规则均冻结）的前提下，选 2–3 个本项目未用过、单细胞分辨率、带区域标注的 SACCELERATOR 数据集（候选：`STARmap-2018-mouse-cortex`、`xenium-mouse-brain-SergioSalas`、`abc_atlas_wmb_thalamus`；以官方下载与 QC 可行性为准），先跑官方 CellCharter 得到 embedding，再跑同样的四变体×5 种子评价。DLPFC（已见）只作补充描述。之后再考虑扩展到 BANKSY/MENDER 等基线的同口径比较。

## 6. 文件与一键运行

- [edge_aware_aggregation_pilot.py](edge_aware_aggregation_pilot.py)：图重建（Squidpy Delaunay + `cc.gr.remove_long_links`，与 SACCELERATOR CellCharter.py 一致）、环矩阵（复刻 `cellcharter._aggregate_neighbors`）、四变体聚合、5 种子 GMM。
- [score_edge_aware_pilot.py](score_edge_aware_pilot.py)：官方 ARI + NMI + 分组 ARI + 配对汇总。
- [edge_aware_pilot.nf](edge_aware_pilot.nf)：沿用 context_pilot.nf 的 WSL→Windows Python 布局，输出到 `_candidates/osmfish_Ssp_k11_edge_aware_v1`。
- 实现检查：助手在云端 sklearn 1.10.0 用 600 细胞合成数据（以 SciPy Delaunay 代替 Squidpy）跑通 4 变体×2 种子与评分全流程，replica 偏差 4e-7。**这只是代码检查，不是科研结果。**

用户本地唯一下一步（WSL，`git pull --ff-only` 之后）：

```bash
cd /mnt/d/paper/st-clustering-research/experiments/cellcharter_saccelerator && NXF_VER=24.10.9 ~/nextflow run edge_aware_pilot.nf -with-trace eaa1_trace.tsv
```

预期输出末尾打印 `EAA-1 summary` 表格；若在 replica 检查处中止，说明图重建与官方不一致，贴回完整报错即可，不需要改参数。
