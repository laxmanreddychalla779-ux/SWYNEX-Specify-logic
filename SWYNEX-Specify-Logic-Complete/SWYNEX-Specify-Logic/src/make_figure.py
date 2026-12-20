#!/usr/bin/env python3
"""
Creates evidence/output.png (1920x1080, LinkedIn-friendly) from the REAL result files:
  outputs/working-output.csv and outputs/validation-results.csv
Run  python src/validate.py  first.   Needs: matplotlib
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle, Wedge

ROOT = Path(__file__).resolve().parent.parent
OUT_PNG = ROOT / "evidence" / "output.png"

BG, PANEL, INK, MUTED = "#0B1220", "#121B2E", "#F1F5F9", "#94A3B8"
BLUE, GREEN, RED, ROW_A, ROW_B = "#3B82F6", "#22C55E", "#EF4444", "#16213A", "#101A30"


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


work = read(ROOT / "outputs" / "working-output.csv")
valid = read(ROOT / "outputs" / "validation-results.csv")
rec_pass = sum(r["result"] == "PASS" for r in work)
tot_pass = sum(r["pass_fail"] == "PASS" for r in valid)
tmpl_pass = sum(r["pass_fail"] == "PASS" for r in valid if r["test_id"] in ("T01", "T02", "T03"))

fig = plt.figure(figsize=(12, 6.75), dpi=160, facecolor=BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 192)
ax.set_ylim(0, 108)
ax.axis("off")


def box(x, y, w, h, color=PANEL, r=1.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=color, ec="none"))


# ---- header -------------------------------------------------------------
ax.text(6, 100, "SWYNEX VLSI DESIGN INTERNSHIP  |  TASK 01", color=BLUE, fontsize=11,
        fontweight="bold", va="center")
ax.text(6, 93, "Digital Controller: Specify Logic", color=INK, fontsize=27,
        fontweight="bold", va="center")
ax.text(6, 87.2, "Truth table + Python validation of 16 practice records (synthetic data)",
        color=MUTED, fontsize=12, va="center")

# ---- truth table (left) -------------------------------------------------
tx, ty_top, row_h = 6, 82, 4.35
cols = [("CASE", 6, "left"), ("RST", 24, "center"), ("EN", 36, "center"), ("A", 47, "center"),
        ("B", 58, "center"), ("EXPECTED", 74, "center"), ("OBSERVED", 92, "center"),
        ("RESULT", 108, "center")]
box(tx - 2, 7.5, 117, 76, PANEL)
for name, cx, ha in cols:
    ax.text(cx, ty_top - 1, name, color=MUTED, fontsize=8.5, fontweight="bold",
            ha=ha, va="center")
for i, r in enumerate(work):
    y = ty_top - 4.2 - i * row_h
    hit = r["observed_output"] == "1"
    ax.add_patch(Rectangle((tx - 1, y - row_h / 2 + 0.25), 115, row_h - 0.5,
                           fc="#0E3B2E" if hit else (ROW_A if i % 2 == 0 else ROW_B), ec="none"))
    vals = [r["case_id"], r["reset"], r["enable"], r["input_a"], r["input_b"],
            r["expected_output"], r["observed_output"]]
    for (name, cx, ha), v in zip(cols, vals):
        bold = name in ("EXPECTED", "OBSERVED")
        color = GREEN if (bold and v == "1") else INK
        ax.text(cx, y, v, color=color, fontsize=9.5, family="monospace",
                fontweight="bold" if bold else "normal", ha=ha, va="center")
    ok = r["result"] == "PASS"
    ax.text(108, y, r["result"], color=GREEN if ok else RED, fontsize=9, fontweight="bold",
            ha="center", va="center")

# ---- right column: KPI cards -------------------------------------------
rx = 126
cards = [(f"{rec_pass}/{len(work)}", "practice records\nmatched expected_output"),
         (f"{tmpl_pass}/3", "template tests passed\nnormal, missing, invalid"),
         (f"{tot_pass}/{len(valid)}", "total validation rows\npassed with evidence")]
for i, (big, small) in enumerate(cards):
    x = rx + i * 22.3
    box(x, 66, 21, 17, PANEL)
    ax.text(x + 10.5, 77.2, big, color=GREEN, fontsize=19, fontweight="bold",
            ha="center", va="center")
    ax.text(x + 10.5, 70.2, small, color=MUTED, fontsize=7.6, ha="center", va="center",
            linespacing=1.3)

# ---- right column: logic equation + gate -----------------------------------
box(rx, 7.5, 64.6, 55.5, PANEL)
ax.text(rx + 3, 56, "CONTROLLER LOGIC", color=BLUE, fontsize=9, fontweight="bold", va="center")
ax.text(rx + 3, 49.5, "Y = (NOT reset) AND enable AND A AND B", color=INK, fontsize=11,
        family="monospace", fontweight="bold", va="center")
ax.text(rx + 3, 44.5, "Output is 1 only when reset=0, enable=1, A=1, B=1",
        color=MUTED, fontsize=8.6, va="center")

# AND gate with an inverted (bubble) reset input
gx, gy, gh = rx + 30, 13.5, 24            # gate left x, bottom y, height
ax.add_patch(Polygon([(gx, gy), (gx + 9, gy), (gx + 9, gy + gh), (gx, gy + gh)],
                     closed=True, fc="#1E3A8A", ec=BLUE, lw=1.6))
ax.add_patch(Wedge((gx + 9, gy + gh / 2), gh / 2, -90, 90, fc="#1E3A8A", ec=BLUE, lw=1.6))
ax.text(gx + 6.5, gy + gh / 2, "AND", color=INK, fontsize=10, fontweight="bold",
        ha="center", va="center")
ys = [gy + gh * f for f in (0.86, 0.62, 0.38, 0.14)]
for name, y in zip(["reset", "enable", "input_a", "input_b"], ys):
    ax.text(rx + 3, y, name, color=INK, fontsize=9, family="monospace", va="center")
    x_end = gx - 1.6 if name == "reset" else gx
    ax.plot([rx + 17, x_end], [y, y], color=MUTED, lw=1.3)
ax.add_patch(Circle((gx - 0.8, ys[0]), 0.8, fc=BG, ec=BLUE, lw=1.5))
ax.plot([gx + 9 + gh / 2, gx + 9 + gh / 2 + 6], [gy + gh / 2] * 2, color=MUTED, lw=1.3)
ax.text(gx + 9 + gh / 2 + 7, gy + gh / 2, "Y", color=GREEN, fontsize=13,
        fontweight="bold", va="center")
ax.text(rx + 3, 9.8, "Bubble = reset is active-high and overrides all other inputs",
        color=MUTED, fontsize=7.8, va="center")

# ---- footer -------------------------------------------------------------
ax.text(6, 3.6, "Synthetic practice data  |  Python reference model  |  "
        "Results generated by src/validate.py (see evidence/test-log.txt)",
        color=MUTED, fontsize=8.5, va="center")

OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_PNG, dpi=160, facecolor=BG)
print(f"Written: {OUT_PNG.relative_to(ROOT)}")
