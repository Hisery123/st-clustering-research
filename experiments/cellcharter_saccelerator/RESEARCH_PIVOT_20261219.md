# 2026-12-19 两阶段候选结案与创新路线转向

## 实测：two_stage_context_pilot
来源：用户 Windows/WSL 终端回传日志（并行stdout存在交错；仅收录清晰的实际数值，不声称读取过D盘完整产物）。运行 `trusting_bohr`，workflow revision fb9e583e90，fitTwoStage 17/cd231c 1/1、scoreTwoStage 02/6fc75d 1/1 成功。数据 osmfish_Ssp / osmFISH_SScortex_mouse_all_cells，SACCELERATOR commit 559325a4b5335a7c2d08a52f50109717aa2379cb。4839×40冻结embedding，4362正常细胞拟合、477缺失上下文细胞推断，K=11 Oracle-K，seed=2023，sklearn1.7.2。单次正常组GMM收敛、26迭代、11类、最大协方差条件数679.8577496516123、fit_predict_normal_seconds=1.4631780000000845。四种预测覆盖4839有效细胞（同一已见开发样本），正常标签不变；这不是独立样本验证。
 
完整可机器读取的终端指标见 [two_stage_context_results_20261219.tsv](two_stage_context_results_20261219.tsv)，提交3f28eac01f9701436e1226ed07b823b219e98b66。

| 方法 | 全体ARI | 477孤立ARI | 4362正常ARI |
|---|---:|---:|---:|
| zero_predict | 0.429122 | 0.120158 | 0.500713 |
| self_predict | 0.446421 | 0.101616 | 0.500713 |
| coordinate_predict | 0.508069 | 0.599642 | 0.500713 |
| anchor_transfer | 0.508069 | 0.599642 | 0.500713 |

同坐标特征补全和简单锚点标签迁移的指标完全相同（尚未逐ID独立核对两种预测是否相同）。后两种通过预设整体≥0.501379、孤立≥0.55，但正常组0.500713低于预设护栏0.560912，且整体低于上一轮简单self_fallback 0.512501。**主目标FAIL，孤立分组SIGNAL；复杂补全不优于简单替代，STOP该方法分支。** 不以局部信号或条件数改善代替核心精度护栏。既有ridge、连通性拆分负结果与上下文补全结果全部保留。

## 新实测：重复坐标的来源诊断
用户在同一预测ID集读取 qc/observations.tsv、qc/coordinates.tsv、qc/counts.mtx，使用已验证可运行的Windows CellCharter Python环境，对齐观测ID、按观测数确定计数矩阵方向、按(X,Y)精确分组，并比较每组两行稀疏计数。终端原始输出：
```
Duplicate coordinate pairs: 476
Identical expression pairs: 476
Different expression pairs: 0
```
坐标相同且表达计数完全相同，强烈提示重复记录，而非普通真实细胞邻域缺失。该命令假定QC矩阵行顺序对应observations.tsv；原始loom文件、重复记录具体来源以及逐对原始CellID仍未核实。不能据此认定上游软件错误、真实重复细胞来源或普遍性。SACCELERATOR此数据导入脚本（固定commit）直接读取loom并输出obs、X/Y、计数：[osmfish_Ssp.py](https://github.com/SpatialHackathon/SACCELERATOR/blob/559325a4b5335a7c2d08a52f50109717aa2379cb/data/osmfish_Ssp/osmfish_Ssp.py)。后续如需核对，优先追溯公开原始loom与预处理记录；不删除或改写冻结数据，不将去重收益包装为算法创新。

## 文献线索与对外交流
已核对CellCharter原论文（[Nature Genetics 2024](https://doi.org/10.1038/s41588-023-01588-4)）、官方[空间图教程](https://cellcharter.readthedocs.io/en/latest/notebooks/codex_mouse_spleen.html)：教程明确讨论Delaunay可能产生远距离边及距离阈值因数据而异。用户已通过写作邮件界面向CellCharter第一作者/软件维护者发出学术请教邮件，询问空间图、邻域聚合和聚类稳健性方面的改进机会；**尚无作者回复，不将邮件视为作者背书。** 不在仓库公开邮件正文或个人通信内容。
 
优先阅读以下方法及其源码/消融（已有文献元数据/初步机制核对，未全面精读或查新）：
- BANKSY, Nature Genetics 2024, [DOI](https://doi.org/10.1038/s41588-024-01664-3)：邻域核、局部表达和方向性特征。
- MENDER, Nature Communications 2024, [DOI](https://doi.org/10.1038/s41467-023-44367-9)：多尺度细胞上下文。
- NicheCompass, Nature Genetics 2025, [DOI](https://doi.org/10.1038/s41588-025-02120-6)：细胞通信程序引导的空间表征。
- CASTLE, PLOS Genetics 2026, [DOI](https://doi.org/10.1371/journal.pgen.1012365)：结合细胞类型/表达相似性和空间近邻构图，已与CellCharter比较。区分独立生物学标注与评价真值可能的依赖。
上述为相关方法，不声称都是直接修改CellCharter的后续论文，也不声称已发现原创机制。

## 决策与下一步
用户要求先存档，再请Claude作为独立科研协作者寻找创新点。保留成熟SACCELERATOR+Nextflow执行体系及已训练特征，允许基于其他成熟方法重新挑选母体；不执着于CellCharter单一模块，不重跑旧实验，不再调ridge/重复坐标补全。请Claude读取最新检查点、科研Skill、历史实验与主稿，结合原论文及后续/相近方法的实际源码和消融，寻找可解释、低成本、可独立实现的增量机制；给少数最值得测试的方案并推荐一个最小实验。优先真实普遍缺陷、匹配强基线和简单替代；若有价值再冻结独立数据验证。原毕业论文历史版本、PR-NNLS及其结果不动；目前无已确立新空间聚类方法。所有真实预测、完整运行日志及矩阵留在用户D盘，本次GitHub归档为终端结果汇总和研究决策，不冒称全部原始数据已备份。
