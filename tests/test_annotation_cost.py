import unittest

from scripts.annotation_cost import REPORT, evaluate

SOURCE = REPORT.read_text(encoding="utf8")


class CostTests(unittest.TestCase):
    def test_shared_start_and_score(self):
        full = list(evaluate(SOURCE))
        added = list(evaluate(SOURCE, incremental=True))
        self.assertEqual(len(full), 6)
        self.assertAlmostEqual(full[0][3], (451 + 565) / (451 + 319))
        self.assertAlmostEqual(added[0][3], (405 + 565 - 29) / (405 + 319 - 29))
        self.assertAlmostEqual(full[0][2], .0412 - .0292)
        self.assertAlmostEqual(added[0][4], 246 / 74)

    def test_break_even_and_published_table(self):
        table = (REPORT.parent / "annotation-cost.md").read_text(encoding="utf8")
        for i, (full, added, slow) in enumerate(zip(
            evaluate(SOURCE), evaluate(SOURCE, incremental=True), evaluate(SOURCE, .25, 1),
            strict=True,
        )):
            arm, seed, delta, ratio, point = full
            self.assertEqual(point, added[4])
            self.assertGreater(added[3], ratio)
            self.assertGreater(ratio, 1)
            self.assertLess(slow[3], 1)
            for mode in (True, False):
                self.assertAlmostEqual(list(evaluate(SOURCE, 1, point, mode))[i][3], 1)
            self.assertIn(
                f"| {arm} | {seed} | {delta:+.4f} | {ratio:.3f} | {added[3]:.3f} | "
                f"{point:.3f} | {slow[3]:.3f} |", table
            )

    def test_invalid_costs_and_inputs(self):
        for value in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                list(evaluate(SOURCE, value))
        for old, new in (("451 / 565 / 191", "451 / 2 / 191"),
                         ("| 設定 | seed 17 |", "| 設定 | seed 18 |"),
                         ("| shared-0.02 | 46 / 29", "| shared-0.02 | 45 / 29")):
            with self.assertRaises(ValueError):
                list(evaluate(SOURCE.replace(old, new)))
