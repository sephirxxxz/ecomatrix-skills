import csv
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_figures import COLUMNS, audit


class FigureAuditTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "figures").mkdir()
        (self.root / "_evidence").mkdir()
        self.plan = self.root / "_evidence/figure-plan.tsv"
        self.slots = [
            ["甲", "figures/fig-01.png", "@节首", "对象在哪里？", "提纲"],
            ["乙", "figures/fig-02.png", "测量两端", "从哪里读数？", "读者批注"],
        ]
        self.write_plan(self.slots)
        for i, color in enumerate(["red", "green"], 1):
            Image.new("RGB", (2, 2), color).save(self.root / f"figures/fig-0{i}.png")
        self.one = "![结构](figures/fig-01.png)  \n*图 1 结构*"
        self.two = "![测量](figures/fig-02.png)  \n*图 2 读数*"
        self.good = f"# 报告\n\n## 甲\n\n{self.one}\n\n## 乙\n\n先测量两端。\n\n{self.two}\n"

    def write_plan(self, slots):
        with self.plan.open("w", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t")
            writer.writerow(COLUMNS)
            writer.writerows(slots)

    def check(self, body, code, counter, issue=""):
        (self.root / "report.md").write_text(body)
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(audit(self.root), code, output.getvalue())
        self.assertIn("配图位置 " + counter, output.getvalue())
        self.assertIn(issue, output.getvalue())

    def test_positions_and_caption(self):
        self.check(self.good, 0, "2/2")
        self.check(self.good.replace("先测量两端。", "先测量两端。\n\n另一段。"), 1, "1/2", "位置不符")
        self.check(self.good.replace("先测量两端。", "测量两端的电位。\n\n先测量两端。"), 1, "1/2", "多次出现")
        self.check(self.good.replace("*图 2 读数*", "*图 1 读数*"), 1, "1/2", "图号不符")
        self.check(self.good.replace(self.two, "正文中" + self.two), 1, "1/2", "独占一行")

    def test_only_first_figure_and_hidden_examples(self):
        self.check(self.good.replace(self.two, ""), 1, "1/2", "从哪里读数")
        for hidden in [f"```md\n{self.two}\n```", f"<!--\n{self.two}\n-->"]:
            with self.subTest(hidden=hidden):
                self.check(self.good.replace(self.two, hidden), 1, "1/2", "正文引用 0 次")

    def test_repeated_image_cannot_fill_two_positions(self):
        self.check(self.good.replace("fig-02.png", "fig-01.png"), 1, "0/2", "引用 2 次")
        Image.new("RGB", (2, 2), "red").save(self.root / "figures/fig-02.png", compress_level=0)
        self.check(self.good, 1, "0/2", "内容相同")

    def test_unreadable_asset(self):
        (self.root / "figures/fig-02.png").write_bytes(b"not an image")
        self.check(self.good, 1, "1/2", "无法解码")

    def test_unplanned_section_and_photo(self):
        self.write_plan(self.slots[:1])
        self.check(self.good, 1, "1/1", "未判定配图需求：乙")
        self.write_plan([self.slots[0], ["乙", "-", "-", "数字已列成表", "提纲"]])
        self.check(self.good, 1, "1/1", "未登记图片")
        self.check(self.good.replace(self.two, ""), 0, "1/1")

    def test_text_only_with_explicit_rationale(self):
        self.write_plan([["@开头", "-", "-", "读者只需日期", "范围说明"]])
        self.check("# 简报\n\n本节记录日期。", 0, "0/0")

    def test_legacy_missing_plan(self):
        self.plan.unlink()
        with self.assertRaises(FileNotFoundError):
            audit(self.root)


if __name__ == "__main__":
    unittest.main()
