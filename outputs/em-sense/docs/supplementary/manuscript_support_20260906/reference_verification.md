# 参考文献逐条核验与待修字段（32 条）

## 状态说明

- `PRIMARY VERIFIED`：期刊/出版社/机构正式记录或论文正式全文直接支持主要字段。
- `LOCAL FULLTEXT VERIFIED`：本地论文全文首页直接支持题名、作者、学校或出版字段；尚未声称完成数据库双源核验。
- `MULTISOURCE VERIFIED`：两个可追溯元数据来源相互印证，但未直接取得出版社页面。
- `NEEDS FIX`：已经确认稿件字段存在实质错误。

`reference_candidates.json` 中的 Crossref 模糊检索结果只是候选；大量候选与题名无关，未被当成核验依据。

## 汇总

| 结论 | 数量 | 编号 |
|---|---:|---|
| PRIMARY VERIFIED | 11 | [1]、[16]–[22]、[28]、[30]、[31] |
| LOCAL FULLTEXT VERIFIED | 16 | [2]–[14]、[23]–[25] |
| MULTISOURCE VERIFIED | 4 | [26]、[27]、[29]、[32] |
| NEEDS FIX | 1 | [15] |

所有 32 条均找到了可追溯记录，但这不等于所有条目都已达到投稿格式：1 条有作者缩写错误，至少 11 条可补 DOI。

## 逐条核验表

| 编号 | 状态 | 核验结论/拟修字段 | 主要证据 |
|---:|---|---|---|
| [1] | PRIMARY VERIFIED | 作者、题名、2025, 41(5):949-957 一致；可补 DOI `10.12466/xhcl.2025.05.013` | 本地全文；[期刊 PDF 记录](https://www.sciengine.com/parse/pdf/1003-0530/4F083B4E8F344B9F8CE28E88D8DF0437.pdf) |
| [2] | LOCAL FULLTEXT VERIFIED | 黄勇、孙嗣良、张鑫鹏；题名、2011,30(1):35-37 一致 | `D:\FDTD\无人机动态RCS测量及数据统计分析-黄勇孙嗣良张鑫鹏(1).pdf` |
| [3] | LOCAL FULLTEXT VERIFIED | 王瑶瑶；哈尔滨工程大学；2016；题名一致 | 本地学位论文首页 |
| [4] | LOCAL FULLTEXT VERIFIED | 刘鲁涛、谢良正、莫禹涵；2025,47(2):202-211 一致；可补 DOI `10.11887/j.cn.202502019` | `D:\FDTD\旋翼无人机雷达回波特征分析与参数估计方法_刘鲁涛.pdf` |
| [5] | LOCAL FULLTEXT VERIFIED | 何佳婕；哈尔滨工业大学；2022；题名一致 | 本地学位论文首页 |
| [6] | LOCAL FULLTEXT VERIFIED | 姚璐、柴晓飞、任哲毅、左林虎；2026,55(2):22-28 一致；可补 DOI `10.19472/j.cnki.1008-8652.2026.02.004` | `D:\FDTD\基于多普勒调制的无人机目标识别_姚璐.pdf` |
| [7] | LOCAL FULLTEXT VERIFIED | 董畅；西安电子科技大学；2023；题名一致 | 本地学位论文首页 |
| [8] | LOCAL FULLTEXT VERIFIED | 曹伯威；西安电子科技大学；2023；题名一致 | 本地学位论文首页 |
| [9] | LOCAL FULLTEXT VERIFIED | 王召迎；西安电子科技大学；2023；题名一致 | 本地学位论文首页 |
| [10] | LOCAL FULLTEXT VERIFIED | 欧阳文冲；中国科学技术大学；2023；题名一致 | 本地学位论文首页 |
| [11] | LOCAL FULLTEXT VERIFIED | 陈婷；西安电子科技大学；2025；题名一致 | 本地学位论文首页 |
| [12] | LOCAL FULLTEXT VERIFIED | 董行；西安电子科技大学；2025；题名一致 | 本地学位论文首页 |
| [13] | LOCAL FULLTEXT VERIFIED | 张艳艳；西安电子科技大学；2019；题名一致 | 本地学位论文首页 |
| [14] | LOCAL FULLTEXT VERIFIED | 李岳锋、杨青真、高翔等；2013,34(5):577-582 一致 | 本地期刊全文首页 |
| [15] | **NEEDS FIX** | 当前 `QIAN B, XIA Z` 错。应为 `QIAN J W, XIA M Y`；可补 DOI `10.1109/COMPEM.2015.7052626` | [Wiley 引文记录](https://onlinelibrary.wiley.com/doi/10.1155/2018/5478580)；馆藏会议记录 |
| [16] | PRIMARY VERIFIED | 作者、题名、2020,12(17):2740 一致；可补 DOI `10.3390/rs12172740` | [Remote Sensing 官方页](https://www.mdpi.com/2072-4292/12/17/2740) |
| [17] | PRIMARY VERIFIED | 四位作者、2020,31(5):884-889 一致；可补 DOI `10.23919/JSEE.2020.000062` | [JSEE 官方页](https://www.jseepub.com/CN/10.23919/JSEE.2020.000062) |
| [18] | PRIMARY VERIFIED | 题名、作者组、期刊与 2026 一致；可补 DOI `10.1109/TRS.2026.3698253`；当前为 accepted/in press 记录，投稿前复查卷期页 | [RTU 机构记录](https://research.rtu.lv/lv/publications/artificial-micro-doppler-flashes-for-aerial-vehicle-identificatio/) |
| [19] | PRIMARY VERIFIED | 2026,172:111682 一致；可补 DOI `10.1016/j.ast.2026.111682`；完整作者含 Peter Knott | [DLR 机构记录](https://elib.dlr.de/215842/) |
| [20] | PRIMARY VERIFIED | 作者组、2022,24(3):035002 一致；可补 DOI `10.1088/2058-6272/ac1d98` | [Plasma Science and Technology 官方页](https://pst.hfcas.ac.cn/article/cstr/32219.14.2058-6272/ac1d98) |
| [21] | PRIMARY VERIFIED | 2026,28(5):055301 一致；作者应展开为 Xuyang Chen、Peng Zhao、Xingang Feng、Fangfang Shen、Bowen Bai；DOI `10.1088/2058-6272/ae5b51` | [Plasma Science and Technology 官方页](https://pst.hfcas.ac.cn/en/article/doi/10.1088/2058-6272/ae5b51) |
| [22] | PRIMARY VERIFIED | 2025,46(22):331613 一致；完整作者六人；可补 DOI `10.7527/S1000-6893.2025.331613` | 本地全文；[航空学报卷期页](https://hkxb.buaa.edu.cn/CN/volumn/volumn_1630.shtml) |
| [23] | LOCAL FULLTEXT VERIFIED | 网络首发日期 2026-04-27 一致；必须补 DOI `10.16180/j.cnki.issn1007-7820.2028.01.005`；DOI 中 2028 是未来编排号，不应擅改成 2026 | 本地网络首发 PDF |
| [24] | LOCAL FULLTEXT VERIFIED | 网络首发日期 2026-07-21 一致；可补 DOI `10.16592/j.cnki.1004-7859.2026234` | 本地网络首发 PDF |
| [25] | LOCAL FULLTEXT VERIFIED | 作者、题名、2022 年第十七届全国电波传播年会一致；当前未取得正式页码，不能编造 | 本地会议全文首页 |
| [26] | MULTISOURCE VERIFIED | 2019,16(3):392-396 与六位作者一致；可补 DOI `10.1109/LGRS.2018.2873776`；删除末尾重复句点 | [CiNii 元数据](https://cir.nii.ac.jp/crid/1360013338048150784) |
| [27] | MULTISOURCE VERIFIED | 四位作者、2020,17(1):62-66 一致；可补 DOI `10.1109/LGRS.2019.2917301` | [DBLP 记录](https://dblp.dagstuhl.de/rec/journals/lgrs/DuJSD20.html) |
| [28] | PRIMARY VERIFIED | 作者、会议、页码 1-8、文章号 9626930 一致 | [TU Delft 机构记录](https://research.tudelft.nl/en/publications/domain-adaptation-for-target-classification-using-micro-doppler-s/) |
| [29] | MULTISOURCE VERIFIED | 四位作者、2025,14(5):875 一致；可补 DOI `10.3390/electronics14050875` | [MDPI 文章页](https://www.mdpi.com/2079-9292/14/5/875) |
| [30] | PRIMARY VERIFIED | 四位作者、ICML 2023、PMLR 202:41550-41578 一致 | [PMLR 官方页](https://proceedings.mlr.press/v202/zhang23ai.html) |
| [31] | PRIMARY VERIFIED | 两位作者、2010,11:1833-1863 一致 | [JMLR 官方页](https://www.jmlr.org/beta/papers/v11/ojala10a.html) |
| [32] | MULTISOURCE VERIFIED | 三位作者、2020,56(4):3197-3213 一致；可补 DOI `10.1109/TAES.2020.2969579` | 作者机构公开全文；[arXiv 记录](https://arxiv.org/abs/2001.08582) |

## 后续修改 Word 时的最小修正清单

1. [15] 将 `QIAN B, XIA Z` 改为 `QIAN J W, XIA M Y`，这是实质错误。
2. [26] 删除条目末尾重复句点。
3. 为 [1]、[4]、[6]、[15]–[24]、[26]、[27]、[29]、[32] 中已核实的条目补 DOI；是否全部展示 DOI 需服从目标期刊格式，但底稿应保存 DOI。
4. [18] 投稿当天复查是否已分配卷、期、页码/文章号。
5. [21] 不宜只保留 `CHEN X, et al.` 而完全丢失作者信息；底稿应保存完整五位作者，排版时再按期刊规则缩写。
6. [23] 保留 2026 网络首发年份与 DOI 中的 `2028.01.005`，二者含义不同，并非卷年冲突。

## 引用语义限制

- [30] 提供分布偏移性能归因和 Shapley 方法背景，但其论文使用分布和重要性加权；本项目采用全因子重训练角点，两者不能写成同一算法。
- [31] 讨论基于置换的 p 值和零分布。当前项目的标签打乱负对照若只运行有限固定实例，就只能称“标签置乱负对照”，不能声称已经完成正式置换检验及 p 值推断。
- [7]–[16]、[18]–[25] 横跨传播、散射、时变信道和实验工作，后续应将一大串引用拆到各自主张后。

