# EMVision / 电磁慧眼

二维电磁仿真、旋翼微多普勒和三维PO角序列的可复现数值项目。当前为**假设介质条件下的合成研究**，没有实测识别验证。

## 2026-08-28 至 2026-08-30 修订

已修正三角面片PO积分、标签相关噪声、分层划分及运行统计，并重算相关实验。
纯噪声负对照 32.4±2.2%；fp=9.5GHz独立测试的条件重训/固定模型为
95.1±1.8%/36.8±9.1%。高条件内准确率不能代替跨工况泛化。当前主稿 v9 已将三因素（信道、生成器、参数）2×2×2 全因子归因及交互审计列为主结果；论文仍为纯仿真。

2026-08-31 已补充固定预算资源分配诊断和第三生成器（独立分段积分代码路径）压力测试。两者均为合成协议内的补充证据，不改变主归因估计对象，也不构成独立全波或实测验证。当前统一测试为 92/92 通过。

CST单站外验和未收敛的深零点/微小净差结论已撤回。旧论文图、报告结论和PPT不能作为本版证据。

## 当前入口

- [论文初稿 v9](docs/论文初稿-EMVision-2026-08-24.md)
- [逐项修订与未完成的科研验证](docs/修订结果-2026-08-28.md)
- [技术报告](docs/技术报告/技术报告-EMVision.md)
- [证据链核对表](docs/证据链核对表.md)
- [当前论文图件](paper_figures/manifest.md)
- [测试记录](docs/validation/test_results.json)
- [复现环境与门禁运行手册](docs/复现环境与门禁运行手册-2026-08-30.md)
- [项目流程与复试问题详解（Markdown）](docs/项目流程与复试问题详解-2026-09-02.md)
- [项目流程与复试问题详解（Word）](docs/项目流程与复试问题详解-2026-09-02.docx)
- [复试深度问答与追问（Markdown）](docs/复试深度问答与追问-2026-09-02.md)
- [复试深度问答与追问（Word）](docs/复试深度问答与追问-2026-09-02.docx)
- [本科科研论文样稿（Word/PDF）](docs/undergrad_sample/旋翼微多普勒识别的域匹配路径敏感性.docx)
- [本科科研工作简介（Word/PDF）](docs/undergrad_sample/本科科研工作简介.pdf)
- [参考文献核验表](docs/undergrad_sample/参考文献核验表-2026-09-03.md)
- [固定预算资源分配结果](docs/研究推进-固定预算资源分配结果-2026-08-31.md)
- [第三生成器压力测试结果](docs/研究推进-第三生成器压力测试结果-2026-08-31.md)
- [创新补强证据汇总](docs/研究推进-创新补强证据汇总-2026-08-31.md)
- [论文创新补强插入稿](docs/论文修订-创新补强插入稿-2026-08-31.md)
- [双估计量结果](data/dual_estimand/results.json)
- [留一生成器结果](data/leave_one_generator/results.json)
- [信道算子拆分结果](docs/研究推进-信道算子拆分结果-2026-08-31.md)
- [配对消融结果](data/pairing_ablation/results.json)
- [特征族消融结果](data/feature_group_ablation/results.json)
- [SVM 全因子结果](data/svm_factorial/results.json)

## 运行

依赖见 requirements.txt。运行 python -B scripts/run_tests.py 执行全部测试；
python -B scripts/recompute_revision.py 重算本轮实验；
python -B scripts/revision_local_fdtd.py 补算局部数值敏感性；
python -B scripts/build_revision_figures.py 和 scripts/build_revision_documents.py 更新图文；
python -B tests/verify_claims.py 核对当前产物与来源。
python -B scripts/verify_new_experiments.py 核对新增资源分配与第三生成器结果。

CST旧入口只做证据审计；识别入口拒绝未经核验的观察角扫描。没有自动运行商业求解器。
每个结果的日志、种子数据和源码哈希位于 docs/validation/revision_20260828。
历史内容由Git基线6e68f2d保留；D盘是工作目录，不要把根目录所有文件加入Git。
