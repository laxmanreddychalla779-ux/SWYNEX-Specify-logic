#!/usr/bin/env python3
"""
SWYNEX VLSI Design Internship - Task 01: Digital Controller - Specify Logic

What this script does (uses only the Python standard library):
  1. Checks the supplied practice dataset (16 records, 6 fields).
  2. Defines the controller logic as a small Python reference model.
  3. Builds the full truth table (all 16 input combinations).
  4. Validates every practice record against the model.
  5. Runs normal, missing-input and invalid-input (constraint violation) tests.
  6. Writes the output CSV files and the test log.

Run from anywhere:   python src/validate.py
The original files in data/ are only READ, never changed.
"""

import csv
import hashlib
import itertools
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

# ----------------------------------------------------------------------------
# Paths (all relative to the project folder, so the script works anywhere)
# ----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
EVID = ROOT / "evidence"

PRACTICE_CSV = DATA / "practice-data.csv"
DICTIONARY_CSV = DATA / "data-dictionary.csv"
TEMPLATE_CSV = DATA / "validation-template.csv"
SYNTHETIC_CSV = DATA / "synthetic-edge-cases.csv"

TRUTH_TABLE_CSV = OUT / "truth-table.csv"
WORKING_OUTPUT_CSV = OUT / "working-output.csv"
VALIDATION_CSV = OUT / "validation-results.csv"
LOG_FILE = EVID / "test-log.txt"

INPUT_FIELDS = ["reset", "enable", "input_a", "input_b"]
ALL_FIELDS = ["case_id"] + INPUT_FIELDS + ["expected_output"]


# ----------------------------------------------------------------------------
# Logging helper: print to screen AND keep lines for evidence/test-log.txt
# ----------------------------------------------------------------------------
class Log:
    def __init__(self):
        self.lines = []

    def __call__(self, text=""):
        print(text)
        self.lines.append(text)

    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")


log = Log()


# ----------------------------------------------------------------------------
# The controller logic (reference model)
# ----------------------------------------------------------------------------
class InputError(ValueError):
    """Raised when an input is missing, empty or not a valid 0/1 value."""

    def __init__(self, problems):
        # problems = list of (field_name, message)
        self.problems = problems
        super().__init__("; ".join(f"{f}: {m}" for f, m in problems))

    @property
    def fields(self):
        return [f for f, _ in self.problems]


def parse_bit(field, raw):
    """Return 0 or 1. Raise a clear error for anything else (no silent defaults)."""
    if raw is None:
        raise InputError([(field, "missing (field not present in record)")])
    text = raw.strip()
    if text == "":
        raise InputError([(field, "empty value")])
    if text not in ("0", "1"):
        raise InputError([(field, f"invalid value {raw!r}, must be 0 or 1")])
    return int(text)


def controller(reset, enable, input_a, input_b):
    """
    Controller logic derived from the dataset:

        output = (NOT reset) AND enable AND input_a AND input_b

    - reset is active-high and has priority over everything else.
    - The output is 1 only when reset=0, enable=1, input_a=1 and input_b=1.
    """
    if reset == 1:
        return 0
    return enable & input_a & input_b


def read_record(record, check_expected=True):
    """Parse one CSV record. Collect ALL field problems, then raise once."""
    problems, values = [], {}
    fields = INPUT_FIELDS + (["expected_output"] if check_expected else [])
    for field in fields:
        try:
            values[field] = parse_bit(field, record.get(field))
        except InputError as err:
            problems.extend(err.problems)
    if problems:
        raise InputError(problems)
    return values


def run_record(record):
    """Return (observed_output, expected_output). Raises InputError if input is bad."""
    v = read_record(record)
    observed = controller(v["reset"], v["enable"], v["input_a"], v["input_b"])
    return observed, v["expected_output"]


# ----------------------------------------------------------------------------
# File helpers
# ----------------------------------------------------------------------------
def read_csv_text(path):
    """Read a CSV as text (so case_id like 'T01' stays text, nothing is converted)."""
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader), reader.fieldnames


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rule_text(reset, enable, a, b):
    """Plain-English reason for each truth-table row."""
    if reset == 1:
        return "reset=1: reset has priority, output forced to 0"
    if enable == 0:
        return "enable=0: controller disabled, output 0"
    if a == 1 and b == 1:
        return "reset=0, enable=1, input_a=1, input_b=1: output 1"
    return "enable=1 but input_a AND input_b = 0: output 0"


# ----------------------------------------------------------------------------
# Main steps
# ----------------------------------------------------------------------------
def main():
    log("=" * 78)
    log("SWYNEX VLSI Design Internship - Task 01 - Digital Controller: Specify Logic")
    log("Validation test log (generated by src/validate.py)")
    log("=" * 78)
    log(f"Run time (UTC) : {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"Python version : {platform.python_version()} ({platform.system()})")
    log(f"Project folder : {ROOT.name}")
    log("")

    # ---- Step 0: original input fingerprints ---------------------------------
    log("STEP 0: Original input files (read-only) and SHA-256 fingerprints")
    for p in (PRACTICE_CSV, DICTIONARY_CSV, TEMPLATE_CSV, SYNTHETIC_CSV):
        log(f"  {p.relative_to(ROOT)}  sha256={sha256(p)}")
    log("")

    records, header = read_csv_text(PRACTICE_CSV)
    dictionary, _ = read_csv_text(DICTIONARY_CSV)

    # ---- Step 1: dataset integrity checks ------------------------------------
    log("STEP 1: Dataset integrity checks")
    checks = []

    def check(name, ok, detail):
        checks.append(ok)
        log(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    dict_fields = [r["field"] for r in dictionary]
    check("Header matches data dictionary", header == dict_fields, f"header={header}")
    check("Record count is 16", len(records) == 16, f"found {len(records)}")
    check("Field count is 6", len(header) == 6, f"found {len(header)}")
    ids = [r["case_id"] for r in records]
    check("case_id values are unique", len(set(ids)) == len(ids), f"{ids[0]}..{ids[-1]}")

    combos, bad_cells = [], 0
    for r in records:
        try:
            v = read_record(r)
            combos.append(tuple(v[f] for f in INPUT_FIELDS))
        except InputError:
            bad_cells += 1
    check("All values in all records are 0 or 1", bad_cells == 0, f"{bad_cells} bad records")
    all_combos = set(itertools.product((0, 1), repeat=4))
    check("All 16 input combinations covered exactly once",
          sorted(combos) == sorted(all_combos), f"{len(set(combos))} unique combinations")
    log("")

    # ---- Step 2: truth table from the reference model ------------------------
    log("STEP 2: Truth table (from reference model, cross-checked with dataset)")
    log("  Logic: output = (NOT reset) AND enable AND input_a AND input_b")
    lookup = {}
    for r in records:
        v = read_record(r)
        lookup[tuple(v[f] for f in INPUT_FIELDS)] = (r["case_id"], v["expected_output"])

    tt_rows, tt_mismatch = [], 0
    log("  reset enable input_a input_b | output | dataset case | rule")
    for combo in itertools.product((0, 1), repeat=4):
        out = controller(*combo)
        case_id, dataset_expected = lookup[combo]
        if out != dataset_expected:
            tt_mismatch += 1
        tt_rows.append([*combo, out, case_id, rule_text(*combo)])
        log(f"    {combo[0]}      {combo[1]}      {combo[2]}       {combo[3]}    |   {out}    |"
            f" {case_id:<4}        | {rule_text(*combo)}")
    write_csv(TRUTH_TABLE_CSV,
              INPUT_FIELDS + ["output", "source_case_id", "rule"], tt_rows)
    log(f"  Truth-table rows that disagree with dataset expected_output: {tt_mismatch}")
    log(f"  Written: {TRUTH_TABLE_CSV.relative_to(ROOT)}")
    log("")

    # ---- Step 3: validate all 16 practice records -----------------------------
    log("STEP 3: Validate all 16 practice records (expected vs observed)")
    validation_rows = []   # rows for validation-results.csv
    working_rows = []      # rows for working-output.csv
    practice_pass = 0

    for r in records:
        observed, expected = run_record(r)
        ok = observed == expected
        practice_pass += ok
        status = "PASS" if ok else "FAIL"
        working_rows.append([r["case_id"], r["reset"], r["enable"], r["input_a"],
                             r["input_b"], r["expected_output"], observed, status])
        log(f"  [{r['case_id']}] reset={r['reset']} enable={r['enable']} "
            f"input_a={r['input_a']} input_b={r['input_b']} | "
            f"expected={expected} observed={observed} -> {status}")
    write_csv(WORKING_OUTPUT_CSV,
              ALL_FIELDS + ["observed_output", "result"], working_rows)
    log(f"  Practice records passed: {practice_pass}/{len(records)}")
    log(f"  Written: {WORKING_OUTPUT_CSV.relative_to(ROOT)}")
    log("")

    # Build the practice rows of validation-results.csv
    def practice_validation_row(test_id, label, case_id):
        w = next(x for x in working_rows if x[0] == case_id)
        inputs = f"reset={w[1]}, enable={w[2]}, input_a={w[3]}, input_b={w[4]}"
        return [test_id, f"{label} (practice record {case_id}: {inputs})",
                f"output={w[5]}", f"output={w[6]}", w[7],
                f"evidence/test-log.txt, STEP 3 line [{case_id}]; outputs/working-output.csv row {case_id}"]

    # ---- Step 4: normal / missing / invalid tests (template tests T01-T03) ----
    log("STEP 4: Template tests - normal, missing input, constraint violation")
    synthetic, _ = read_csv_text(SYNTHETIC_CSV)
    synth = {r["case_id"]: r for r in synthetic}

    # Expected results were decided BEFORE running (from the documented constraints):
    #   "OUTPUT n"   -> record is valid and the controller must give n
    #   "REJECT f"   -> record must be rejected and field f must be reported
    synthetic_expectations = {
        "S01": ("OUTPUT", 1, "Normal input, synthetic (all inputs valid, output 1)"),
        "S02": ("REJECT", "enable", "Missing/empty input: enable is empty"),
        "S03": ("REJECT", "input_a", "Constraint violation: input_a=2 (not 0 or 1)"),
        "S04": ("REJECT", "input_a", "Invalid input: input_a='abc' (text)"),
        "S05": ("OUTPUT", 0, "Reset priority: reset=1 with enable=a=b=1 gives output 0"),
        "S06": ("REJECT", "reset", "Missing input: reset is only whitespace"),
        "S07": ("REJECT", "input_a", "Invalid input: input_a='1.0' (not strictly 0 or 1)"),
        "S08": ("REJECT", "input_a", "Invalid input: input_a='-1' (negative)"),
        "S09": ("REJECT", "input_a", "Invalid input: input_a='x' (unknown/undefined logic level)"),
        "S10": ("REJECT", "expected_output", "Invalid dataset value: expected_output='2'"),
        "S11": ("REJECT", "input_b", "Missing input: record is short, input_b not present"),
    }

    def run_synthetic(case_id):
        kind, target, label = synthetic_expectations[case_id]
        rec = synth[case_id]
        shown = ", ".join(f"{f}={rec.get(f)!r}" for f in INPUT_FIELDS + ["expected_output"])
        expected_text = f"output={target}" if kind == "OUTPUT" else f"REJECTED (field: {target})"
        try:
            observed, _ = run_record(rec)
            observed_text = f"output={observed}"
            ok = kind == "OUTPUT" and observed == target
        except InputError as err:
            observed_text = f"REJECTED ({err})"
            ok = kind == "REJECT" and target in err.fields
        status = "PASS" if ok else "FAIL"
        log(f"  [{case_id}] {label}")
        log(f"        record  : {shown}")
        log(f"        expected: {expected_text}")
        log(f"        observed: {observed_text} -> {status}")
        return label, expected_text, observed_text, status, shown

    template_map = {"T01": None, "T02": "S02", "T03": "S03"}
    template_rows = []

    # T01: normal case taken from the real dataset (record T08, the only output=1 case)
    template_rows.append(practice_validation_row("T01", "Normal input", "T08"))
    log("  [T01] Normal input = practice record T08 (see STEP 3 line [T08])")
    for tid in ("T02", "T03"):
        sid = template_map[tid]
        label, exp, obs, status, shown = run_synthetic(sid)
        template_rows.append([tid, f"{label} (synthetic record {sid})", exp, obs, status,
                              f"evidence/test-log.txt, STEP 4 [{sid}]; data/synthetic-edge-cases.csv row {sid}; {shown}"])
    log("")

    # ---- Step 5: extra synthetic edge cases ---------------------------------
    log("STEP 5: Extra synthetic edge cases (data/synthetic-edge-cases.csv, labelled synthetic)")
    extra_rows = []
    for sid in synthetic_expectations:
        if sid in ("S02", "S03"):
            continue  # already reported as T02 / T03
        label, exp, obs, status, shown = run_synthetic(sid)
        extra_rows.append([sid, f"{label} (synthetic)", exp, obs, status,
                           f"evidence/test-log.txt, STEP 5 [{sid}]; data/synthetic-edge-cases.csv row {sid}; {shown}"])
    log("")

    # ---- Step 6: write validation-results.csv --------------------------------
    template_header = read_csv_text(TEMPLATE_CSV)[1]   # keep the template's columns
    practice_rows = [practice_validation_row(f"R{i:02d}", "Practice record check", r["case_id"])
                     for i, r in enumerate(records, start=1)]
    all_rows = template_rows + practice_rows + extra_rows
    write_csv(VALIDATION_CSV, template_header, all_rows)

    total = len(all_rows)
    passed = sum(1 for r in all_rows if r[4] == "PASS")
    failed = total - passed

    log("STEP 6: Summary")
    log(f"  Integrity checks passed     : {sum(checks)}/{len(checks)}")
    log(f"  Truth-table mismatches      : {tt_mismatch}")
    log(f"  Practice records passed     : {practice_pass}/16")
    log(f"  Template tests (T01-T03)    : {sum(1 for r in template_rows if r[4]=='PASS')}/3")
    log(f"  Extra synthetic edge cases  : {sum(1 for r in extra_rows if r[4]=='PASS')}/{len(extra_rows)}")
    log(f"  Rows in validation-results  : {total} ({passed} PASS, {failed} FAIL)")
    log(f"  Written: {VALIDATION_CSV.relative_to(ROOT)}")
    all_ok = failed == 0 and all(checks) and tt_mismatch == 0
    log(f"  OVERALL RESULT: {'ALL TESTS PASSED' if all_ok else 'SOME TESTS FAILED'}")
    log("=" * 78)

    log.save(LOG_FILE)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
