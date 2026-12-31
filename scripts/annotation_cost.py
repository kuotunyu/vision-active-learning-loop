"""Paired sensitivity analysis for the published fixed-epoch experiment."""

import argparse
import math
import re
from pathlib import Path

REPORT = Path(__file__).resolve().parents[1] / "docs/results/2026-09-11-v0.2.1-training-rule.md"
SEEDS = (17, 29, 43)


def cells(section, prefix):
    matches = [line for line in section.splitlines() if line.startswith("| " + prefix + " |")]
    if len(matches) != 1:
        raise ValueError(f"Expected one row for {prefix}")
    return [cell.strip() for cell in matches[0].strip("|").split("|")]


def counts(section, key, size):
    rows = {}
    for seed, cell in zip(SEEDS, cells(section, key)[1:], strict=True):
        if not re.fullmatch(r"\d+ / \d+ / \d+", cell):
            raise ValueError("Invalid count triple")
        n, boxes, empty = map(int, cell.split(" / "))
        if n != size or empty > n or boxes < n - empty:
            raise ValueError("Inconsistent image counts")
        rows[seed] = boxes, empty
    return rows


def evaluate(report, box=1.0, negative=0.0, incremental=False):
    """Each image costs one unit. A negative image incurs an extra negative units."""
    if not all(math.isfinite(x) and x >= 0 for x in (box, negative)):
        raise ValueError("Costs must be finite and nonnegative")
    section = report.split("## 7. ", 1)[1].split("規則 A", 1)[0]
    scores = report.split("## 3. ", 1)[1].split("### 規則 A", 1)[0]
    if cells(section, "設定")[1:] != [f"seed {s}" for s in SEEDS]:
        raise ValueError("Unexpected seed order")
    if cells(scores, "arm")[5] != "20%":
        raise ValueError("Expected 20% score column")
    shared = counts(section, "shared-0.02", 46)
    data = {}
    for arm in ("random", "entropy", "margin"):
        for seed, (b, n) in counts(section, arm + "-0.20", 451).items():
            initial_b, initial_n = shared[seed]
            if not (0 <= n - initial_n <= 405 and b - initial_b >= 405 - (n - initial_n)):
                raise ValueError("Inconsistent incremental counts")
            if incremental:
                b, n = b - initial_b, n - initial_n
            score = float(cells(scores, f"{arm} | {seed}")[5])
            if not 0 <= score <= 1:
                raise ValueError("Invalid mAP")
            cost = (405 if incremental else 451) + box * b + negative * n
            if not math.isfinite(cost):
                raise ValueError("Cost overflow")
            data[arm, seed] = b, n, score, cost
    for arm in ("entropy", "margin"):
        for seed in SEEDS:
            b, n, score, cost = data[arm, seed]
            rb, rn, rs, rc = data["random", seed]
            if not (rn > n and b > rb):
                raise ValueError("Published break-even assumptions do not apply")
            yield arm, seed, score - rs, cost / rc, (b - rb) / (rn - n)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--box", type=float, default=1)
    parser.add_argument("--negative", type=float, default=0)
    parser.add_argument("--incremental", action="store_true")
    args = parser.parse_args()
    for arm, seed, delta, ratio, threshold in evaluate(
        REPORT.read_text(encoding="utf8"), args.box, args.negative, args.incremental
    ):
        print(f"{arm} {seed} delta={delta:+.4f} ratio={ratio:.3f} break_even_neg_per_box={threshold:.3f}")
