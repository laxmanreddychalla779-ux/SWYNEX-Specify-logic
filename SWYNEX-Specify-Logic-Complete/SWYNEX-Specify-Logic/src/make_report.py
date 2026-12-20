#!/usr/bin/env python3
"""
Creates docs/project-report.pdf from the REAL result files.
Run  python src/validate.py  and  python src/make_figure.py  first.   Needs: reportlab
"""
import csv
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "docs" / "project-report.pdf"


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


truth = read(ROOT / "outputs" / "truth-table.csv")
work = read(ROOT / "outputs" / "working-output.csv")
valid = read(ROOT / "outputs" / "validation-results.csv")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontSize=20, textColor=colors.HexColor("#0B1220"), spaceAfter=4)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=13, textColor=colors.HexColor("#1D4ED8"),
                    spaceBefore=12, spaceAfter=4)
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontSize=9.5, leading=13)
SMALL = ParagraphStyle("S", parent=BODY, fontSize=7.5, leading=9.5)
CODE = ParagraphStyle("C", parent=BODY, fontName="Courier-Bold", fontSize=10, leading=14,
                      backColor=colors.HexColor("#F1F5F9"), borderPadding=5)


def bullets(items):
    return ListFlowable([ListItem(Paragraph(t, BODY), leftIndent=12) for t in items],
                        bulletType="bullet", start="-", leftIndent=12)


def table(data, widths, small=False, hl_col=None):
    t = Table(data, colWidths=widths, repeatRows=1)
    style = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1220")),
             ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
             ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
             ("FONTSIZE", (0, 0), (-1, -1), 7.5 if small else 8.5),
             ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")])]
    return t.setStyle(TableStyle(style)) or t


story = []
story += [Paragraph("Digital Controller: Specify Logic", H1),
          Paragraph("SWYNEX Technologies VLSI Design Internship - Curriculum V2 - Task 01 - Project Report", BODY),
          Paragraph("All data in this project is synthetic practice data.", BODY)]

story += [Paragraph("1. Objective", H2),
          bullets(["Write the truth table of the digital controller.",
                   "Write the clock and reset assumptions.",
                   "Validate all 16 supplied practice records with a Python script.",
                   "Test a normal case, a missing-input case and a constraint-violation case."])]

story += [Paragraph("2. Inputs", H2),
          bullets(["<b>data/practice-data.csv</b>: 16 records, 6 fields (case_id, reset, enable, input_a, input_b, expected_output). Not modified.",
                   "<b>data/data-dictionary.csv</b>: field names and meaning. Not modified.",
                   "<b>data/validation-template.csv</b>: columns used for validation-results.csv. Not modified.",
                   "<b>data/synthetic-edge-cases.csv</b>: 11 synthetic records added by this project for missing and invalid input tests."])]

story += [Paragraph("3. Logic derived from the dataset", H2),
          Paragraph("output = (NOT reset) AND enable AND input_a AND input_b", CODE),
          Spacer(1, 4),
          bullets(["Output is 1 only for reset=0, enable=1, input_a=1, input_b=1 (record T08).",
                   "reset=1 gives output 0 in all 8 reset records (T09 to T16), including T16 where all other inputs are 1. So reset has priority.",
                   "All other records give output 0.",
                   "The model matches expected_output in all 16 records."])]

hdr = ["reset", "enable", "input_a", "input_b", "output", "case", "rule"]
rows = [hdr] + [[r["reset"], r["enable"], r["input_a"], r["input_b"], r["output"],
                 r["source_case_id"], Paragraph(r["rule"], SMALL)] for r in truth]
story += [PageBreak(), Paragraph("4. Truth table", H2),
          table(rows, [14*mm, 14*mm, 15*mm, 15*mm, 14*mm, 12*mm, 88*mm], small=True)]

story += [Paragraph("5. Clock and reset assumptions", H2),
          Paragraph("The dataset has no clock column and no timing information. "
                    "The points below are <b>assumptions</b>, not facts from the dataset.", BODY),
          Spacer(1, 3),
          bullets(["<b>Clock (assumed):</b> the controller is described by its steady-state input-to-output function. "
                   "Each record is treated as one set of input values that is stable when sampled (for a clocked version: at one rising clock edge).",
                   "<b>Reset polarity (derived from data):</b> active-high. reset=1 forces output 0.",
                   "<b>Reset priority (derived from data):</b> reset overrides enable, input_a and input_b (record T16).",
                   "<b>Reset type (assumed):</b> synchronous, applied at the clock edge. The dataset cannot show if reset is synchronous or asynchronous.",
                   "<b>Enable (derived from data):</b> enable=0 gives output 0 when reset=0.",
                   "<b>Logic levels:</b> only 0 and 1 are valid. Empty, missing, text, numbers other than 0/1, and unknown levels such as x are rejected with a clear message. No value is replaced silently.",
                   "<b>Documented constraint used for the violation test:</b> every input must be exactly 0 or 1."])]

story += [Paragraph("6. Validation method", H2),
          bullets(["src/validate.py reads the CSV files as text (case_id stays text such as T01).",
                   "Expected results for the synthetic tests were written in the script before it ran.",
                   "Each test records expected, observed, PASS/FAIL and evidence (file and log tag).",
                   "A test is PASS only if the observed result equals the expected result."])]

tmpl = [["test_id", "test case", "expected", "observed", "result"]]
for r in valid:
    if r["test_id"] in ("T01", "T02", "T03"):
        tmpl.append([r["test_id"], Paragraph(r["test_case"], SMALL), Paragraph(r["expected"], SMALL),
                     Paragraph(r["observed"], SMALL), r["pass_fail"]])
story += [KeepTogether([Paragraph("7. Results", H2), Paragraph("<b>Template tests (T01 to T03)</b>", BODY), Spacer(1, 3),
          table(tmpl, [12*mm, 62*mm, 34*mm, 52*mm, 12*mm], small=True)]), Spacer(1, 6)]

rec_pass = sum(r["result"] == "PASS" for r in work)
tot_pass = sum(r["pass_fail"] == "PASS" for r in valid)
extra = [r for r in valid if r["test_id"].startswith("S")]
story += [bullets([f"Practice records: <b>{rec_pass}/{len(work)}</b> passed (outputs/working-output.csv).",
                   f"Extra synthetic edge cases: <b>{sum(r['pass_fail']=='PASS' for r in extra)}/{len(extra)}</b> passed.",
                   f"All rows in validation-results.csv: <b>{tot_pass}/{len(valid)}</b> passed.",
                   "Full evidence: evidence/test-log.txt."])]

ex = [["test_id", "test case", "expected", "observed", "result"]]
for r in extra:
    ex.append([r["test_id"], Paragraph(r["test_case"].replace(" (synthetic)", ""), SMALL),
               Paragraph(r["expected"], SMALL), Paragraph(r["observed"], SMALL), r["pass_fail"]])
story += [Spacer(1, 6), Paragraph("<b>Extra synthetic edge cases</b>", BODY), Spacer(1, 3),
          table(ex, [12*mm, 62*mm, 34*mm, 52*mm, 12*mm], small=True)]

story += [KeepTogether([Paragraph("8. Output visualization", H2),
          Image(str(ROOT / "evidence" / "output.png"), width=174*mm, height=174*mm * 1080 / 1920)])]

story += [Paragraph("9. Limitations", H2),
          bullets(["The dataset has no clock, so no timing, setup/hold or multi-cycle behavior is tested.",
                   "Synchronous reset is an assumption; asynchronous reset is not ruled out by the data.",
                   "The model is a Python reference model. No HDL (Verilog/VHDL) or simulator was used in this task.",
                   "The dataset covers all 16 input combinations once. Behavior for other inputs is only tested through the synthetic cases.",
                   "The expected results for synthetic tests were decided by this project from the documented constraints; they are not part of the supplied dataset."])]

story += [Paragraph("10. How to reproduce", H2),
          bullets(["pip install -r requirements.txt",
                   "python src/validate.py",
                   "python src/make_figure.py",
                   "python src/make_report.py"])]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(18*mm, 10*mm, "SWYNEX VLSI Design Internship - Task 01 - Specify Logic - synthetic practice data")
    canvas.drawRightString(A4[0] - 18*mm, 10*mm, f"Page {doc.page}")
    canvas.restoreState()


PDF.parent.mkdir(parents=True, exist_ok=True)
SimpleDocTemplate(str(PDF), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=16*mm,
                  bottomMargin=18*mm, title="Digital Controller - Specify Logic - Project Report",
                  author="SWYNEX VLSI Design Internship Task 01").build(story, onFirstPage=footer, onLaterPages=footer)
print(f"Written: {PDF.relative_to(ROOT)}")
