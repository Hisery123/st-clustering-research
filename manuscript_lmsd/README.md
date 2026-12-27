# LMSD 论文目录

状态：中文完整初稿，作者信息待补。编译：`tectonic main.tex`。

图和表由 `scripts/` 从 `../experiments/count_first/results/` 生成，不手抄数字：`fig_pipeline.py`、`fig_accuracy.py`、`fig_results.py`（规模、消融、深度）、`make_tables.py`；`fig_maps.py` 还需要本机的标签文件和图谱数据。参考文献由 `scripts/fetch_refs.py` 按 DOI 取自 Crossref。STAHD、SCALE、MENDER、CoSMIM 目前只核对过摘要，投稿前应读全文。

## 主张与证据

| 论文中的说法 | 证据文件 | 结论强度 |
|---|---|---|
| 优于 jsPCA；不差于 RASP、SpatialLeiden | `final_mouse1_allen.tsv` | 预设门槛，2 只动物 16 张，描述性 |
| 大区精度低于 BANKSY | 同上 | 预设门槛未通过，写入摘要 |
| 157 万细胞 213 秒、4.9 GB，对手最多 26 万 | `timing_formal.tsv` | 单台电脑，约 10 GB 可用内存；对手联合分析各 1 次 |
| 资源不超过 BANKSY 的三分之一 | 同上 | 两者都完成的 3 张切片 |
| 地标图控制划分代价 | `head_scale_mouse3.tsv`、`head_ablation_mice23.tsv` | 规模对照各 1 次 |
| 精度主要来自平滑 | `lmsd_ablation_mice23.tsv` | 18 张 |

## 不能写的

精度领先；以更少资源达到与 BANKSY 相同的精度；“免训练多尺度”是首创；低深度是独有优势；自动选择区域数；统计显著；适用于 Visium。
