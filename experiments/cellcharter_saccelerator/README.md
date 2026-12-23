# 2026-12-18 SACCELERATOR CellCharter 续研（准备阶段）

- 继承原框架 commit `559325a4b5335a7c2d08a52f50109717aa2379cb`；D盘代码经忽略filemode的Git状态确认无修改。
- 用户WSL Snakemake 9.24.0：官方数据下载与QC各2/2任务成功，osmfish_Ssp单样本，参考类别数12（Oracle-K，开发性冒烟）。数据在 D:/paper/SACCELERATOR_data/pilot_v1。
- 原官方CellCharter 0.2.0环境首次pip安装失败（openpyxl），官方PyPI重试pip等待36分钟后由用户中断，未训练模型。用户Windows现有Python实际导入CellCharter 0.3.2、scVI 0.20.3，CUDA True。
- 新增WSL调用Windows Python的最小适配器，不修改官方Snakefile或方法源码；使用官方默认参数，输出目录 config_default_win032 与原版分开。版本不同，称为适配基线；不能声称原0.2.0复现。Linux Snakemake可能不能计量Windows子进程内存，效率暂不比较；运行时间可作为任务日志。
- **尚未实际运行适配器或新模型。** 当前实验仅为基线冒烟，不是改进结果。旧DLPFC和Wu队列均已见；osmFISH先作开发样本，正式验证另选未见数据。
- 下一步：从Windows同步本仓库；在WSL使适配脚本可执行，并使用原官方03_methods.smk、显式单目标、`--configfile`选择本目录的pilot_config.yaml，不开启 --use-conda（已有Windows环境）。随后用官方04_metrics.smk和独立ARI环境进行评价。若原脚本API与0.3.2有实际冲突，再根据真实错误最小兼容，不盲目增模块。
- 数据、基线、模型候选和统一评价保留在SACCELERATOR流程；旧毕业论文与PR-NNLS不变。

## 2026-12-18：Nextflow迁移（尚无训练结果）
用户已回传 git pull --ff-only 快进至 fffc0f8，前三个文件已到Windows。用户明确要求沿用第四篇Nextflow+Docker体系；保留SACCELERATOR官方数据、方法、配置、评价。新增 pilot.nf，按官方03_methods.smk与CellCharter_optargs.json传入QC counts/features/coordinates/observations，从experiment.json取technology，官方seed 2023、Oracle-K=12、同一config_default.json，独立发布目录 config_default_win032_nf/cluster_12。osmfish_Ssp属于官方可下载数据，但在excute_config.yaml列为Not used in this project，故仅作开发冒烟，不声称原论文正式基准复现。原下载和QC不重跑；先复用Windows环境，基线与官方评价跑通后再冻结统一容器环境。Nextflow迁移脚本已提交 ec06d6e1542434843f3953d2f0f2403c4b201a0c，尚未在用户电脑执行或同步。工作目录应落在/mnt/d，以便Windows进程访问。原Snakemake适配文件和旧稿均保留。下一步同步新提交，再以Nextflow 24.10.9执行一个样本，输出trace/report/timeline；失败按实际日志修复。

## 2026-12-18：首次Nextflow冒烟与最小兼容修复
用户真实运行cellcharter_01，Nextflow hash ec/0232c1，GPU RTX 4070 Laptop used: True。scVI/聚合/GMM fit已到达后续标签predict调用（末尾GMM epoch 109）；预测抛出 AttributeError: 'IndexBatchSamplerWrapper' object has no attribute '_batch_sampler'，任务exit 1；没有可用于评价的成功预测，不记为COMPLETED。原失败work dir保留。用户只读诊断实际确认 CellCharter 0.3.2、TorchGMM 0.1.2、pytorch-lightning 1.9.5、torch 2.1.2+cu121；TorchGMM DataLoader读取wrapper._batch_sampler，已安装PL类实际持有wrapper._sampler。适配器更新commit 49eedf642cc2d789e200d8b2e888ed6eccde535b：仅为确切版本对，在Windows子进程内把缺失属性映射到同一_sampler对象，再runpy执行原官方源码；不改site-packages、上游源码或参数。补丁尚未实测，不能声明修复成功。下一步同步再以新运行目录cellcharter_02复跑原单样本，保留失败trace和旧work目录；成功后进行官方评价。

## 2026-12-18 21:57：基线首个Nextflow任务成功
用户回报cellcharter_02/adoring_mclean，task hash 8f/a081dc，1 of 1成功，Completed at 18-Dec-2026 21:57:30，workflow Duration 2m31s，CPU hours 0.2，Succeeded 1。版本适配的模型流程达到声明的两个输出；未独立读到本地domains.tsv/embedding.tsv内容，未取得ARI，不能声称精度改善、官方原版复现或新方法成立。2m31s为工作流总时长，非纯训练耗时。新增evaluation-only evaluate.nf（commit b763716bd9d28758a862ab811b1faa0d6917b30c），复用固定版本官方metric/ARI/ARI.py及labels.tsv和现有预测，不触发训练；沿用Windows解释器而非官方ARI conda版本，输出至预测目录ARI/results.txt。下一步同步新脚本并运行官方ARI，核对预测和真值覆盖；冻结开发协议后才开展候选改进。该评价脚本尚未运行。

## 2026-12-18：官方ARI首次评价失败及格式适配
用户eval_01 task 86/5196e6 exit 1，仅因官方ARI.py读取真实标签列label失败；用户Get-Content实际确认labels.tsv首行为Region，样例为Layer 6、Internal Capsule Caudoputamen、Layer 4。该列为明确的解剖区域标注而非按得分挑选。新增prepare_ari_labels.py及evaluate.nf更新（7ce83c7d5c0df95ef9934f6cc9a8365959803a34），在工作目录生成独立labels_ari.tsv，仅从Region表头映射为label，保留原ID和标注，记录pred/truth/common及类别数，官方ARI公式和源码不变。原数据、预测及失败日志不修改。尚未重跑评价，无ARI数值。下一步同步并在eval_02评价既有预测，若失败只依据实际日志处理。

## 2026-12-18：开发基线ARI首次成功
用户回报eval_02/angry_tuckerman，Nextflow task 02/54c4ec，1 of 1成功；Official ARI=5.09766e-01（0.509766）。匹配覆盖：n_truth=6471，n_pred=n_common=4839，n_truth_not_predicted=1632，n_pred_without_truth=0，truth_classes_common=11，pred_classes_common=12。覆盖率4839/6471≈74.78%，所有预测均匹配参考；未独立读到用户本地完整输出，已按终端记录归档至baseline_osmfish_20261218.tsv（e8194d85f1ed5ef92f54d96472e1592f5af2bc69）。官方交集协议保留，不把未评价细胞视为正确；1632未预测的原因待对照QC observations，K=12是开发阶段来自样本元数据的Oracle-K，交集实际上有11个参考类别，后续比较统一K/数据，不事后改基线以抬高ARI。下一步仅核对QC与各参考区域覆盖，再定向分析基线错误，冻结候选和独立验证计划。非独立测试，非新算法成果。Windows版本适配及临时兼容别名见上文。

## 2026-12-18：覆盖核对与K=11开发协议
用户实际核对QC 6430行，4839预测ID全部在QC。6471参考中1632为Excluded且预测0，其余11个解剖区域逐类覆盖100%（4839/4839）；详见osmfish_coverage_by_region_20261218.tsv，commit 960e535c7f15085bd8f0ef2bf2a0192a617fbbfb。此前74.78%是以含Excluded的全表计算，不是有效注释细胞覆盖不足。不能仅据此判定每项QC过滤的具体内部机制。原K=12适配结果ARI 0.509766保留为冒烟记录；有效域数为11，拟从现在固定K=11（Oracle-K，依据非Excluded参考类数而非ARI成绩）作为本数据开发对照，所有候选相同K、细胞及官方评价；原K=12结果不删除，不选择较优分数充当基线。下一步用现有pilot.nf的--k 11及独立输出cluster_11运行原方法，再评价并诊断；未运行新的K=11实验。其他数据和独立验证协议另行冻结。

## 2026-12-18 22:37：固定K=11基线完成
用户真实报告cellcharter_k11_01 task f9/86c398 1/1，完成22:37:58，工作流2m48s，CPU hours 0.2；评价task 84/45aa06 1/1，ARI=0.451627；6471参考，4839预测且全部匹配，1632为Excluded（上一项覆盖核对），参考/预测均11类。相对K=12冒烟ARI 0.509766，绝对下降0.058139；保留两项真实结果，开发比较预先固定K=11，不按结果改回K=12。样本单次seed2023，仅开发基线，不作显著性或泛化断言。新增结果已归档baseline_osmfish_20261218.tsv（93d23b389f0aa97c45a1e6e15d8f8bbf36007f07）。下一步用现有预测与参考标注生成区域×聚类交叉计数，观察混合/拆分模式；这只是开发诊断，不把参考标签接入候选训练。以明确缺陷及相关成熟方法设计小预算候选，后续独立验证。

## 2026-12-18：开发错误诊断，空间连通性拆分假设不成立
K11真实交叉计数已归档osmfish_k11_region_cluster_counts.tsv（a9e2a7303b66e7690cc1767492714009af068f0e）。Cluster0包含Internal Capsule Caudoputamen 106、Ventricle 120、White matter 329（555合计）；Layer4最大预测簇367/1002。用户基于预测ID的QC坐标、官方Squidpy Delaunay及cc.gr.remove_long_links（重构图，非直接读取训练图）实际执行连通性分析：Cluster0三个连通分量，主分量553细胞（106内囊尾壳核、120脑室、327白质），另两个白质单细胞分量。故单纯按空间连通分量拆分无法解决此主要合并，不宣称空间分离机制已得到支持。转向低成本诊断最后的full-covariance GMM：官方固定covariance_regularization=1e-6；拟以既有embedding及预测硬簇估计经验协方差的特征值和条件数，仅诊断、并非已拟合GMM的真实软协方差。若出现可用信号，再对比固定与自适应正则的同求解器候选；未运行新的模型，正则化本身不是原创概念。保留负结果，不重训scVI或重复旧尺度搜索。

## 2026-12-18：GMM协方差诊断与三版本候选小试
用户在4839×40冻结embedding上按K11预测硬簇计算经验协方差（不是模型内部真实软协方差）。终端结果 cluster:n,min_eig,max_eig,regularized_condition（四舍五入）: 0:555,0.006552,3.430670,523.4914; 1:477,0,1.225185,1225186; 2:373,0.005855,0.888130,151.668; 3:599,0.008427,1.364216,161.8686; 4:320,0.014302,2.732602,191.0553; 5:528,0.011267,2.414675,214.2873; 6:314,0.006836,1.074988,157.2225; 7:144,0.005506,3.315659,602.0851; 8:336,0.007493,2.716028,362.4129; 9:413,0.007113,1.197606,168.3373; 10:780,0.012247,1.474031,120.3528。簇1近奇异而其余硬簇条件数约120–602，提示值得检验的稳定性问题，不能断言是错误合并的原因。
候选：同一scikit-learn full-GMM求解器、冻结原始embedding、kmeans初始化(n_init=1)、seed2023、tol1e-3、max_iter200、单线程，三个预设变体 fixed_1e-6、fixed_1e-3、adaptive_cap1000。后者每次初始化及M步在基础1e-6正则后计算额外ridge=max(0,(lambda_max-1000*lambda_min)/999)，加到对角线，限制条件数≤1000。阈值1000仅开发性选择（保留其余已观察硬簇的条件范围），固定1e-3为数量级对照。这个启发式正则更新不声称为精确约束最大似然EM或新统计原理；参考Won et al. JRSS B (2013) DOI 10.1111/j.1467-9868.2012.01049.x。开发阶段信号门槛：自适应需较同求解器fixed_1e-6至少改善ARI 0.02、达到收敛且不得比fixed_1e-3低；若简单固定正则已足够或三者无实际信号，则不把自适应包装为方法贡献。正式是否继续须结合质量及独立验证，不用osmFISH宣称泛化。原TorchGMM基线0.451627另列，不能把更换后端的收益冒充正则贡献。独立fit不接收真值；score进程调用官方ARI。
新增gmm_ridge_pilot.py(98d70077a2156d28a4d537699cf138335a3b2b96)与gmm_ridge_pilot.nf(97a43b739f982195f71f5483fed68e43607b8386)，未在用户电脑运行。助手在云端sklearn 1.8.0用300×4人工共线特征单独实测同一子类核心逻辑：普通GMM条件数约182万与237万，自适应均1000，该测试仅是实现检查，不是科研数据效果。下一步同步后运行三个fit+三个score，保留所有结果与收敛信息。

## 2026-12-18：三版本GMM小试真实结果
用户Nextflow报告fitGMM 3/3、scoreGMM 3/3成功，ARI fixed_1e-6=0.481379、fixed_1e-3=0.478636、adaptive_cap1000=0.483294。同求解器自适应相对普通绝对+0.001915，相对强固定+0.004658；未达到预设+0.02开发门槛。相对原TorchGMM 0.451627的+0.031667包含求解器变化，不能归因于自适应。控制台并行输出造成后两组覆盖行交错，需读各自真实coverage.tsv；fit_summary.tsv的收敛、迭代与条件数未提供，不得假称已核实。已归档gmm_ridge_pilot_results_20261218.tsv（88ae2e62b7f539ee3d38dc2097f879f7f8be4311）；下一步只读三组fit_summary.tsv与coverage.tsv，完成本轮诊断。如果数值稳定有改善也不把微小开发ARI提升作为准确性主张，不盲目搜索cap；按预定门槛结束精度主线并考虑其他证据明确的低成本方向。

## 2026-12-18：邻域全零结构性线索
三组ridge fit均收敛、全部4839有效细胞匹配，adaptive/fixed_1e-3/fixed_1e-6最大条件数分别1000.0000000000016/1223.616182720382/1222617.182720382，单次fit+predict秒数2.8491749/1.3552008/2.198798，迭代53/24/44，sklearn1.7.2。已更新结果表1ab2cad073278d5d00ac1ef6e993d75152c31118；预设精度门槛未达到，结束ridge候选，不搜索cap。用户随后在k11原始4839×40 embedding按四个10维块计算全零数：所有self块非零，cluster1的477/477个细胞hop1、hop2、hop3均为全零；其他10个聚类在每个块的全零数均为0。因此原始cluster1与三个尺度全零模式完全重合（477/4839=9.86%），支持优先检查缺失空间上下文这一数据表征问题，而非继续调整协方差。尚不能仅凭全零断言节点确实无邻居或造成因果错误；下一步重构原官方图、核对零度节点与全零模式，并查看最近有效节点的空间距离，决定是否尝试缺失上下文感知的最小修复。未来候选只用特征、坐标、图，不用参考标签训练；简单自身替代需要作为对照，保持K11/固定embedding/匹配求解器/官方评价。暂未定义或实测原创算法。

## 2026-12-18：邻域缺失与图孤立完全对应
用户重构官方Squidpy Delaunay+cc.gr.remove_long_links，在同一4839个预测ID上核对：ZeroContext=False/Isolated=False 4362，交叉项均0，ZeroContext=True/Isolated=True 477。这477个细胞与最近非孤立节点的距离分位数[0,25,50,75,95,100]为[0,0,0,0,0,3011.05022038]（坐标单位未核实），说明绝大多数可能共享完全相同坐标，不能按真正远离邻居解释。独立复核坐标列、精确重复位置与数量后再判断Delaunay省略重合节点的可能机制，不把推断当作已证实。拟采用仅针对缺失上下文的保守补偿，比较原始零填充、自身特征替代、同坐标有效节点上下文共享/无可用锚点时自身替代；不使用任何参考标注生成特征，不改变有效非孤立细胞。待确定实际坐标来源与重复分布后冻结候选。未训练新方法。

## 2026-12-18：重复坐标证据与缺失上下文补偿小试
用户确认qc/coordinates.tsv两列X,Y；4839预测ID有4363唯一坐标、476重复坐标组（由行数与组数可知均为两细胞），476个孤立细胞与有效节点共享精确坐标，剩余1个孤立无同坐标有效节点。结合上一项图重构，支持Delaunay省略重合点假设（SciPy官方教程https://scipy.github.io/devdocs/tutorial/spatial.html#coplanar-points 有重复点未纳入三角剖分例子）；尚未验证raw数据生成或Delaunay.coplanar逐点对应，不声称缺陷普遍存在。保守候选只处理三个邻域块全零的观测；自身10维保持，其他正常细胞40维保持，不修改参考标签和图，不读取真值/原有预测。三个预设变体：zero_control原始特征、self_fallback用自身10维重复填补三个缺失块、coordinate_share对同坐标完整上下文锚点的三个尺度取均值，没有锚点才self_fallback；不跨远距离连接。所有变体用同一序列化及既有gmm_ridge_pilot.py fixed_1e-6求解器/K11/seed2023/n_init1/tol1e-3/max_iter200，然后独立调用官方ARI。零控制重跑仅验证序列化/匹配对照，非重新训练scVI。开发信号门槛：coordinate_share比zero_control至少+0.02 ARI，且比self_fallback至少+0.01，同时记录收敛/全覆盖/只改缺失行；若简单自身替代已足够或无实际收益，不把共享机制包装为贡献。若有效再检查缺失/非缺失细胞的评价、重复坐标来源和独立样本/其他图修复对照（去重图、QJ等）及最近邻文献，不能只在重复坐标特有的开发样本声称普适。新增complete_context_pilot.py(c33451d0d3041c68b20b73960c7262ab4e98d5fc)与context_pilot.nf(630f74e626164e03ef144ec1410e95f0b2bfb3f6)；云端4细胞合成数据通过自特征不变、正常行不变、同坐标共享和无锚点回退的检查，仅实现验证，未实测用户数据。下一步同步再运行三个fit+三个score，全部保留，不重复训练或调参。

## 2026-12-19 收工：缺失上下文补偿小试已完成
用户真实报告context_01 fitContext 3/3、scoreContext 3/3成功（task显示e1/49c270、8e/eb769c）。随后逐个读取context_summary、fit_summary及coverage，三组均成功收敛、K11、匹配4839/4839有效参考细胞；6471原始参考中1632为Excluded。完整指标已归档[context_pilot_results_20261219.tsv](context_pilot_results_20261219.tsv)，commit e8ea967fa64c055ca7b0fdbf533c20bb21c1067e（用户于本轮明确同意存档）。
zero_control ARI0.481379、条件数1222617.182720382、44迭代，剩余477全零；self_fallback ARI0.512501、条件数4890465.733910839、30迭代，477自身回退；coordinate_share ARI0.504364、条件数745.5418440487356、37迭代，476共享+1自身回退。两种补偿均无全零上下文，全部11个预测类。相对zero_control自身回退+0.031122、同坐标共享+0.022985；后者未超过简单自身对照，故不满足预设共享候选准确性门槛，不能称为已证实的新方法。自身回退具开发精度信号但条件数更高；共享具条件数优势但三组均收敛，单次耗时不能证明效率/实际失败率优势。停止ridge候选及纯连通性拆分路线，不反复搜索cap。所有局部预测均为已见osmFISH单样本，seed2023，不推断显著性/泛化/论文能发表。
**唯一恢复动作：** 不重新训练、不重新下载，用现有三个预测对原始embedding的缺失掩码（477孤立与4362正常）计算分组ARI，分析提升主要发生在何处；该诊断尚未执行。之后再固定候选与公平独立验证方案：核对重复坐标的数据来源，寻找独立真实数据有/无缺失上下文，对照简单补偿与规范处理重复点的建图方法，核对最近邻文献，才决定是否尝试融合机制或正式验证；不把单样本信号包装成已成立创新。用户本轮决定收工，下次从上述一步恢复，既有所有失败与成功文件保留，不重跑旧实验。Docker统一镜像仍待实际部署验证；当前Nextflow+Windows版本适配环境已运行有效，官方原版版本和效率不可混称。

### 收工前追加完成：分组ARI（取代上一段的未执行诊断）
用户实际执行分组诊断，477孤立细胞/4362正常细胞：zero_control全体0.481379、孤立0、正常0.570912；self_fallback全体0.512501、孤立0、正常0.604486；coordinate_share全体0.504364、孤立0.584997、正常0.498319。分组统计为开发性事后分析，数据不独立；三组从同一输入掩码划分，不按预测结果划分。已更新完整结果表commit 9ad1405e56e5d1c6e28517d93534399157b27559。自身替代虽提高全局ARI，但并未分辨孤立细胞；同坐标共享才产生孤立子群ARI信号，代价是正常群体ARI较zero_control下降0.072593。这改变候选方向：不是选全局分数最高的简单填补，也不是掩盖共享的正常细胞损失，而是考虑两阶段、缺失感知的聚类推断：仅用具有有效上下文的4362细胞拟合固定K11 GMM，固定其模型与标签，再分别用自身、同坐标上下文或简单同坐标锚点标签转移预测477细胞，比较同一正常细胞训练方案、相同初始条件及官方全局/预设分组ARI；需保留正常-only对照与原zero_control，并核对最近邻前作和独立验证可行性。**这仅是设计提案，尚未编写/执行。** 下次唯一优先事项是冻结并实现该低成本匹配对照实验，保留本日结果，不再重复分组ARI。原论文、旧历史实验不变。

## 2026-12-19 两阶段候选小试（准备，非实验结果）
沿收工检查点继续，已有4839×40特征、477全零上下文及4362正常，不重新下载、不训练scVI、不重复既有ARI。候选仅用正常细胞拟合一次同设置sklearn full GMM（K11, seed2023, n_init1, tol1e-3, max_iter200, reg_covar1e-6），固定模型与正常标签；四种孤立推断：zero_predict不补偿、self_predict自身替代、coordinate_predict同坐标完整上下文共享后模型预测、anchor_transfer直接转移同坐标已预测锚点的多数标签（无锚点时自身替代后模型预测）。严格分离fit/score，训练不读参考或原有预测，部分缺失不是本次既定数据情形，若存在则停止记录。以官方全体ARI及冻结掩码分组ARI评价，四组正常标签必须逐ID完全一致；并看全部ID覆盖、收敛、有效类数。开发性双目标信号：正常ARI≥0.560912（旧零对照0.570912减0.01护栏），孤立ARI≥0.55（接近既有同坐标共享0.584997），全体ARI≥0.501379（旧零对照0.481379+0.02）。同时比较既有全体最高自身回退0.512501，不能假装超越；若简单锚点转移足够，则不把复杂共享包装为独立贡献。此为开发筛选非统计检验；只按这些指标记录，后续需最近邻文献/独立真实数据。新增two_stage_context_pilot.py aef98d95c5972cec433070cb5319301e4ce11090、score_two_stage_pilot.py 43c1cf500c9ab78a101d2c253048e4f590b039b1、two_stage_context_pilot.nf 1fb4933675cbd0eda9d24bb9d033fad61e1b5c7f；合成120×8数据(114正常、6缺失、5锚点、1回退)在助手云端sklearn1.8.0用真实脚本通过全流程，四组正常标签一致、全部ID覆盖、官方ARI一致，非真实数据性能验证。Nextflow新脚本与用户Windows sklearn1.7.2尚未运行。下一步同步再运行两任务fit+score，打印统一run_summary.txt避免控制台交错。无需其他训练。


## 2026-12-19 最新：两阶段候选已实测结案，重复坐标分支停止
见 [RESEARCH_PIVOT_20261219.md](RESEARCH_PIVOT_20261219.md) 与 [two_stage_context_results_20261219.tsv](two_stage_context_results_20261219.tsv)。fit/score各1/1成功，4组完整覆盖4839有效细胞；正常组ARI均0.500713，未达预设0.560912，简单标签迁移与复杂补全全体/孤立ARI完全相同（0.508069/0.599642），因此STOP该候选。用户后续QC诊断476组同坐标计数全部两两相同，提示重复记录，来源尚待核对。用户已发信请教CellCharter作者，尚无回复。下一步由Claude结合已有实验、论文与公开源码提出新的候选机制；不重复已完成实验。旧段落的“尚未运行”仅为历史准备记录，由此更新。


## 2026-12-20：Claude创新调研与EAA-1方案（尚未运行）
详见 [INNOVATION_PROPOSAL_20261220.md](INNOVATION_PROPOSAL_20261220.md)。新增 edge_aware_aggregation_pilot.py、score_edge_aware_pilot.py、edge_aware_pilot.nf；仅合成数据代码检查，无用户数据结果。

## 2026-12-24：EAA 停止，PWA-1 就绪（尚未运行）
见 [INNOVATION_PROPOSAL_20261224.md](INNOVATION_PROPOSAL_20261224.md)。
