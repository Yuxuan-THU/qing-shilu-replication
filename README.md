# 晚清央地信息沟通（1840—1911）：数据与分析复现包

对应研究：**《信息加速、权力回流与治理失能：基于晚清央地文书沟通的实证研究》**（孟天广、苏宇轩）。
随包 HTML 分析报告沿用早期工作标题“信息能力不等于国家能力”，不是论文最新排版稿。

复现范围：本包从已整理、已编码的条目级数据出发复现统计分析、图表和 HTML 报告；
不包含从原始年度文本重建条目、完成大语言模型辅助编码的完整上游流程。
本次发布未重新运行全套分析，因此不构成对完整复现成功的独立验证。

本目录包含分析报告、条目级数据集与全部复现代码。报告的全部图表与正文数字都可以用
`python run_all.py` 从 `data/` 重新计算得到。

- 报告：`report.html`（单文件，图片内嵌，双击即可打开）
- 数据：`data/`
- 代码：`code/`
- 变量释义：`docs/codebook.md`
- 数据来源与处理：`docs/sources.md`

---

## 1. 快速开始

```bash
pip install -r requirements.txt
python run_all.py            # 在开发机上约 2—3 分钟
```

运行结束后：

| 产物 | 位置 |
| --- | --- |
| 报告（单文件 HTML） | `report.html` |
| 图 1—8 | `output/figures/fig*.png` |
| 表 1—11、附表 1—2 | `output/tables/tab*.html`、`tab*.csv` |
| 回归系数与描述统计（供核对正文数字） | `output/results/res_*.json` |
| 中间数据 | `work/` |

只运行其中几步：`python run_all.py 10 11`（编号以文件名前缀匹配，须保证其依赖的
`work/` 文件已生成）。

环境：Python 3.10+（开发环境为 3.13），依赖见 `requirements.txt`：pandas、numpy、
pyfixest、matplotlib、geopandas、shapely、networkx、lunar-python。
图形使用 Noto Serif SC / 宋体渲染；缺字体不影响数值结果。

## 2. 目录结构

```
qing-shilu-replication/
├─ report.html                    报告（由 18_report.py 生成，勿直接编辑）
├─ run_all.py                     按顺序运行全部脚本
├─ requirements.txt
├─ data/
│  ├─ entries_qing_shilu_1840_1911.csv.gz   条目级数据集（118,756 条 × 61 列）
│  ├─ officials_tenure.csv                  督抚、将军任期表（693 个任期区段）
│  ├─ investigation_cases.csv               参劾—查办—覆奏案件表（694 件）
│  ├─ province_capitals.csv                 22 省区督抚驻地与电报通达年份
│  └─ external/                             外部数据（驿路、PDSI、省界、口岸、电报线）
├─ code/                          14 个脚本，编号即运行顺序
├─ docs/
│  ├─ codebook.md                 变量释义
│  └─ sources.md                  数据来源与处理说明
├─ work/                          中间数据（可删，重新运行即重建）
└─ output/
   ├─ figures/  tables/  results/
```

## 3. 脚本与产物

依赖关系：`01 → 04`、`02 → 04`、`03 → 04`、`04 → 05`、`04/05 → 10…17 → 18`。

| 脚本 | 作用 | 主要产物 | 报告位置 |
| --- | --- | --- | --- |
| `01_province_geography.py` | 用清代驿路图层建网络，求北京至各督抚驻地最短路径；整理电报通达、开埠年份 | `work/province_static.csv` | 第一节、图 2 |
| `02_climate_pdsi.py` | MADA 夏季 PDSI 格点按 1911 年省界取均值 | `work/pdsi_province_year.csv` | 第一、六节 |
| `03_information_lag.py` | 由文内日期与日干支换算公历，计算“事件日至上谕日”的时滞 | `work/information_lag.csv` | 第二、五节 |
| `04_analysis_sample.py` | 合并时滞与省级变量，生成条目级分析样本 | `work/entries_analytic.pkl` | 全篇 |
| `05_province_year_panel.py` | 汇总为省—年面板 | `work/panel.pkl` | 第三—六节 |
| `10_descriptives.py` | 描述统计、语料构成、驿路与电报地图 | 图 1、图 2、表 1 | 第一节 |
| `11_distance_lag.py` | 距离与时滞；通电报前后的距离梯度 | 图 3、表 2 | 第二、五节 |
| `12_judicial_supervision.py` | 参劾查办：谁被查、查多久、结论分布 | 图 4、表 3、表 4 | 第二、三节 |
| `13_war_delegation.py` | 战事暴露度、授权语、奏请获准率的战时—战后变化 | 图 5、表 5 | 第四节 |
| `14_telegraph_command.py` | 电报通达前后的措辞、篇幅与批答；电寄与驿递的文书层比较 | 图 6、表 6、表 7 | 第五节 |
| `15_relief_responsiveness.py` | 蠲赈对旱涝的回应弹性 | 图 7、表 8 | 第六节 |
| `16_capacity.py` | 通电报前后的回应性；“知”与“行”；电报用于何事 | 图 8、表 9、表 10、表 11 | 第六节 |
| `17_appendix.py` | 电报年份的依据；剔除未核实省份后的系数 | 附表 1、附表 2 | 附录 |
| `18_report.py` | 组装报告（图片 base64 内嵌） | `report.html` | — |

## 4. 数据文件

`data/entries_qing_shilu_1840_1911.csv.gz`：一条记事一行。含标识与日期（`eid`、`year`、
`date`、`juan`…）、正文（`text`）、文书类型（`court_letter`、`open_edict`、`memorial`…）、
省份归属（`prov1`、`nprov`）、措辞与事由指标（`discretion`、`await_order`、`relief`…）、
蠲赈州县数（`relief_county_n`）等 61 列，逐列释义见 `docs/codebook.md`。

`data/officials_tenure.csv`：由实录文本重建的督抚、将军任期区段（职务、驻地、起止日期），
用于把只写人名的谕旨归到省份，并计算查办时督抚已在任多久。

`data/investigation_cases.csv`：参劾—查办—覆奏的完整闭环案件，含被参者身份、查办人是
否在任督抚、查办时在任年数、覆奏结论（`outcome`：开脱/轻处/严惩/未明）等。

`data/province_capitals.csv`：22 省区督抚驻地经纬度、电报通达年份及其依据与核实程度。

`data/external/`：`courier_routes.geojson`（清代驿路）、`mada_pdsi_jja.txt` 与
`mada_grid_xy.txt`（Cook 等 2010 年 MADA 夏季 PDSI 重建）、`chgis_1911_provinces.geojson`
（CHGIS 1911 年省界）、`province_first_ports.csv`（各省首个通商口岸开埠年份）、
`shilu_telegraph_lines.txt` 与 `telegraph_search_notes.txt`（电报设线的实录依据与检索记录）。

## 5. 复现核对

`output/results/res_*.json` 逐项记录正文引用的系数、标准误、p 值与样本量，键名与正文
叙述一一对应，便于逐条核对。图、表均由脚本从 `work/` 直接生成，不含手工填写的数字。

报告由 `18_report.py` 中的 `BODY` 模板与 `output/` 下的图表拼装而成：正文修改请改
`code/18_report.py` 的 `BODY`，不要直接编辑 `report.html`。

## 辅助排版工具

`tools/make_tex_tables.py` 将表格转换为 LaTeX，输出到 `output/latex/tables/`；
`tools/make_bw_figs.py` 生成黑白版图形，输出到 `output/latex/figures/`。
两者不依赖论文目录，按需将结果复制到论文项目；运行黑白图形工具前需先完成主分析。

## 6. 数据可得性

条目级数据集、任期表、案件表与全部外部数据均在本目录内，不需要联网。
`work/` 下的中间文件可安全删除，重新运行 `run_all.py` 即可重建。