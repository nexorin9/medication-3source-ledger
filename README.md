# 出院带药三源一致性Ledger

**关联出院带药处方、药房发药记录、护理执行记录三个数据源，枚举断裂模式，输出Ledger式清单供医保办和医务科核查整改。**

## 项目背景

出院带药涉及三个关键环节：医生开具处方、药房发放药品、护理执行给药。任一环节的断裂都可能导致：
- 医保以「无指征用药」拒付
- 患者用药不及时
- 医疗安全风险

本工具通过三源数据关联分析，自动发现并枚举「开了方未发药」「发了药未执行」等断裂模式，输出清单式Ledger，便于核查整改。

## 核心功能

- **三源数据关联**：以患者ID+药品名称为主键，关联处方、发药、执行记录
- **五种断裂检测**：
  - A: 开了方未发药 (PRESCRIBED_NOT_DISPENSED)
  - B: 发了药未执行 (DISPENSED_NOT_ADMINISTERED)
  - C: 数量不匹配 (QUANTITY_MISMATCH)
  - D: 时间窗口超限 (TIME_WINDOW_EXCEEDED)
  - E: 规格不匹配 (SPEC_MISMATCH)
- **纯规则引擎**：无LLM幻觉风险，结果可解释
- **灵活字段映射**：支持不同HIS系统的字段名差异

## 技术栈

- Python 3.10+
- pandas：数据处理
- Click：CLI命令行
- Flask：Web服务
- Bootstrap 5 + ECharts：Web界面

## CLI 命令详解

本工具提供四个 CLI 命令：`analyze`（分析）、`export`（导出）、`stats`（统计）、`serve`（Web服务）。

### analyze - 三源数据分析

分析三源数据，检测断裂记录：

```bash
python -m medication_3source_ledger analyze \
  --prescription <处方文件> \
  --dispensing <发药文件> \
  --nursing <护理执行文件>
```

**主要参数：**

| 参数 | 简写 | 必填 | 说明 |
|------|------|------|------|
| --prescription | -p | 是 | 处方数据文件路径（CSV或Excel） |
| --dispensing | -d | 是 | 发药数据文件路径（CSV或Excel） |
| --nursing | -n | 是 | 护理执行数据文件路径（CSV或Excel） |
| --output | -o | 否 | 输出文件路径（.csv/.json/.html），不指定则输出到终端 |
| --config | -c | 否 | 配置文件路径，默认使用 config.yaml |
| --time-window | -t | 否 | 时间窗口（分钟），覆盖配置文件设置 |
| --pickle | | 否 | 保存断裂记录到pickle文件，供后续 export/stats 使用 |

**输出格式说明：**

- 不指定 `--output`：结果输出到终端（表格形式）
- 指定 `--output breaks.csv`：导出为 CSV 文件
- 指定 `--output breaks.json`：导出为 JSON 文件
- 指定 `--output breaks.html`：导出为 HTML 文件

**示例：**

```bash
# 基本分析，结果输出到终端
python -m medication_3source_ledger analyze \
  -p data/sample_prescriptions.csv \
  -d data/sample_dispensings.csv \
  -n data/sample_nursings.csv

# 分析并保存断裂记录到CSV
python -m medication_3source_ledger analyze \
  -p data/sample_prescriptions.csv \
  -d data/sample_dispensings.csv \
  -n data/sample_nursings.csv \
  -o data/breaks_output.csv

# 分析并保存为pickle，供后续导出和统计使用
python -m medication_3source_ledger analyze \
  -p data/sample_prescriptions.csv \
  -d data/sample_dispensings.csv \
  -n data/sample_nursings.csv \
  --pickle data/breaks.pkl

# 使用自定义配置文件和30分钟时间窗口
python -m medication_3source_ledger analyze \
  -p data/sample_prescriptions.csv \
  -d data/sample_dispensings.csv \
  -n data/sample_nursings.csv \
  -c config_custom.yaml \
  -t 30
```

### export - 断裂记录导出

将 pickle 文件中的断裂记录导出为指定格式：

```bash
python -m medication_3source_ledger export \
  --pickle <pickle文件>
```

**主要参数：**

| 参数 | 简写 | 必填 | 说明 |
|------|------|------|------|
| --pickle | -p | 是 | 断裂记录 pickle 文件路径 |
| --format | -f | 否 | 导出格式：csv（默认）、json、html |
| --output | -o | 否 | 输出文件路径，不指定则输出到终端 |

**示例：**

```bash
# 导出为CSV
python -m medication_3source_ledger export \
  -p data/breaks.pkl \
  -f csv \
  -o data/breaks.csv

# 导出为JSON
python -m medication_3source_ledger export \
  -p data/breaks.pkl \
  -f json \
  -o data/breaks.json

# 导出为HTML
python -m medication_3source_ledger export \
  -p data/breaks.pkl \
  -f html \
  -o data/breaks.html

# 输出到终端（标准输出）
python -m medication_3source_ledger export -p data/breaks.pkl -f csv
```

### stats - 统计摘要

输出断裂记录的统计摘要：

```bash
python -m medication_3source_ledger stats \
  --pickle <pickle文件>
```

**主要参数：**

| 参数 | 简写 | 必填 | 说明 |
|------|------|------|------|
| --pickle | -p | 是 | 断裂记录 pickle 文件路径 |
| --format | -f | 否 | 输出格式：text（默认）、json |

**示例：**

```bash
# 文本格式统计摘要
python -m medication_3source_ledger stats -p data/breaks.pkl

# JSON格式统计摘要
python -m medication_3source_ledger stats -p data/breaks.pkl -f json
```

**统计摘要包含：**

- 断裂记录总数
- 按断裂类型分布（A/B/C/D/E）
- 按科室分布（Top 10）
- 按药品分布（Top 10）

### serve - Web服务

启动 Web 服务，通过浏览器上传和分析数据：

```bash
python -m medication_3source_ledger serve
```

**主要参数：**

| 参数 | 必填 | 说明 |
|------|------|------|
| --host | 否 | 监听地址，默认 127.0.0.1 |
| --port | 否 | 监听端口，默认 5000 |
| --debug | 否 | 启用调试模式 |

**示例：**

```bash
# 默认启动（http://127.0.0.1:5000）
python -m medication_3source_ledger serve

# 指定端口
python -m medication_3source_ledger serve --port 8080

# 允许外部访问
python -m medication_3source_ledger serve --host 0.0.0.0

# 调试模式
python -m medication_3source_ledger serve --debug
```

## Web 使用说明

启动 Web 服务后，访问 http://127.0.0.1:5000 （或 `--host 0.0.0.0` 允许外部访问）。

### 启动方式

**方式一：使用 CLI 启动（推荐）**
```bash
python -m medication_3source_ledger serve
```

**方式二：使用 Flask CLI**
```bash
export FLASK_APP=medication_3source_ledger.src.web
flask run --port 5000
```

**方式三：直接运行 web.py**
```bash
python src/web.py
```

**参数说明：**

| 参数 | 默认值 | 说明 |
|------|--------|------|
| --host | 127.0.0.1 | 监听地址（0.0.0.0 允许外部访问） |
| --port | 5000 | 监听端口 |
| --debug | False | 调试模式 |

### 页面说明

#### 首页（/）- 数据上传

```
┌─────────────────────────────────────────────────────────┐
│  🛡 出院带药三源一致性Ledger                              │
│  关联处方、发药、执行三源数据，自动枚举断裂模式             │
├─────────────────────────────────────────────────────────┤
│  📤 上传三源数据文件                                      │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐      │
│  │  处方数据     │ │  发药数据     │ │  执行数据     │      │
│  │  📄 点击上传  │ │  📄 点击上传  │ │  📄 点击上传  │      │
│  └──────────────┘ └──────────────┘ └──────────────┘      │
│  时间窗口容差（分钟）: [30]   断裂类型筛选: [全部类型▼]   │
│                 [ 🚀 开始分析 ]                          │
├─────────────────────────────────────────────────────────┤
│  ✅ 分析完成 — 38 条断裂 / 总 200 条                      │
│  [📋 查看Ledger表格]  [📊 查看统计图表]  [🔄 重新分析]    │
└─────────────────────────────────────────────────────────┘
```

上传三个 CSV/Excel 文件（处方、发药、执行），点击「开始分析」，分析完成后跳转到 Ledger 表格或统计页面。

#### Ledger 表格（/ledger）- 断裂清单

```
┌─────────────────────────────────────────────────────────┐
│  首页 | Ledger表格 | 统计图表                            │
├─────────────────────────────────────────────────────────┤
│ 摘要: 总记录 200 | 断裂 38 (19%) | 正常 162             │
├────────────┬────────────────────────────────────────────┤
│ 筛选面板   │  断裂记录清单                                │
│ ─────────  │  ────────────────────────────────────      │
│ 断裂类型:   │  🔴 开了方未发药 | P001 | 阿莫西林 | 内科 |  │
│ [全部]     │  🟡 发了药未执行 | P002 | 布洛芬 | 儿科 |     │
│ 开了方未发药│  🔵 数量不匹配 | P003 | 维生素C | 急诊 |     │
│ 发了药未执行│  🟢 时间窗口超限 | P004 | 甲硝唑 | 外科 |    │
│ 数量不匹配 │  ⚪ 规格不匹配 | P005 | 头孢克洛 | 内科 |     │
│ 时间窗口超限│                                            │
│ 规格不匹配 │  [📥 CSV] [📥 JSON] [🖨 打印]              │
│ ─────────  │                                            │
│ 科室: [全部▼]│  共 38 条记录                              │
│ 药品: [____]│                                            │
│ 排序: 断裂类▼│                                            │
└────────────┴────────────────────────────────────────────┘
```

功能特性：
- **按断裂类型筛选**：点击左侧类型标签快速筛选
- **按科室/药品筛选**：下拉选择或输入药品名
- **排序**：点击表头切换升序/降序
- **详情弹窗**：点击操作列查看完整断裂描述、建议操作、三源时间线
- **导出**：CSV/JSON 格式导出当前筛选结果

#### 统计图表（/stats）- 可视化分析

```
┌─────────────────────────────────────────────────────────┐
│  首页 | Ledger表格 | 统计图表                            │
├─────────────────────────────────────────────────────────┤
│ 总记录 200  │  断裂 38  │  断裂率 19%  │  正常 162       │
├─────────────────────┬──────────────────────────────────┤
│  断裂类型分布 (饼图)  │  科室断裂分布 (柱状图 Top15)        │
│   开了方未发药  15   │  内科  ████████████  12           │
│   发了药未执行  10   │  儿科  ████████     8              │
│   数量不匹配    8    │  外科  ██████       6              │
│   时间窗口超限  3    │  ...                             │
│   规格不匹配    2    │                                  │
├─────────────────────┴──────────────────────────────────┤
│  高频断裂药品 Top20 (水平柱状图)  │  整体断裂率 (仪表盘)    │
│  阿莫西林  ████████████████████ 23  │     ╱───╲          │
│  布洛芬    ████████████████     18  │   ─│19%│─         │
│  甲硝唑    ████████████         12  │     ╲───╱          │
│  ...                                     断裂率          │
├─────────────────────────────────────────────────────────┤
│  详细统计数据 [按断裂类型] [按科室] [按药品]                │
│  开了方未发药  │  15  │  39.5%                              │
│  发了药未执行  │  10  │  26.3%                              │
│  数量不匹配    │   8  │  21.1%                              │
└─────────────────────────────────────────────────────────┘
```

图表特性：
- **断裂类型饼图**：五种断裂占比一目了然
- **科室柱状图**：Top 15 科室断裂数量
- **药品 Top20 柱状图**：高频断裂药品排行
- **断裂率仪表盘**：整体断裂率健康度一眼可判
- **详细数据表格**：按类型/科室/药品三个 Tab 切换

### API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 首页，上传表单页面 |
| `/upload` | POST | 上传三源 CSV/Excel 文件，返回分析结果 |
| `/ledger` | GET | Ledger 表格页面，支持 ?break_type= & department= & drug= & sort_by= & sort_order= 参数 |
| `/stats` | GET | 统计图表页面 |
| `/api/breaks` | GET | 返回 JSON 格式的断裂记录，供前端调用 |

**`/api/breaks` 返回格式：**
```json
{
  "breaks": [
    {
      "break_type": "开了方未发药",
      "patient_id": "P001",
      "drug_name": "阿莫西林",
      "department": "内科",
      "prescription_time": "2024-01-15 08:30",
      "dispensing_time": null,
      "administration_time": null,
      "description": "处方开具于 2024-01-15 08:30，但药房未发药记录",
      "suggested_action": "联系药房核查是否已发药"
    }
  ],
  "summary": {
    "total_breaks": 38,
    "total_records": 200,
    "break_rate": 19.0,
    "normal_records": 162
  }
}
```

### 完整使用流程

```
1. 启动服务
   python -m medication_3source_ledger serve

2. 打开浏览器访问 http://127.0.0.1:5000

3. 首页上传三个数据文件 → 点击「开始分析」

4. 跳转到 Ledger 表格查看断裂清单
   → 按科室/药品/类型筛选
   → 点击「详情」查看三源时间线
   → 导出 CSV/JSON 给医务科整改

5. 查看统计图表分析断裂趋势
   → 关注高频断裂药品和科室
   → 导出报告用于科会汇报
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 准备数据

准备三个CSV/Excel文件：
- 处方数据（prescription）
- 发药数据（dispensing）
- 执行数据（nursing）

**字段要求：**

| 系统 | 必需字段 | 说明 |
|------|----------|------|
| 处方 | patient_id, drug_name, prescription_time | 患者ID、药品名称、开方时间 |
| 发药 | patient_id, drug_name, dispensing_time, quantity | 患者ID、药品名称、发药时间、发药数量 |
| 执行 | patient_id, drug_name, administration_time, dosage | 患者ID、药品名称、执行时间、执行剂量 |

> 注：可通过 config.yaml 配置不同字段名的映射关系。

### 3. CLI分析

```bash
python -m medication_3source_ledger analyze \
  --prescription data/sample_prescriptions.csv \
  --dispensing data/sample_dispensings.csv \
  --nursing data/sample_nursings.csv \
  --output data/breaks_output.csv
```

### 4. Web服务

```bash
python -m medication_3source_ledger serve
```

访问 http://127.0.0.1:5000 上传三源数据查看Ledger。

## 配置文件

编辑 `config.yaml` 自定义：
- 字段映射（支持不同HIS系统字段名）
- 时间窗口容差（默认30分钟）
- 药品通用名映射表路径

## 使用场景

- 医保办：核查出院带药合规性，防止拒付
- 医务科：监控科室用药执行情况
- 信息科：分析数据断裂原因，定位系统问题

## 30秒Demo故事线

1. 医保办收到DRG拒付通知，理由是「无指征用药」
2. 导入该月出院带药三源数据到本工具
3. 工具发现某科室23%的出院带药存在断裂（开了方未发药）
4. 导出Ledger清单给医务科，通知科室整改

### 典型输出示例

运行 CLI 分析后的输出示例：

```
$ python -m medication_3source_ledger analyze \
  -p data/sample_prescriptions.csv \
  -d data/sample_dispensings.csv \
  -n data/sample_nursings.csv

📊 出院带药三源一致性Ledger分析报告
═══════════════════════════════════════════════════════════════

📈 数据概览
  • 处方记录：238 条
  • 发药记录：233 条
  • 执行记录：223 条

⚠️  断裂检测结果
  • 开了方未发药：10 条 (30.3%)
  • 发了药未执行：10 条 (30.3%)
  • 数量不匹配：  3 条 (9.1%)
  • 时间窗口超限：5 条 (15.2%)
  • 规格不匹配：  5 条 (15.2%)
  ─────────────────────────────────
  • 断裂总计：33 条 (断裂率 13.9%)

🏥 科室断裂分布 Top 10
  内科      ████████████████████  8 (24.2%)
  外科      ██████████████       6 (18.2%)
  儿科      ████████████         4 (12.1%)
  急诊科    ████████             3 (9.1%)
  妇产科    ██████               2 (6.1%)
  ...

💊 药品断裂分布 Top 10
  阿莫西林  ████████████████████  5 (15.2%)
  布洛芬    ████████████         3 (9.1%)
  甲硝唑    ████████             2 (6.1%)
  ...

📋 断裂记录清单
═══════════════════════════════════════════════════════════════
断裂类型           患者ID   药品       科室   时间                描述
═══════════════════════════════════════════════════════════════
开了方未发药       P00123   阿莫西林   内科   2026-04-15 08:30  处方开具于 2026-
发了药未执行       P00087   布洛芬     外科   2026-04-14 14:20  发药于 2026-04-
数量不匹配         P00256   维生素C   儿科   2026-04-15 09:00  发药10片，执行7片
时间窗口超限       P00198   甲硝唑    急诊科 2026-04-14 10:00  间隔14小时(期望8h)
规格不匹配         P00312   头孢克洛  内科   2026-04-15 11:30  处方0.5g，发药0
═══════════════════════════════════════════════════════════════

✅ 完整报告已保存到：data/breaks_output.csv
✅ 断裂记录已保存到：data/breaks.pkl
```

Web 页面 Ledger 表格导出 CSV 示例：

```csv
断裂类型,患者ID,药品名称,科室,处方时间,描述,建议操作
开了方未发药,P00123,阿莫西林,内科,2026-04-15 08:30,处方开具于 2026-04-15 08:30，但药房未发药记录,联系药房核查是否已发药
发了药未执行,P00087,布洛芬,外科,2026-04-14 14:20,发药于 2026-04-14 14:20，但护理未执行记录,联系护理部核查是否已执行
数量不匹配,P00256,维生素C,儿科,2026-04-15 09:00,发药10片，执行7片，差异3片,核对发药数量与执行剂量，确认是否存在漏发
```

## 常见问题 FAQ

### Q1: 导入数据时提示「缺少必需字段」？

**A:** 请检查 CSV/Excel 文件是否包含以下必需字段：

| 系统 | 必需字段 |
|------|----------|
| 处方 | patient_id, drug_name, prescription_time |
| 发药 | patient_id, drug_name, dispensing_time |
| 执行 | patient_id, drug_name, administration_time |

可通过 `config.yaml` 配置字段映射，将其他字段名映射到标准字段名。

### Q2: 如何处理不同 HIS 系统的字段名差异？

**A:** 在 `config.yaml` 中配置字段映射，例如：

```yaml
his_field_mapping:
  patient_id: patient_no       # HIS中患者ID字段名
  drug_name: medicine_name     # HIS中药名字段名
  prescription_time: rx_time   # HIS中开方时间字段名
```

### Q3: 时间窗口容差默认是多少？如何调整？

**A:** 默认时间窗口为 30 分钟。可通过两种方式调整：
- 配置文件：`config.yaml` 中修改 `time_window_minutes`
- CLI 参数：`--time-window` 或 `-t` 参数覆盖

### Q4: 药品名称在三个系统中不完全一致怎么办？

**A:** 使用药品通用名映射表 `data/drug_name_mapping.csv`，将不同写法统一为标准通用名。例如：

```csv
标准通用名,别名1,别名2,别名3
阿莫西林,阿莫西林胶囊,阿莫西林片,Amoxicillin
```

### Q5: 断裂记录的「建议操作」太笼统，如何定制？

**A:** 目前建议操作是标准化模板。如需定制，可在检测到断裂后：
1. 导出 CSV/JSON
2. 自行编辑「建议操作」列
3. 或修改 `ledger_formatter.py` 中的 `suggested_action` 逻辑

### Q6: Web 服务上传大文件时报错怎么办？

**A:** Flask 默认上传大小限制为 16MB。如需上传更大文件：
1. 在 `web.py` 中添加配置：
   ```python
   app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB
   ```
2. 或修改 `config.yaml` 添加 `max_upload_size` 配置项

### Q7: 如何统计某个特定科室的断裂情况？

**A:** 有三种方式：
1. **Web 筛选**：在 Ledger 页面左上角「科室」下拉框选择科室
2. **API 查询**：`/api/breaks?department=内科`
3. **CLI 导出**：分析后导出 CSV，用 Excel 筛选

### Q8: 断裂检测的阈值可以调整吗？

**A:** 可以在 `config.yaml` 中调整检测阈值：

```yaml
detection:
  quantity_tolerance: 2        # 数量容差（片）
  quantity_tolerance_pct: 10   # 数量相对容差（%）
  time_window_multiplier: 1.5  # 时间窗口超限倍数
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
