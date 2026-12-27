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

# PROJECT_STATE — CellCharter空间聚类研究专题（最新检查点）

**更新日期：2026-11-23（用户要求科研存档）**  
**仓库：** `Hisery123/st-clustering-research`，`main`。本文档为精简权威快照；原长篇历史已完整备份到 [ARCHIVED_PROJECT_STATE_BEFORE_20261123_CHECKPOINT.md](RESEARCH_JOURNAL/ARCHIVED_PROJECT_STATE_BEFORE_20261123_CHECKPOINT.md)，不应按历史中旧的“待做实验”段落复原当前计划。更详尽交接见 [CURRENT_RESEARCH_HANDOFF.md](CURRENT_RESEARCH_HANDOFF.md)、[2026-11-23科研日记](RESEARCH_JOURNAL/2026-11-23.md)。

## 零、最新收工检查点：P0/P1学术修订版已上传，P1尚未编译（2026-11-23，最高时序优先级）

> **本段是最新状态，覆盖本文件下面早期的“下一步检查xelatex / 编译V1或V2 / 获取模板”之类历史待办，不代表早期工作未完成。** 下次只从下面的唯一下一步恢复，勿重做E3/E4/E5、SVG转PDF、P0/P1文件导入或Git推送。

- **截至收工远端GitHub main HEAD，经连接独立查询：** `088c8d4730dee35791e34e0ae6374452bf52a6ee`。用户Windows实际执行`git status --short`空输出；`git pull --ff-only`将本地`bb730c2`快进到`f17314b`，纳入最新学术写作规范；成功解压本次审查后的P0/P1包；`git add`后输出**58个全为A（新增），无M或D**；本地提交`088c8d4`（58 files, 5823 insertions）；`git push origin main`回报`f17314b..088c8d4 main -> main`。随后助手独立核实远端HEAD及P1主稿、两份证据表实际存在。**远端归档完成，无需再推一次。**
- **新稿入口：** [P1主稿](experiments/cellcharter_dlpfc/cellcharter_study_full_preview_p1_20261124.tex)；[P1证据映射](experiments/cellcharter_dlpfc/P1_20261124/P1_EVIDENCE_MAP_20261124.md)；[P0证据表](experiments/cellcharter_dlpfc/REV_P0_20261124/REV_P0_EVIDENCE_TABLE_20261124.md)。P0/P1各自目录保留修改日志、静态核对、派生T1–T11汇总与源脚本；旧V1/V2源稿及V2 39页PDF均未被覆盖。新上传文件曾有LF→CRLF提示，属于Windows Git换行符警告；不可仅凭提示声称上传后的所有字节保真已验收，必要时依清单复核。
- **写作进展与边界：** Claude在朋友电脑制作P0科学修订及P1学术叙事版本；本助手曾审查用户提供的压缩包，纠正“所有邻域配置优于非空间方法”的泛化、把0.4418与原作者0.4438数值相近误读为实现一致、以及缺失E4图时附录可能静默跳过的问题；发布安全合并包，用户已实地导入并推送。写作目标见 [ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md](ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md)：**内部严审、成稿突出真实研究问题与贡献，不写实验流水账，也不强制标题含“复现”**。学位论文优先，普通SCI四区仅写作/工作量参考而非保证。
- **未完成（严格不得标PASS）：** P1尚未在Windows实际运行 XeLaTeX/BibTeX；尚无P1编译日志、PDF或图页/公式/引文的实物验收，`pgfplots`新增图是否正常显示未知；尚未套用学校正式学位论文模板，尚未完成导师/Claude最终全文审阅。此前V1/V2真实编译成功不等于P1编译成功。
- **唯一下一步（下次会话再执行，今天收工）：** 在 Windows `D:\paper\st-clustering-research\experiments\cellcharter_dlpfc` 以 `cellcharter_study_full_preview_p1_20261124.tex` 为入口，按已经规划的**新隔离目录** `D:\paper\CellCharter_reproduction\results\cellcharter_thesis_p1_compile_20261123` 进行**第一遍 XeLaTeX**并回传`XELATEX_FIRST_EXIT`及日志末尾；失败则只修真实编译错误，成功后再单步BibTeX→XeLaTeX×2及PDF实物审查。**今天未执行P1编译，不要补写成功。** 不修改科研CSV/预测/源图，不重训。
- **给接手GPT的5个重要提醒：** ①远端`088c8d4`已归档P0/P1，不重复上传；②现在重点是P1实际编译与论文表达，不是继续探索新算法；③V1=43页、V2=39页已有真实PDF，P1没有；④DLPFC独立供体n=3、外部乳腺癌患者n=6，Oracle-K/K-blind、事后评价、BayesSpace对照边界及负结果不可抹去；⑤本地Windows由用户亲自操作，每回合最多一条命令，报错要看真实输出。

## 一、研究目标和科研约束

- **硕士毕业论文优先**：CellCharter成熟流程的多尺度空间聚类、K选择、边界与外部样本系统实证评价；不强行宣称新算法/已证实创新。不为高创新性无限增加实验；已有负结果完整写入论文。
- 用户**在Windows PowerShell手动操作**；助手负责审查、文稿、版本和日志。涉及本地命令每次只给**一条**，收到真实输出后推进；不默认Codex/自动控机。
- 区分真实结果/文献原文/假设/未来计划；Oracle-K与K-blind、事后分析、样本层级不可混淆。DLPFC **3名独立供体（12张嵌套切片）**，Wu乳腺癌外部 **6名独立患者**，seed/spot/空间边不是生物重复。不掩盖BayesSpace对照问题、外部低ARI、边界严格F1下降。
- 以实际源脚本、原始文件及SHA为最高证据，日志和本快照作为导航；用户和Claude最后审核不等于已经通过。

- **长期学术写作标准（2026-11-23新增）**：必须依 [学术叙事与研究贡献写作标准](ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md) 进行“内部严格审稿、正式积极表达”。正文以研究问题→评价设计→核心发现→意义为主线，不能按E1/E2/E3的执行时间或上传记录写流水账；标题不必机械写“复现”，但原作者算法归属、全部负结果和局限必须准确。硕士毕业优先、SCI四区仅作参考，不要求顶刊级全新算法。

## 二、截至存档已验证

| 内容 | 当前实际状态与证据 |
|---|---|
| E1/E2、E3c、E3d、E3b、E5a、E5b | 原先完成的研究方案、模型运行及对应CSV审计归档；论文主要数值来源见 [THESIS_WRITING_EVIDENCE_MAP_20261122.md](experiments/cellcharter_dlpfc/THESIS_WRITING_EVIDENCE_MAP_20261122.md) 和 [RESULTS_ARCHIVE_STATUS_20261122.md](experiments/cellcharter_dlpfc/RESULTS_ARCHIVE_STATUS_20261122.md)。E3d后验ARI/NMI、E3b边界容差是**事后追加**评价。 |
| E3b原始预测 | **1200/1200原始预测CSV**在GitHub。2026-11-23 Windows端从原始ZIP `cfad75dbc35723c72e52f8906b07e1b81048ff70fcf04df709d41ae42bc1302b` 验证后恢复原字节Git对象，远端1286对象复核中E3b为1200/1200。原件目录 [E3B_E1E2_1200_PREDICTIONS_20261122](experiments/cellcharter_dlpfc/E3B_E1E2_1200_PREDICTIONS_20261122/)。 |
| E4原始可编辑科研图 | GitHub有**36 SVG + 36 CSV +12逐切片manifest +原批次状态和审计JSON**，另有来源清单/README。2026-11-23远端修复后E4 **86/86原始对象SHA匹配**，加上E3b合计**1286/1286**。源目录 [E4_SOURCE_FIGURES_20261122_RELEASE](experiments/cellcharter_dlpfc/E4_SOURCE_FIGURES_20261122_RELEASE/)。修复完成的commit：`6d4bc09bb6f98d0dff13a442fee1dd4759e998c2`。|
| 科研论文正文 | 已上传CellCharter专题[第二章](experiments/cellcharter_dlpfc/chapter_02_background_rewrite_v1_20261122.tex)、[第三章](experiments/cellcharter_dlpfc/chapter_03_methods_rewrite_v1_20261122.tex)、[第四章](experiments/cellcharter_dlpfc/chapter_04_results_rewrite_v1_20261122.tex) V1，专题引言/结论、BibTeX、[合稿预览入口](experiments/cellcharter_dlpfc/cellcharter_study_full_preview_v1_20261122.tex)以及[12切片36图附录](experiments/cellcharter_dlpfc/appendix_e4_all12_figures_v1_20261122.tex)。历史11月12日旧稿保留。**这只是CellCharter研究专题初稿，不等于整篇硕士论文终稿。**|
| 文稿检查 | TeX文本静态检查基本通过。**未进行真实XeLaTeX/BibTeX编译；未应用学校正式学位论文模板；未交导师或Claude正式审阅。**E4图位采用原始SVG派生矢量PDF路径，文件不存在时只显示待插图提示。 |

## 三、E4 SVG→PDF 已上传GitHub（2026-11-23最新）

- **真实远端提交**：`110b7e19a4a5e1af5680bcade7218cc2034bf975`（`main` HEAD已核实），提交仅新增`E4_SOURCE_FIGURES_20261122_RELEASE/figures_pdf/`下36个PDF、`CONVERSION_SHA256.csv`、`CONVERSION_AUDIT.json`、`README.md`，合计39文件，未修改科研原件和稿件。目录：[figures_pdf](experiments/cellcharter_dlpfc/E4_SOURCE_FIGURES_20261122_RELEASE/figures_pdf/)。
- **转换事实与原始报告**：用户Windows本地Codex（Microsoft Store Inkscape 1.4.4）按PDF1.5、文字转路径、滤镜回退300dpi处理，原151507的3PDF保留，新增33张，合计12切片×3图=36张；Codex报告转换失败0次，有一次已恢复的GBK日志`UnicodeEncodeError`，完整日志仍在Windows。
- **助手独立核实范围**：通过GitHub连接读取实际commit的39项文件和`main` HEAD；远端目录12切片+3元数据存在。直接检查远端36行`CONVERSION_SHA256.csv`与36项`CONVERSION_AUDIT.json`完整一致（PDF路径、SHA256、字节、原SVG SHA），33项`success`+3项`existing_protected`，无重复/缺项，PDF字节数汇总66,324,070。36/36来源SVG的路径和SHA256与冻结`SOURCE_SHA256.csv`逐项一致。**远端36张PDF的实际字节SHA256系用户Codex后推送报告重下GitHub对象核算36/36；助手这次未亲自下载全部36个二进制PDF重算SHA，因此不得写成助手独立字节验证36/36。**此前151507的3个PDF用户上传实物已与本地清单SHA一致。
- **未完成**：真实XeLaTeX/BibTeX合稿编译、学校学位论文模板适配、图件排版可读性复核、参考文献完整性核查、Claude与导师终审。E4 PDF归档不是科研新实验、新算法或学位论文完成的证据。原始SVG/CSV与E3b之前的原字节修复已完成，不重复转换/训练/修复。

## 四、恢复工作：唯一下一步

**开始论文真实排版编译阶段**：仓库中的`cellcharter_study_full_preview_v1_20261122.tex`和`appendix_e4_all12_figures_v1_20261122.tex`已使用与远端`figures_pdf/`一致的相对路径；但尚未在Windows本地确认可用XeLaTeX/BibTeX。**第一步仅在本地检查`xelatex`和`bibtex`是否可调用**，不运行编译、不覆盖实验数据；根据检查结果再给下一条操作。之后编译独立专题预览、核对代表图151507/151671/151675及参考文献，再接入学校正式模板并送Claude审查。

## 五、首次真实LaTeX编译和PDF布局审查（2026-11-23）

- **Windows实际编译完成**：MiKTeX的`xelatex`与`bibtex`可调用；用户实际执行 XeLaTeX第一遍退出码0，产出42页；BibTeX退出码0；XeLaTeX第二、第三遍退出码0，最终专题预览`cellcharter_study_full_preview_v1_20261122.pdf` **43页**。输出位于本地`D:\paper\CellCharter_reproduction\results\cellcharter_thesis_preview_compile_20261123\`，不等于整篇硕士论文终稿。
- **助手实物PDF独立检查**：用户上传完整43页PDF；没有全空白页，原36张E4附录图均进入PDF（正文另4张图，共图1–40）；但P16、P26分别仅剩一小段末行，P2/P7/P28也留白较多；附录P29–42小图有大片白边，且`figure[htbp]`浮动导致P33/P37/P42出现切片小节标题迟于其图片，最后一幅图跑到参考文献页附近。这是**实际排版缺陷，当前不得标记论文版式PASS**。有Underfull hbox警告，不等于错误。
- **已安全新增未经编译的排版试验V2，保留V1完全不动**：`experiments/cellcharter_dlpfc/cellcharter_study_full_preview_layout_v2_20261123.tex`及`appendix_e4_all12_figures_layout_v2_20261123.tex`。主文件仅收紧预览页边距/段距、载入caption包和改引用V2附录；附录对36个`figure[htbp]`替换为非浮动minipage+`captionof{figure}`，保持原图路径、内容与caption/label不改。**V2目前静态检查36/36，但没有用户Windows实际编译和视觉验收，是否消除留白待验证。**
- 下一唯一操作：Windows本地 `D:\paper\st-clustering-research` 用`git pull --ff-only`取得已提交的两个V2源稿（若有工作区冲突停止，不强制覆盖）；随后单独编译V2输出到新的隔离目录，经图片顺序/目录标题/页数/参考文献核验再决定如何排版。原V1实验数据、SVG、PDF及稿件保持不变。

## 六、V2真实39页PDF验收（2026-11-23最终本轮反馈）

- 用户Windows真实完成V2 `XeLaTeX→BibTeX→XeLaTeX→XeLaTeX`，全部退出码0；首次38页，二次/三次稳定为**39页**。用户上传`cellcharter_study_full_preview_layout_v2_20261123.pdf`原件；助手使用本地PyMuPDF抽取39页内容并渲染比较V1典型缺陷页面。
- **通过项**：V1中第16/26页仅2行正文的严重孤行页在V2消失；附录12个切片小节标题`A.1–A.12`均先于其对应三幅图；40张插图按图1–40完整出现（正文4 + 附录36）；参考文献10条已在PDF中，未发现全空白页。V1为43页，V2为39页，但减少4页本身不是质量判据。
- **未过项/待正式模板处置**：V2 PDF第38页仍是最后`图40（151676混淆矩阵）`与参考文献同页，第39页仅第9/10条参考文献而大幅留白；附录多为每页3小图，A4纸面文字/矩阵数字可能过小；第14/23/25页各留约半页空白主要因主文件章间`\clearpage`，不必为压页数牺牲章节起始规范；正文部分数学符号、英文术语断行和中英混排需在正式模板中进一步核查。故**V2预览稿排版“部分修复/待模板适配”，非正式学位论文通过**。
- 用户本轮无需继续重训、不必修改任何E4 SVG/PDF，不建议继续盲目追求预览页数最少。下一优先级是取得学校正式硕士论文格式规范和模板（Word/LaTeX），据实际模板确定附录缩放/参考文献独立分页，随后编译验收，再开展文献事实审核、导师/Claude审查。

## 七、CellCharter专题V2 39页PDF正式归档（2026-11-23）

- **用户Windows真实提交/推送**：`bb730c2a60cd20ecb993da9f1406fc94d65aee43`（`main`），仅新增`experiments/cellcharter_dlpfc/preview_pdfs/cellcharter_study_full_preview_layout_v2_20261123.pdf`，不修改已有实验原件、TeX稿或E4图件。
- **助手独立核验**：GitHub连接检查commit只有这1个文件，远端`main` HEAD等于该commit；GitHub完整Git tree中PDF对象`blob d08116b02c6428b44c0ef29cab05490b0b3a248b`、大小`40556088`字节，与用户本轮上传的PDF实物计算出的Git blob SHA1及大小完全相同。该本地实物SHA256为`021a09d7a72d58b2e2ad97f41d2bcb82c5fbd7f5980e93f8284d973bb51eda87`，PDF 39页。哈希验证是Git对象ID与本地实物一致，不误称助手直接下载远端全部PDF再计算SHA256。
- **准确交付定位**：这是CellCharter空间聚类**研究专题完整初稿/可编译预览V2**，含正文+36张附录E4图和10条当前BibTeX引用；**不是整个硕士学位论文终稿**。V2实物排版剩余问题：第38页图40与参考文献同页，第39页仅余两条文献，附录小图A4可读性待正式模板核查；文献真实性/创新性/论文格式与导师/Claude审核尚未完成。
- **下一步**：获取学校最新版硕士论文写作规范/模板，以此整合全论文并修复第38–39页参考文献独立起页、附录尺寸和中英排版；保持原始科研结果和所有V1/V2不变，后续以新稿版本迭代。

## 八、新对话最重要提醒

1. 先看本快照、[交接](CURRENT_RESEARCH_HANDOFF.md)和最新日记；旧的超过15万字状态已移入历史快照，不要按早期TODO重新训练已完成实验。
2. E3b+E4的CRLF问题**已彻底修复并经远端对象核验**，无需再次运行原始上传/修复脚本。
3. GitHub E4 36份PDF已归档；V1与V2均经Windows实际完整编译，V2 PDF39页经助手实物审查修复V1孤行页与附录小节错位；仍有p38图40与文献混排、p39仅2条文献、附录图偏小，当前优先迁入学校正式学位模板，不再盲目压页数。
4. CellCharter仅为毕业论文中的一个研究专题，数值和局限必须以已有CSV/实际报告为准，不能从论文草稿反推原始实验。
5. 用户要求每做完一个文稿/科研日志即同步GitHub；仅对真实已完成状态标记PASS。
6. **写作必须具有学术叙事和贡献凝练**：先读 [ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md](ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md)，不可再写成实验流水账；审计信息留在内部，对外突出真实科学发现。
