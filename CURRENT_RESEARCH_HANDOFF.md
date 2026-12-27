# 2026-12-28 最新检查点：LMSD 官方对照、规模实验和论文初稿完成

**此检查点优先于以下历史待办。** LMSD（免训练多尺度地标图）已冻结，四种官方方法对照、正式计时、消融、低深度实验全部完成，论文初稿见 [manuscript_lmsd/main.pdf](manuscript_lmsd/main.pdf)。

- **精度（1 号鼠 + 艾伦小鼠，16 张，门槛事先写定）**：优于 jsPCA；对 RASP、SpatialLeiden 只达到“不差于”；对调参后的 BANKSY 细分区 NMI +0.013、大区 ARI -0.039，**“不差于”未通过**。不得写精度领先。
- **规模**：约 10 GB 可用内存下，157 万细胞 213 秒、4.9 GB；对手最多完成 26 万细胞。对 BANKSY 时间为 7%–11%、内存为 22%–27%。5 万至 15 万细胞时 RASP 更快。
- **模块**：精度几乎全部来自空间平滑；地标图不提高精度，55 万细胞时单次划分 1.4 秒对全细胞图 101 秒。
- **记录**：[协议与计时](experiments/count_first/OFFICIAL_BENCHMARK.md)、[最终确认](experiments/count_first/FINAL_CONFIRMATION.md)、[消融](experiments/count_first/LMSD_ABLATION.md)、[论文目录说明](manuscript_lmsd/README.md)。
- **未完成**：作者信息；其他组织或平台的验证；导师审阅。
- **下一步**：由作者审读初稿；若要投稿，优先补一个非小鼠脑的单细胞分辨率数据集。冻结配置不变。

---

# 2026-12-25 新主线候选：免训练的大规模空间分区方法（已有封存小鼠确认）

**优先级：目前证据最强的自主方法候选。** 流程：基因标准化 → 相邻细胞协方差降维 → 去中心细胞的随机游走平滑 → 微簇选 K，全程 CPU、不训练网络。

- 两只事先封存的小鼠（MERFISH，CCF 分区标签）上优于本机复现的 CellCharter：大区 ARI 配对差 +0.064（9/10 张）、+0.122（8/8 张）；细分区 NMI 约 +0.15（18/18 张）。157 万细胞端到端 204 秒、4.9 GB。DLPFC Visium 上 v1 中位 ARI 0.479 对 0.401（3 位供体，描述性）。
- 限制：对 BANKSY 式特征只小幅领先，且那是简化重现；多数部件为复用；两条门槛以微小差距未通过；尚未比较 RASP、jsPCA、官方 BANKSY。
- 完整方案、负结果、下一步：[METHOD_PROPOSAL_20261225.md](experiments/count_first/METHOD_PROPOSAL_20261225.md)。
- **下一步：** 先做官方快速方法对照，再冻结 v1 并用新数据确认。PWA-1 预设实验照旧保留；上一条效率路线中的微簇选 K 已并入本方法。

---

# 2026-12-24 效率路线检查点（与 PWA 并行，不改变 PWA 的下一步）

独立调研计算效率，预筛 4 个候选，**均未通过全部预设门槛**：基因合并、减少 scVI 训练、误差引导微簇加密已停止；“微簇压缩 + 两阶段选 K”保留，等一次最终确认。它在两张 Xenium 切片上选出的 K 与全量一致，CPU 上快约 16–21 倍（已扣除并行争抢），但确认集曲线相关 0.871 < 0.95；核心技术并不新，16 万细胞的 GPU 场景基本无收益。以上用 PCA 代替 scVI，且切片无人工分区。

- 瓶颈实测、负结果、前作与验证协议：[EFFICIENCY_PROPOSAL_20261224.md](experiments/efficiency_route/EFFICIENCY_PROPOSAL_20261224.md)。
- 效率路线下一步：按协议在 2 张未用过的切片上确认；不通过即停止。不要重复已停止的三个候选。
- PR-NNLS 投稿前需阅读并比较 SpaCoDA（DOI 10.21203/rs.3.rs-11482224/v1）。

---

# 2026-12-24 最新检查点：EAA 预筛未通过，改推精度加权聚合 PWA（弱信号，待验证）

**此检查点优先于以下历史待办。** 12-20 推荐的 EAA 不要再运行。Claude 在公开 osmFISH（已见开发集，PCA 代替 scVI，20 种子配对）上预筛：EAA、邻域轮廓相似、最均匀窗口、简化细胞组成均未达门槛。精度加权的 ARI 也未达标，但在 6/6 个模拟深度不均设定中 NMI 稳定高于权重打乱对照（+0.013 至 +0.024，事后观察）。12-20 版对文献阅读范围、CASTLE 和边界 F1 的表述有误，已更正。

- 方案、更正与门槛：[INNOVATION_PROPOSAL_20261224.md](experiments/cellcharter_saccelerator/INNOVATION_PROPOSAL_20261224.md)；[预筛汇总](experiments/cellcharter_saccelerator/prescreen_osmfish_pca_summary_20261224.tsv)。
- **唯一下一步：** `git pull --ff-only` 后在 experiments/cellcharter_saccelerator 运行 `NXF_VER=24.10.9 ~/nextflow run precision_weighted_pilot.nf -with-trace pwa1_trace.tsv`，回传 `PWA-1 summary` 和各行 weight CV。scVI 训练步骤与 Nextflow 尚未实跑。
- 不通过则停止聚合加权主线，转“邻域聚合设计系统消融”保底方案。

---

# 2026-12-20 最新检查点：Claude创新调研完成，推荐“保边多尺度邻域聚合（EAA）”

**此检查点优先于以下历史待办。** Claude按用户委托读取最新存档与负结果，核对CellCharter官方聚合源码（`gr/_aggr.py`，等权环均值，另有内置`var`选项）及BANKSY、MENDER、NicheCompass、CASTLE原文。关键判断：CellCharter的全协方差GMM对拼接块的线性缩放不变，块加权类改动基本无效，需改变特征内容；本项目DLPFC已有“聚合层数增加→严格边界F1下降（0.1441→0.1179）”的事后证据。推荐首选候选EAA：环内按与中心细胞scVI潜表示相似度的高斯权重加权（带宽=1-hop边潜距离中位数，无标签无调参），其余与官方流程完全相同；最近前作为CASTLE（相似度修剪图+对比学习），EAA为零训练连续加权。

- 方案与预设门槛：[INNOVATION_PROPOSAL_20261220.md](experiments/cellcharter_saccelerator/INNOVATION_PROPOSAL_20261220.md)。新增 `edge_aware_aggregation_pilot.py`、`score_edge_aware_pilot.py`、`edge_aware_pilot.nf`：冻结osmFISH K11 embedding，四变体（官方均值复刻含一致性闸门 / CellCharter内置mean+var强对照 / EAA / 权重打乱对照）×5个GMM种子，官方ARI+NMI+边界/内部/孤立分组ARI。
- 仅在云端合成数据完成代码检查，**未在用户数据运行，无科研结果**。
- **唯一下一步：** WSL `git pull --ff-only` 后运行 `NXF_VER=24.10.9 ~/nextflow run edge_aware_pilot.nf -with-trace eaa1_trace.tsv`（目录 experiments/cellcharter_saccelerator），回传 `EAA-1 summary`。达到预设门槛才冻结进入2–3个未见SACCELERATOR数据集的确认实验。

---

# 2026-12-19 最新检查点：两阶段候选结案，转向文献驱动创新

**此检查点优先于以下历史待办。** 用户已完成两阶段Nextflow pilot（fitTwoStage 1/1、scoreTwoStage 1/1），开发数据osmFISH、K11 Oracle-K、seed2023、4839有效细胞。四组全体/孤立/正常ARI：
- zero_predict 0.429122 / 0.120158 / 0.500713；
- self_predict 0.446421 / 0.101616 / 0.500713；
- coordinate_predict 0.508069 / 0.599642 / 0.500713；
- anchor_transfer 0.508069 / 0.599642 / 0.500713。
同坐标补全与更简单的标签迁移指标一致；正常ARI低于预设护栏0.560912，总体低于旧self_fallback 0.512501。两阶段主目标FAIL，孤立分组SIGNAL，停止该分支。新诊断476组同坐标两两QC计数完全相同（476/476；不同表达0），疑为重复记录，原始数据来源未核实。不能把重复记录修复称为已成立的新方法。用户已向CellCharter作者发出请教邮件，尚无回复。

**最新证据：** [详细结案与创新路线转向](experiments/cellcharter_saccelerator/RESEARCH_PIVOT_20261219.md)（commit 1d9824d21e954b5499dbcfb5354be55bacae8f80）；[四组真实指标](experiments/cellcharter_saccelerator/two_stage_context_results_20261219.tsv)（commit 3f28eac01f9701436e1226ed07b823b219e98b66）。仓库仅保存用户回传日志汇总，完整原始预测、矩阵和日志仍在D盘。独立数据测试尚无。

**唯一优先事项：** 用户先存档，再委托Claude独立调查创新方向。阅读仓库科研Skill、最新检查点、历史实验/论文；参考CellCharter、BANKSY、MENDER、NicheCompass、CASTLE及最近邻前作的论文与官方代码，提出少量有真实问题支撑、可独立实现的候选机制，推荐最小公平对照实验。允许重新选择成熟空间聚类母体，保留SACCELERATOR + Nextflow；不重做已完成实验、不继续搜索ridge或重复坐标补全、不修改历史毕业论文/PR-NNLS结果。正式Docker标准化尚未验证。具体候选机制及实验尚未确定或运行。

---

# 2026-12-19 收工续研检查点（最高优先级，原毕业论文历史结果保留）

用户已同意存档并停止本轮实验。项目继续使用官方SACCELERATOR数据/方法/ARI和Nextflow，Windows CellCharter 0.3.2/scVI0.20.3适配环境已跑通；正式Docker镜像未部署验证。osmFISH为开发数据（非独立测试），seed2023、有效域K=11、有效细胞4839/4839（原全表6471含Excluded 1632）。原版适配基线ARI 0.451627；历史K12 0.509766保留且不作择优。原始聚类1的477个细胞三个邻域块全零且与重构图孤立完全对应；476个共享精确坐标，1个无同坐标有效锚点。单纯连通性拆分假设不成立；自适应ridge虽降低条件数但未达预设精度门槛，停止搜索。
- 冻结特征的相同sklearn GMM匹配对照：原始零补全ARI 0.481379/孤立ARI 0/正常ARI 0.570912；自身回退0.512501/0/0.604486；同坐标共享0.504364/0.584997/0.498319。三组收敛与覆盖已真实报告，同坐标共享恢复孤立子群却使正常子群下降；总体ARI仍未超过简单回退。单次数据仅开发性证据，不声称独立泛化或方法原创性已成立。
- 完整已实测结果与边界：[实验说明](experiments/cellcharter_saccelerator/README.md)、[上下文实验结果](experiments/cellcharter_saccelerator/context_pilot_results_20261219.tsv)、[ridge实验结果](experiments/cellcharter_saccelerator/gmm_ridge_pilot_results_20261218.tsv)、[原始基线](experiments/cellcharter_saccelerator/baseline_osmfish_20261218.tsv)。最终分组结果commit 9ad1405e56e5d1c6e28517d93534399157b27559，最终README commit 80602a92b5b6b006e07e733b759768d52aa845fa。所有预测与完整日志在用户D盘；远端归档是用户终端报告的汇总，不宣称完整原始文件已上传。
- **下次唯一优先事项：** 先冻结并实现两阶段缺失感知GMM候选小试：只用4362正常上下文细胞拟合固定K11 GMM，固定模型与正常细胞标签，再对477孤立细胞进行不同特征补偿/同坐标标签转移（简单对照），官方全体及预先定义的分组ARI评价。避免正常群体被补偿扰动；随后决定独立真实数据验证和相关方法对照。该候选尚未编写或运行，不重跑今日已完成任务。旧毕业论文与PR-NNLS不变；用户本地继续一次一个操作。

---

# 2026-12-18 基线ARI已实测（最新续研检查点）

用户反馈原版SACCELERATOR方法的Windows版本适配CellCharter 0.3.2已用Nextflow完整训练/预测成功（cellcharter_02，8f/a081dc，1/1，工作流2m31s）；官方ARI评价eval_02成功（02/54c4ec）：ARI **0.509766**，匹配4839/6471参考细胞，全部预测均有参考，1632未预测，交集参考11类、预测12类。仅开发单样本，不是独立验证；K=12沿用元数据，不能因交集11类而事后重设以抬高分数。上游原代码保留；预测接口仅加进程内兼容别名，参考Region列只作表头适配。已记录[结果表](experiments/cellcharter_saccelerator/baseline_osmfish_20261218.tsv)与[过程及边界](experiments/cellcharter_saccelerator/README.md)，原失败日志在用户本地，未读取完整预测。下一步核对QC与各区域预测覆盖，确认基线误差后再设计少量增量候选。旧毕业论文实验和PR-NNLS不变。

---

# 2026-12-18 新续研检查点（与旧稿并行，旧结果不重跑）

用户决定按第四篇的Nextflow+Docker工作方式重新探索CellCharter方法论文。官方SACCELERATOR下载/QC已由用户报告成功；Windows CellCharter 0.3.2/scVI 0.20.3导入与CUDA可用已报告，未训练模型。用户Git快进至fffc0f8，前三份适配文件已同步；新增Nextflow pilot.nf提交ec06d6e，README更新5f1bcd7，尚未同步或执行。详见[独立开发实验目录](experiments/cellcharter_saccelerator/README.md)。下一步同步新提交，跑单样本官方方法适配基线，再用官方评价。Docker统一环境待基线跑通后处理；旧毕业论文及其全部结果不变。osmfish_Ssp只作开发，后续冻结独立验证。

---

# CURRENT_RESEARCH_HANDOFF — 2026-11-23 CellCharter论文继续写作

> **本文件是新对话直接接手的精简入口。** 当前状态优先依据 [PROJECT_STATE.md](PROJECT_STATE.md)。完整旧交接历史已归档至 [ARCHIVED_HANDOFF_BEFORE_20261123_CHECKPOINT.md](RESEARCH_JOURNAL/ARCHIVED_HANDOFF_BEFORE_20261123_CHECKPOINT.md)。不要依据早期段落中“E3/E4/E5未做”的历史描述重新启动实验。

## 最新交接快照：2026-11-23 收工，P0/P1已上GitHub，P1编译待开始

- **GitHub main 经独立核查：`088c8d4730dee35791e34e0ae6374452bf52a6ee`。** 用户Windows已将P0/P1审查安全合并包解压至仓库，显示58个全为新增（A）且没有M/D；已执行commit `088c8d4`、push成功（`f17314b..088c8d4`），下一次不再要求`git add/commit/push`这些已完成步骤。
- **当前有效论文入口：** [P1 TeX](experiments/cellcharter_dlpfc/cellcharter_study_full_preview_p1_20261124.tex)；P0/P1目录含[证据表](experiments/cellcharter_dlpfc/REV_P0_20261124/REV_P0_EVIDENCE_TABLE_20261124.md)、[P1证据映射](experiments/cellcharter_dlpfc/P1_20261124/P1_EVIDENCE_MAP_20261124.md)、派生汇总、脚本、差异说明。**V1/V2均保留，V2 39页PDF真实编译完成；P1仍未编译、没有P1 PDF验收。**
- **本轮Claude与ChatGPT写作工作：** 朋友电脑产生P0科学修订及P1正式学术叙事稿，本助手审查压缩包并通过独立补丁修订三处重要风险：全配置优于非空间的错误泛化、0.4418与0.4438相近被表述为实现一致、缺E4时附录静默缺失。用户将审查版58新文件实际提交到GitHub。写作须遵照[学术叙事与贡献凝练标准](ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md)（科研问题、独立评价贡献、主要发现、性能权衡；不写流水账、不强制标题用“复现”，但不冒充原创算法、不删负结果）。
- **唯一下一行动**：用户在科研电脑上按前一轮准备的PowerShell命令，对 `experiments/cellcharter_dlpfc/cellcharter_study_full_preview_p1_20261124.tex` 执行**第一遍XeLaTeX**，写入隔离目录 `D:\paper\CellCharter_reproduction\results\cellcharter_thesis_p1_compile_20261123`；返回`XELATEX_FIRST_EXIT`与最后35行日志。之后才单步BibTeX及第二、三遍XeLaTeX，检查两张新增pgfplots图、正文/附录36图、引用、封面及学校格式。**目前没有P1编译成功证据。**
- 不启动新训练、不修改冻结实验CSV/SVG/预测、不重做Git修复或E4 PDF转换。DLPFC n=3独立供体/12切片，乳腺癌外部n=6独立患者；严格区分Oracle-K、K-blind、后验评分和对照局限。学校模板、导师认可仍未完成。

## 项目定位与职责

用户使用Windows/PowerShell亲自运行，助手审查设计、代码、实验统计、LaTeX稿件并逐步维护GitHub；按**毕业论文先行**原则，对成熟CellCharter流程开展已完成的多尺度、K敏感性、边界、成熟基线及外部六患者系统评价，不强行宣称新方法。原始实验数据、负结果、后验分析和K选择局限如实披露。DLPFC独立$n=3$供体（12切片嵌套），乳腺癌独立$n=6$患者，不将seed/spot作为生物独立n。

## 今后论文改写的核心风格要求（用户2026-11-23明确）

**请先阅读 [ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md](ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md)，并遵循 [AGENTS.md](AGENTS.md) 的对应规则。** 用户明确不接受把“跑了哪些E1/E2/E3实验”“保存了哪些CSV/SHA/提交”“复现审计通过”依次罗列成正式论文。应先严格内部审查证据，再用成熟的学术表达，围绕**科学问题、尚未充分讨论的评价维度、研究设计、整体与局部指标不一致/跨患者异质性等真实发现、学术和应用意义**组织段落。善于凝练贡献、正向陈述可证实的发现，但不掩盖负结果、不能夸大新颖性或因果。CellCharter既有机制必须在方法中清楚归属原作者，**标题不强制使用“复现”**。目标为硕士毕业、普通SCI四区仅作质量参考，不以顶刊增量要求无限追加实验。Claude修订P0稿也必须遵守这一标准。

## 已确认完成并有文件

1. **E1/E2、E3c、E3d、E3b、E5a、E5b**完成并归档相应结果/审计；主要数值入口 [THESIS_WRITING_EVIDENCE_MAP_20261122.md](experiments/cellcharter_dlpfc/THESIS_WRITING_EVIDENCE_MAP_20261122.md)。E3b容差和E3d ARI/NMI评分属于事后后验。
2. **原始文件字节完整性**：E3b原预测1200份、E4来源86份（36SVG、36CSV、12manifest和2JSON）在Windows源SHA校验与GitHub原始Git对象检查中均通过。用户的修复日志为`E3B_E4_EXACT_SOURCE_PUSH_PASS e3b=1200 e4=86 changed=1286`；修复提交`6d4bc09bb6f98d0dff13a442fee1dd4759e998c2`，助手逐一比对远端完整Git tree与两份修复审计：**1286/1286一致**。**勿再重跑原始数据修复/上传脚本。**
3. **论文已有初稿**：`experiments/cellcharter_dlpfc/`下 `chapter_02_background_rewrite_v1_20261122.tex`、`chapter_03_methods_rewrite_v1_20261122.tex`、`chapter_04_results_rewrite_v1_20261122.tex`，另有`cellcharter_study_introduction_module_v1_20261122.tex`、`cellcharter_study_conclusion_module_v1_20261122.tex`、`thesis_cellcharter_verified_references_20261122.bib`、`cellcharter_study_full_preview_v1_20261122.tex`与`appendix_e4_all12_figures_v1_20261122.tex`。
4. E4真实SVG原件与CSV在`E4_SOURCE_FIGURES_20261122_RELEASE/figures/`下；正文固定三个结果知情代表图151507、151671、151675，附录保留全12切片/36图。本地36份PDF已由Codex归档GitHub main（`110b7e19`），远端提交结构与元数据经助手核查；真实LaTeX编译及代表图排版验收待做。

## 最新E4上传与复核（2026-11-23）

- GitHub `main` 已确认 HEAD `110b7e19a4a5e1af5680bcade7218cc2034bf975`，真实提交含39个新增文件（36个PDF、3份元数据），路径`experiments/cellcharter_dlpfc/E4_SOURCE_FIGURES_20261122_RELEASE/figures_pdf/{slice}/`。PDF来自Windows Codex原有3张+新转换33张，不重新训练/绘图/转换。
- GitHub连接直接检查12个切片子目录、36条远端清单与审计JSON，逐一相符；36源SVG哈希与冻结`SOURCE_SHA256.csv`一致。Codex报告提交后远端重新下载PDF文件字节并检验SHA256 36/36通过；**助手未亲自下载全部36个远端PDF二进制重算**，不能混淆证据等级。Codex归档和转换过程中的下载中断、日志编码/扫描误报已在审计中保留。
- 现有专题初稿`cellcharter_study_full_preview_v1_20261122.tex`和36图附录已引用本次新增PDF对应目录，但**未在Windows本地实际XeLaTeX/BibTeX编译，也未进入学校正式模板/导师Claude终审**。

## 下一唯一行动

让用户在Windows PowerShell只执行一条**只读**版本/可执行路径检查，确认`xelatex`和`bibtex`是否可用；用户回传真实输出后再决定实际编译方案。禁止为排版而重训或更改科研CSV、SVG、预测；保持Oracle-K、事后分析、独立供体n=3/外部患者n=6和负结果不变。

## 最新论文编译与排版问题（2026-11-23）

- 用户Windows实际完成 MiKTeX XeLaTeX/BibTeX/XeLaTeX/XeLaTeX，全部退出码0；V1专题预览从42页更新为43页。上传的43页完整PDF经助手实际检查：40张图均插入，其中附录完整36张；没有完全空白页，但P16与P26几乎空白，附录P29–42图件偏小且浮动队列导致P33/P37/P42的分节标题落在对应图后，图40与参考文献混排。**不是图片生成失败，不得将V1版式认定通过。**
- 新增V2两个独立TeX文件，不覆盖旧V1：`experiments/cellcharter_dlpfc/cellcharter_study_full_preview_layout_v2_20261123.tex`和`appendix_e4_all12_figures_layout_v2_20261123.tex`。仅更改预览排版（页边距2.6→2.4 cm，parskip 0.3→0.08 em，正文载入caption、36附录图从可浮动figure换为非浮动minipage+`captionof`；科研文本、图像路径、图注、标签和原PDF无改动）。静态核查覆盖36图；**V2尚未经过真实编译或视觉验收**。
- 下一步唯一命令：本地`D:\paper\st-clustering-research`执行安全`git pull --ff-only`同步V2稿；失败保留输出，不覆盖文件。收到真实结果后按单步操作在**新独立输出目录**编译V2，然后检查小节标题顺序、p16/p26类似孤行以及所有40幅图及参考文献。V1保留可回退。

## 2026-11-23 V2真实PDF审阅（后于早期“V2尚未编译”条目，覆盖旧状态）

- 用户运行V2的XeLaTeX/BibTeX/XeLaTeX/XeLaTeX全部退出码0，最终预览PDF **39页**，已上传至本轮对话。助手实际抽取39页文字、核对图注1–40、小节标题A.1–A.12，渲染与V1的16/26/42页及V2的14/23/25/26/37/38/39页典型页面比较。
- **已修复**：V1 P16、P26仅剩末尾两行的大面积留白/孤行页在V2已无；附录小节先于其三幅科研图，36图齐全，正文4图齐全（图1–40），BibTeX 10条文献列出。V2 P14/23/25的部分留白主要为强制章节换页，不能一律认定异常。
- **尚未修复**：V2第38页仍同时显示最后图40与参考文献，第39页仅剩最后2条，浪费页面；多张附录图在A4尺寸下文字过小；数学排版、术语断行、文献原文核查与学校正式模板均未通过。**不能称正式学位论文排版PASS。**
- **下一行动**：获得学校正式硕士论文格式要求/模板（优先用户本人提供准确版），然后决定正式稿中的图尺寸、附录形式和文献分页；不要反复仅为减少预览页数改版，也不修改任何科学数据/冻结图像。V1/V2均保留可追溯原版本。

## 最新提交：专题39页V2 PDF已归档GitHub（2026-11-23）

- Windows用户正常commit/push到`main`：`bb730c2a60cd20ecb993da9f1406fc94d65aee43`；仅新增`experiments/cellcharter_dlpfc/preview_pdfs/cellcharter_study_full_preview_layout_v2_20261123.pdf`。
- 助手GitHub连接独立核对commit、main HEAD、Git tree文件路径；远端Git blob `d08116b02c6428b44c0ef29cab05490b0b3a248b`，40,556,088字节，与用户本轮上传的PDF实物经Git blob计算完全一致（本地实物SHA256：`021a09d7a72d58b2e2ad97f41d2bcb82c5fbd7f5980e93f8284d973bb51eda87`，39页）。远端并非借助工具完整重下载二进制后计算SHA256，勿夸大。
- 正确状态：**CellCharter研究专题初稿基本完整且PDF已归档**，非硕士整篇终稿；P38最后一张附录图与参考文献混排、P39仅两条文献、附录纸面字偏小、正式学位模板、引文审查与导师/Claude终审未完成。
- 下一步优先取得学校硕士论文正式模板/规范，整合研究专题和其它章节；避免重复实验、重新转换图、盲目压缩页数。

## 自检问题（新GPT接手）

- 原始实验数据是否缺失？E3b/E4当前不缺，字节级已修复；其他E5a/E5b原始逐spot预测的GitHub发布范围另依归档说明，不能假装全部已公开。
- 当前真正卡点？**V2已真实编译39页并经实物审核，主要错位问题修复；仍须学校模板适配及最后图/参考文献分页处理，文献和科研论述终审未完成。**
- 能否继续写作？可以，现有正文完整首稿在仓库；不能因排版未完成就说全部实验未做。
- 最应避免什么？重复训练、伪重复、将事后结果写成预注册、把标签知情Oracle-K写成无标签、把BayesSpace不利结果删掉、虚构图和引用。
