# Discharge Medication Three-Source Consistency Ledger

**Correlates three data sources — discharge prescriptions, pharmacy dispensing records, and nursing administration records — enumerates breakage patterns, and outputs a ledger-style checklist for the Medical Insurance Office and Medical Affairs Department to verify and rectify.**

## Project Background

Discharge medication involves three critical stages: the physician writes the prescription, the pharmacy dispenses the medication, and the nurse administers it. Breakage at any stage may lead to:
- Insurance claims denied for "off-label or unjustified medication use"
- Delayed patient medication
- Medical safety risks

This tool performs three-source data correlation analysis to automatically detect and enumerate breakage patterns such as "prescribed but not dispensed" and "dispensed but not administered," outputting a ledger-style checklist for verification and rectification.

## Core Features

- **Three-Source Data Correlation**: Uses patient ID + drug name as the primary key to correlate prescription, dispensing, and administration records
- **Five Breakage Detection Types**:
  - A: Prescribed Not Dispensed (PRESCRIBED_NOT_DISPENSED)
  - B: Dispensed Not Administered (DISPENSED_NOT_ADMINISTERED)
  - C: Quantity Mismatch (QUANTITY_MISMATCH)
  - D: Time Window Exceeded (TIME_WINDOW_EXCEEDED)
  - E: Specification Mismatch (SPEC_MISMATCH)
- **Pure Rule Engine**: No LLM hallucination risk; results are explainable
- **Flexible Field Mapping**: Supports field name differences across HIS systems

## Tech Stack

- Python 3.10+
- pandas: Data processing
- Click: CLI command interface
- Flask: Web service
- Bootstrap 5 + ECharts: Web UI

## CLI Commands

This tool provides four CLI commands: `analyze`, `export`, `stats`, and `serve`.

### analyze - Three-Source Data Analysis

Analyze three-source data and detect breakage records:

```bash
python -m medication_3source_ledger analyze \
  --prescription <prescription_file> \
  --dispensing <dispensing_file> \
  --nursing <nursing_file>
```

**Main Parameters:**

| Parameter | Short | Required | Description |
|-----------|-------|----------|-------------|
| --prescription | -p | Yes | Prescription data file path (CSV or Excel) |
| --dispensing | -d | Yes | Dispensing data file path (CSV or Excel) |
| --nursing | -n | Yes | Nursing administration data file path (CSV or Excel) |
| --output | -o | No | Output file path (.csv/.json/.html); if not specified, outputs to terminal |
| --config | -c | No | Config file path; defaults to config.yaml |
| --time-window | -t | No | Time window (minutes); overrides config setting |
| --pickle | | No | Save breakage records to a pickle file for subsequent export/stats use |

**Output Format:**

- Without `--output`: Results output to terminal (table format)
- With `--output breaks.csv`: Export as CSV file
- With `--output breaks.json`: Export as JSON file
- With `--output breaks.html`: Export as HTML file

**Examples:**

```bash
# Basic analysis, output to terminal
python -m medication_3source_ledger analyze \
  -p data/sample_prescriptions.csv \
  -d data/sample_dispensings.csv \
  -n data/sample_nursings.csv

# Analyze and save breakage records to CSV
python -m medication_3source_ledger analyze \
  -p data/sample_prescriptions.csv \
  -d data/sample_dispensings.csv \
  -n data/sample_nursings.csv \
  -o data/breaks_output.csv

# Analyze and save as pickle for subsequent export and stats
python -m medication_3source_ledger analyze \
  -p data/sample_prescriptions.csv \
  -d data/sample_dispensings.csv \
  -n data/sample_nursings.csv \
  --pickle data/breaks.pkl

# Use custom config file with 30-minute time window
python -m medication_3source_ledger analyze \
  -p data/sample_prescriptions.csv \
  -d data/sample_dispensings.csv \
  -n data/sample_nursings.csv \
  -c config_custom.yaml \
  -t 30
```

### export - Breakage Record Export

Export breakage records from a pickle file to a specified format:

```bash
python -m medication_3source_ledger export \
  --pickle <pickle_file>
```

**Main Parameters:**

| Parameter | Short | Required | Description |
|-----------|-------|----------|-------------|
| --pickle | -p | Yes | Path to the breakage records pickle file |
| --format | -f | No | Export format: csv (default), json, html |
| --output | -o | No | Output file path; if not specified, outputs to terminal |

**Examples:**

```bash
# Export as CSV
python -m medication_3source_ledger export \
  -p data/breaks.pkl \
  -f csv \
  -o data/breaks.csv

# Export as JSON
python -m medication_3source_ledger export \
  -p data/breaks.pkl \
  -f json \
  -o data/breaks.json

# Export as HTML
python -m medication_3source_ledger export \
  -p data/breaks.pkl \
  -f html \
  -o data/breaks.html

# Output to terminal (stdout)
python -m medication_3source_ledger export -p data/breaks.pkl -f csv
```

### stats - Statistical Summary

Output a statistical summary of breakage records:

```bash
python -m medication_3source_ledger stats \
  --pickle <pickle_file>
```

**Main Parameters:**

| Parameter | Short | Required | Description |
|-----------|-------|----------|-------------|
| --pickle | -p | Yes | Path to the breakage records pickle file |
| --format | -f | No | Output format: text (default), json |

**Examples:**

```bash
# Text format statistical summary
python -m medication_3source_ledger stats -p data/breaks.pkl

# JSON format statistical summary
python -m medication_3source_ledger stats -p data/breaks.pkl -f json
```

**Statistical Summary Includes:**

- Total breakage records count
- Distribution by breakage type (A/B/C/D/E)
- Distribution by department (Top 10)
- Distribution by drug (Top 10)

### serve - Web Service

Start the web service for browser-based data upload and analysis:

```bash
python -m medication_3source_ledger serve
```

**Main Parameters:**

| Parameter | Required | Description |
|-----------|----------|-------------|
| --host | No | Listening address; default 127.0.0.1 |
| --port | No | Listening port; default 5000 |
| --debug | No | Enable debug mode |

**Examples:**

```bash
# Default start (http://127.0.0.1:5000)
python -m medication_3source_ledger serve

# Specify port
python -m medication_3source_ledger serve --port 8080

# Allow external access
python -m medication_3source_ledger serve --host 0.0.0.0

# Debug mode
python -m medication_3source_ledger serve --debug
```

## Web Usage

After starting the web service, visit http://127.0.0.1:5000 (or use `--host 0.0.0.0` for external access).

### Startup Methods

**Method 1: Using CLI (Recommended)**
```bash
python -m medication_3source_ledger serve
```

**Method 2: Using Flask CLI**
```bash
export FLASK_APP=medication_3source_ledger.src.web
flask run --port 5000
```

**Method 3: Running web.py Directly**
```bash
python src/web.py
```

**Parameter Reference:**

| Parameter | Default | Description |
|-----------|---------|-------------|
| --host | 127.0.0.1 | Listening address (0.0.0.0 for external access) |
| --port | 5000 | Listening port |
| --debug | False | Debug mode |

### Page Descriptions

#### Home Page (/) - Data Upload

```
┌─────────────────────────────────────────────────────────┐
│  🛡 Discharge Medication Three-Source Consistency Ledger│
│  Correlate prescription, dispensing, and administration │
│  data sources to automatically enumerate breakage        │
├─────────────────────────────────────────────────────────┤
│  📤 Upload Three-Source Data Files                      │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐     │
│  │  Prescription│ │  Dispensing  │ │  Nursing     │     │
│  │  📄 Upload   │ │  📄 Upload   │ │  📄 Upload   │     │
│  └──────────────┘ └──────────────┘ └──────────────┘     │
│  Time Window Tolerance (min): [30]  Type Filter: [All▼] │
│                 [ 🚀 Start Analysis ]                  │
├─────────────────────────────────────────────────────────┤
│  ✅ Analysis Complete — 38 Breakages / 200 Total        │
│  [📋 View Ledger Table]  [📊 View Statistics]  [🔄 Retry]│
└─────────────────────────────────────────────────────────┘
```

Upload three CSV/Excel files (prescription, dispensing, administration), click "Start Analysis," and after completion, jump to the Ledger table or statistics page.

#### Ledger Table (/ledger) - Breakage Checklist

```
┌─────────────────────────────────────────────────────────┐
│  Home | Ledger Table | Statistics                      │
├─────────────────────────────────────────────────────────┤
│  Summary: Total 200 | Breakages 38 (19%) | Normal 162  │
├────────────┬────────────────────────────────────────────┤
│ Filter     │  Breakage Record List                     │
│ ─────────  │  ────────────────────────────────────      │
│ Type:      │  🔴 Prescribed Not Dispensed | P001 | Amox |│
│ [All]      │  🟡 Dispensed Not Administered | P002 | Ibu|│
│ Prescribed │  🔵 Quantity Mismatch | P003 | VitC | ER   |│
│ Dispensed  │  🟢 Time Window Exceeded | P004 | Metr | Surg││
│ Qty Mismatch│  ⚪ Spec Mismatch | P005 | Cefaclor | IM   ││
│ Time Exceed│                                             │
│ Spec Mismatch│ [📥 CSV] [📥 JSON] [🖨 Print]          │
│ ─────────  │                                             │
│ Dept: [All▼]│  Total 38 records                         │
│ Drug: [____]│                                             │
│ Sort: Type▼│                                             │
└────────────┴────────────────────────────────────────────┘
```

Features:
- **Filter by Breakage Type**: Click left-side type labels for quick filtering
- **Filter by Department/Drug**: Dropdown selection or drug name input
- **Sorting**: Click column headers to toggle ascending/descending
- **Detail Popup**: Click the action column to view full breakage description, suggested actions, and three-source timeline
- **Export**: Export current filtered results in CSV/JSON format

#### Statistics (/stats) - Visualized Analysis

```
┌─────────────────────────────────────────────────────────┐
│  Home | Ledger Table | Statistics                       │
├─────────────────────────────────────────────────────────┤
│  Total 200  │  Breakages 38  │  Rate 19%  │  Normal 162 │
├─────────────────────┬──────────────────────────────────┤
│  Breakage Type Pie  │  Department Distribution (Top15)  │
│   Prescribed N/D  15│  Internal Med ████████████  12   │
│   Dispensed N/A   10│  Pediatrics  ████████     8       │
│   Qty Mismatch    8│  Surgery     ██████       6       │
│   Time Exceeded   3│  ...                                │
│   Spec Mismatch   2│                                    │
├─────────────────────┴──────────────────────────────────┤
│  High-Freq Drugs Top20 (H-Bar) │  Overall Rate (Gauge) │
│  Amoxicillin  ████████████████████ 23 │     ╱───╲       │
│  Ibuprofen    ████████████████     18 │   ─│19%│─       │
│  Metronidazole████████████         12 │     ╲───╱        │
│  ...                                   │   Breakage Rate │
├─────────────────────────────────────────────────────────┤
│  Detailed Stats [By Type] [By Dept] [By Drug]           │
│  Prescribed Not Dispensed │  15  │  39.5%               │
│  Dispensed Not Administered│  10  │  26.3%               │
│  Quantity Mismatch         │   8  │  21.1%               │
└─────────────────────────────────────────────────────────┘
```

Chart Features:
- **Breakage Type Pie Chart**: Five breakage types and proportions at a glance
- **Department Bar Chart**: Top 15 departments by breakage count
- **Drug Top 20 Bar Chart**: High-frequency breakage drug rankings
- **Breakage Rate Gauge**: Overall breakage rate health status一眼可判
- **Detailed Data Tables**: Switchable tabs by type/department/drug

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Home page with upload form |
| `/upload` | POST | Upload three-source CSV/Excel files, return analysis results |
| `/ledger` | GET | Ledger table page; supports ?break_type= & department= & drug= & sort_by= & sort_order= parameters |
| `/stats` | GET | Statistics chart page |
| `/api/breaks` | GET | Return breakage records in JSON format for frontend calls |

**`/api/breaks` Response Format:**
```json
{
  "breaks": [
    {
      "break_type": "Prescribed Not Dispensed",
      "patient_id": "P001",
      "drug_name": "Amoxicillin",
      "department": "Internal Medicine",
      "prescription_time": "2024-01-15 08:30",
      "dispensing_time": null,
      "administration_time": null,
      "description": "Prescription written on 2024-01-15 08:30, but no pharmacy dispensing record found",
      "suggested_action": "Contact pharmacy to verify whether medication was dispensed"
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

### Complete Workflow

```
1. Start the service
   python -m medication_3source_ledger serve

2. Open browser and visit http://127.0.0.1:5000

3. On home page, upload three data files → Click "Start Analysis"

4. Jump to Ledger table to review breakage list
   → Filter by department/drug/type
   → Click "Details" to view three-source timeline
   → Export CSV/JSON to Medical Affairs for rectification

5. View statistics charts to analyze breakage trends
   → Focus on high-frequency breakage drugs and departments
   → Export reports for department meetings
```

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Prepare Data

Prepare three CSV/Excel files:
- Prescription data (prescription)
- Dispensing data (dispensing)
- Administration data (nursing)

**Field Requirements:**

| System | Required Fields | Description |
|--------|-----------------|-------------|
| Prescription | patient_id, drug_name, prescription_time | Patient ID, drug name, prescription time |
| Dispensing | patient_id, drug_name, dispensing_time, quantity | Patient ID, drug name, dispensing time, quantity dispensed |
| Administration | patient_id, drug_name, administration_time, dosage | Patient ID, drug name, administration time, dosage administered |

> Note: Field mapping can be configured via config.yaml to handle different HIS field names.

### 3. CLI Analysis

```bash
python -m medication_3source_ledger analyze \
  --prescription data/sample_prescriptions.csv \
  --dispensing data/sample_dispensings.csv \
  --nursing data/sample_nursings.csv \
  --output data/breaks_output.csv
```

### 4. Web Service

```bash
python -m medication_3source_ledger serve
```

Visit http://127.0.0.1:5000, upload three-source data, and view the Ledger.

## Configuration

Edit `config.yaml` to customize:
- Field mapping (supports different HIS system field names)
- Time window tolerance (default 30 minutes)
- Drug generic name mapping table path

## Use Cases

- **Medical Insurance Office**: Verify discharge medication compliance and prevent claim denials
- **Medical Affairs Department**: Monitor department medication administration compliance
- **Information科 (IT Department)**: Analyze data breakage causes and locate system issues

## 30-Second Demo Storyline

1. Medical Insurance Office receives a DRG claim denial notice citing "unjustified medication use"
2. Import the month's discharge medication three-source data into this tool
3. The tool finds that a certain department has 23% discharge medication breakage (prescribed but not dispensed)
4. Export the Ledger checklist to the Medical Affairs Department and notify the department for rectification

### Typical Output Example

CLI analysis output example:

```
$ python -m medication_3source_ledger analyze \
  -p data/sample_prescriptions.csv \
  -d data/sample_dispensings.csv \
  -n data/sample_nursings.csv

📊 Discharge Medication Three-Source Consistency Ledger Analysis Report
═══════════════════════════════════════════════════════════════

📈 Data Overview
  • Prescription records: 238
  • Dispensing records: 233
  • Administration records: 223

⚠️  Breakage Detection Results
  • Prescribed Not Dispensed: 10 (30.3%)
  • Dispensed Not Administered: 10 (30.3%)
  • Quantity Mismatch:     3 (9.1%)
  • Time Window Exceeded:   5 (15.2%)
  • Specification Mismatch: 5 (15.2%)
  ─────────────────────────────────
  • Total Breakages: 33 (Breakage Rate 13.9%)

🏥 Department Breakage Distribution Top 10
  Internal Med ████████████████████  8 (24.2%)
  Surgery      ██████████████       6 (18.2%)
  Pediatrics   ████████████         4 (12.1%)
  Emergency    ████████             3 (9.1%)
  OB/GYN       ██████               2 (6.1%)
  ...

💊 Drug Breakage Distribution Top 10
  Amoxicillin  ████████████████████  5 (15.2%)
  Ibuprofen    ████████████         3 (9.1%)
  Metronidazole████████████         2 (6.1%)
  ...

📋 Breakage Record List
═══════════════════════════════════════════════════════════════
Breakage Type         Patient ID  Drug       Dept   Time                Description
═══════════════════════════════════════════════════════════════
Prescribed N/D        P00123      Amoxicillin IM     2026-04-15 08:30  Prescription written on 2026-
Dispensed N/A         P00087      Ibuprofen   Surg   2026-04-14 14:20  Dispensed on 2026-04-
Qty Mismatch          P00256      Vitamin C   Peds   2026-04-15 09:00  Dispensed 10 tablets, administered 7
Time Exceeded         P00198      MetronidazoleER    2026-04-14 10:00  Interval 14 hours (expected 8h)
Spec Mismatch         P00312      Cefaclor    IM     2026-04-15 11:30  Prescribed 0.5g, dispensed 0
═══════════════════════════════════════════════════════════════

✅ Full report saved to: data/breaks_output.csv
✅ Breakage records saved to: data/breaks.pkl
```

Web page Ledger table CSV export example:

```csv
Breakage Type,Patient ID,Drug Name,Department,Prescription Time,Description,Suggested Action
Prescribed Not Dispensed,P00123,Amoxicillin,Internal Med,2026-04-15 08:30,Prescription written on 2026-04-15 08:30 but no pharmacy dispensing record,Contact pharmacy to verify dispensing
Dispensed Not Administered,P00087,Ibuprofen,Surgery,2026-04-14 14:20,Dispensed on 2026-04-14 14:20 but no nursing administration record,Contact nursing department to verify administration
Quantity Mismatch,P00256,Vitamin C,Pediatrics,2026-04-15 09:00,Dispensed 10 tablets, administered 7, difference of 3 tablets,Verify dispensing quantity and administered dose; check for missed dispensing
```

## FAQ

### Q1: "Required fields missing" error when importing data?

**A:** Please verify that your CSV/Excel files contain the following required fields:

| System | Required Fields |
|--------|-----------------|
| Prescription | patient_id, drug_name, prescription_time |
| Dispensing | patient_id, drug_name, dispensing_time |
| Administration | patient_id, drug_name, administration_time |

You can configure field mapping in `config.yaml` to map other field names to standard field names.

### Q2: How to handle field name differences across HIS systems?

**A:** Configure field mapping in `config.yaml`, for example:

```yaml
his_field_mapping:
  patient_id: patient_no       # Patient ID field name in HIS
  drug_name: medicine_name     # Drug name field name in HIS
  prescription_time: rx_time   # Prescription time field name in HIS
```

### Q3: What is the default time window tolerance? How to adjust it?

**A:** The default time window is 30 minutes. It can be adjusted in two ways:
- Config file: Modify `time_window_minutes` in `config.yaml`
- CLI parameter: Override with `--time-window` or `-t`

### Q4: Drug names are not exactly consistent across the three systems. What to do?

**A:** Use the drug generic name mapping table `data/drug_name_mapping.csv` to unify different representations to a standard generic name. For example:

```csv
Standard Generic Name,Alias 1,Alias 2,Alias 3
Amoxicillin,Amoxicillin Capsules,Amoxicillin Tablets,Amoxicillin
```

### Q5: The "Suggested Action" for breakage records is too generic. How to customize it?

**A:** Currently, suggested actions are standardized templates. If you need customization:
1. Export to CSV/JSON
2. Edit the "Suggested Action" column yourself
3. Or modify the `suggested_action` logic in `ledger_formatter.py`

### Q6: Error when uploading large files to the web service?

**A:** Flask's default upload size limit is 16MB. To upload larger files:
1. Add configuration in `web.py`:
   ```python
   app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB
   ```
2. Or add `max_upload_size` configuration in `config.yaml`

### Q7: How to get breakage statistics for a specific department?

**A:** There are three ways:
1. **Web Filter**: Select department from the "Department" dropdown on the Ledger page
2. **API Query**: `/api/breaks?department=Internal%20Medicine`
3. **CLI Export**: After analysis, export CSV and filter in Excel

### Q8: Can breakage detection thresholds be adjusted?

**A:** Yes, adjust detection thresholds in `config.yaml`:

```yaml
detection:
  quantity_tolerance: 2        # Quantity tolerance (tablets)
  quantity_tolerance_pct: 10   # Relative quantity tolerance (%)
  time_window_multiplier: 1.5  # Time window exceeded multiplier
```

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
