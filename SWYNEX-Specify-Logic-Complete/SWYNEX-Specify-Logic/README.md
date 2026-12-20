# Digital Controller - Specify Logic

**SWYNEX Technologies VLSI Design Internship - Curriculum V2 - Task 01**

- Task: write the truth table and the clock/reset assumptions for a simulated digital controller.
- All data is **synthetic practice data**. No real client, student or personal data is used.
- No passwords, API keys or credentials are in this project.

![Output visualization](evidence/output.png)

---

## 1. Result summary

- Logic found in the dataset: `output = (NOT reset) AND enable AND input_a AND input_b`
- Practice records checked: **16/16 passed**
- Template tests (normal, missing input, constraint violation): **3/3 passed**
- Extra synthetic edge cases: **9/9 passed**
- All rows in `validation-results.csv`: **28/28 passed**
- Proof: `evidence/test-log.txt` (written by the script, not typed by hand)

## 2. Folder structure

```
SWYNEX-Specify-Logic/
├── README.md
├── requirements.txt
├── data/
│   ├── practice-data.csv          (original, not modified)
│   ├── data-dictionary.csv        (original, not modified)
│   ├── validation-template.csv    (original, not modified)
│   └── synthetic-edge-cases.csv   (synthetic tests added by this project)
├── src/
│   ├── validate.py                (main script: truth table + all tests)
│   ├── make_figure.py             (creates evidence/output.png)
│   └── make_report.py             (creates docs/project-report.pdf)
├── outputs/
│   ├── truth-table.csv
│   ├── working-output.csv
│   └── validation-results.csv
├── evidence/
│   ├── test-log.txt
│   └── output.png
└── docs/
    ├── project-report.pdf
    └── reference/                 (the supplied task brief, learning guide, checklist)
```

## 3. Setup

- Python 3.8 or newer.
- `validate.py` needs **no extra packages** (standard library only).
- The figure and the PDF need two packages:

```
pip install -r requirements.txt
```

## 4. How to run

Run these commands from the project folder:

```
python src/validate.py
python src/make_figure.py
python src/make_report.py
```

- `validate.py` creates the 3 CSV files in `outputs/` and `evidence/test-log.txt`.
- `make_figure.py` creates `evidence/output.png` from the CSV results.
- `make_report.py` creates `docs/project-report.pdf` from the CSV results.
- Run `validate.py` first. Exit code `0` means all tests passed, `1` means some failed.
- The script finds its files by itself, so you can run it from any folder.

## 5. Original-to-output workflow

```
data/practice-data.csv ─┐
data/data-dictionary.csv ├─> src/validate.py ─> outputs/truth-table.csv
data/validation-template.csv ┤                  outputs/working-output.csv
data/synthetic-edge-cases.csv ┘                 outputs/validation-results.csv
                                                evidence/test-log.txt
outputs/*.csv ─> src/make_figure.py ─> evidence/output.png
outputs/*.csv + output.png ─> src/make_report.py ─> docs/project-report.pdf
```

- Original files are only read. Their SHA-256 values are printed in `test-log.txt` (STEP 0).
- Changes made to the data: **none**. `working-output.csv` adds two columns (`observed_output`, `result`) to a copy of the records.

## 6. Truth table

| reset | enable | input_a | input_b | output |
|:-----:|:------:|:-------:|:-------:|:------:|
| 0 | 0 | 0 | 0 | 0 |
| 0 | 0 | 0 | 1 | 0 |
| 0 | 0 | 1 | 0 | 0 |
| 0 | 0 | 1 | 1 | 0 |
| 0 | 1 | 0 | 0 | 0 |
| 0 | 1 | 0 | 1 | 0 |
| 0 | 1 | 1 | 0 | 0 |
| 0 | 1 | 1 | 1 | **1** |
| 1 | 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 1 | 0 |
| 1 | 0 | 1 | 0 | 0 |
| 1 | 0 | 1 | 1 | 0 |
| 1 | 1 | 0 | 0 | 0 |
| 1 | 1 | 0 | 1 | 0 |
| 1 | 1 | 1 | 0 | 0 |
| 1 | 1 | 1 | 1 | 0 |

- Full version with the source case and the rule for each row: `outputs/truth-table.csv`.
- Output is 1 in only one row (record T08).
- When `reset=1` the output is 0, even when all other inputs are 1 (record T16).

## 7. Clock and reset assumptions

The dataset has **no clock column**. Items marked *assumed* are not proven by the data.

- **Clock (assumed):** each record is one set of stable input values, sampled at one rising clock edge (or applied to the logic directly). The truth table gives the steady-state output.
- **Reset polarity (from data):** active-high. `reset=1` forces the output to 0.
- **Reset priority (from data):** reset overrides `enable`, `input_a` and `input_b`.
- **Reset type (assumed):** synchronous. The data cannot show if reset is synchronous or asynchronous.
- **Enable (from data):** `enable=0` gives output 0 when `reset=0`.
- **Valid values:** only `0` and `1`.
- **Missing or invalid values:** rejected with a clear message. They are never replaced silently.

## 8. Validation

Every row in `outputs/validation-results.csv` has expected result, observed result, PASS/FAIL and evidence.

| Test | What is tested | Expected | Observed | Result |
|------|----------------|----------|----------|--------|
| T01 | Normal input (practice record T08) | output=1 | output=1 | PASS |
| T02 | Missing input: `enable` is empty (synthetic S02) | Rejected (field: enable) | Rejected (enable: empty value; expected_output: empty value) | PASS |
| T03 | Constraint violation: `input_a=2` (synthetic S03) | Rejected (field: input_a) | Rejected (input_a: invalid value '2', must be 0 or 1) | PASS |
| R01-R16 | All 16 practice records | `expected_output` from dataset | model output | 16/16 PASS |
| S01, S04-S11 | Extra synthetic edge cases | see CSV | see CSV | 9/9 PASS |

- Extra synthetic cases cover: text (`abc`), `1.0`, `-1`, unknown level `x`, whitespace-only reset, short record (missing columns), invalid `expected_output`, and reset priority.
- Expected results for synthetic tests are written in `validate.py` **before** the tests run.
- As a check, the logic was changed on purpose in a temporary copy (not included here). The script then reported failures, so the tests can detect wrong logic.

## 9. Limitations

- No clock, so no timing, setup/hold or multi-cycle behavior is tested.
- Synchronous reset is an assumption.
- This is a Python reference model of the logic. No Verilog/VHDL and no HDL simulator were used.
- The dataset has each of the 16 input combinations once. Other cases are covered only by the synthetic tests.
- Expected results for synthetic tests were decided from the documented constraints. They are not part of the supplied dataset.

## 10. Submission checklist

- [x] Truth table (`outputs/truth-table.csv`, section 6)
- [x] Working files identifiable (`data/` = input, `outputs/` = output)
- [x] README describes tools, steps, assumptions and limitations
- [x] Clock/reset assumptions written (section 7)
- [x] At least three validation cases with expected, observed and evidence
- [x] Setup and run steps documented
- [x] No passwords, API keys, or real student/customer records
- [x] Sample data labeled synthetic
- [ ] Repository or shared link: add your own link here after upload
