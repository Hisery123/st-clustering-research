# 2026-12-18 SACCELERATOR CellCharter 续研（准备阶段）

- 继承原框架 commit `559325a4b5335a7c2d08a52f50109717aa2379cb`；D盘代码经忽略filemode的Git状态确认无修改。
- 用户WSL Snakemake 9.24.0：官方数据下载与QC各2/2任务成功，osmfish_Ssp单样本，参考类别数12（Oracle-K，开发性冒烟）。数据在 D:/paper/SACCELERATOR_data/pilot_v1。
- 原官方CellCharter 0.2.0环境首次pip安装失败（openpyxl），官方PyPI重试pip等待36分钟后由用户中断，未训练模型。用户Windows现有Python实际导入CellCharter 0.3.2、scVI 0.20.3，CUDA True。
- 新增WSL调用Windows Python的最小适配器，不修改官方Snakefile或方法源码；使用官方默认参数，输出目录 config_default_win032 与原版分开。版本不同，称为适配基线；不能声称原0.2.0复现。Linux Snakemake可能不能计量Windows子进程内存，效率暂不比较；运行时间可作为任务日志。
- **尚未实际运行适配器或新模型。** 当前实验仅为基线冒烟，不是改进结果。旧DLPFC和Wu队列均已见；osmFISH先作开发样本，正式验证另选未见数据。
- 下一步：从Windows同步本仓库；在WSL使适配脚本可执行，并使用原官方03_methods.smk、显式单目标、`--configfile`选择本目录的pilot_config.yaml，不开启 --use-conda（已有Windows环境）。随后用官方04_metrics.smk和独立ARI环境进行评价。若原脚本API与0.3.2有实际冲突，再根据真实错误最小兼容，不盲目增模块。
- 数据、基线、模型候选和统一评价保留在SACCELERATOR流程；旧毕业论文与PR-NNLS不变。
