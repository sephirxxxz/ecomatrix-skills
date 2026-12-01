import csv
import io
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "scripts"))
from audit_figures import COLUMNS, audit


class FigureAuditTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "figures").mkdir()
        self.name = "figures/fig-01.png"
        self.asset = self.root / self.name
        shutil.copyfile(SKILL_DIR / "references/user/exemplars/ald-process-flat.png", self.asset)
        self.picture = f"![反应腔]({self.name})"
        self.caption = "*图 1 反应腔与真空泵*"
        self.figure = f"{self.picture}\n{self.caption}"
        self.good = f"# 报告\n\n## 排气\n\n从腔体排气。\n\n{self.figure}\n\n泵维持腔内压力。\n"

    def check(self, body, code, *messages, final=False):
        (self.root / "report.md").write_text(body, encoding="utf-8")
        output = io.StringIO()
        with redirect_stdout(output):
            result = audit(self.root, final=final)
        report = output.getvalue()
        self.assertEqual(result, code, report)
        for message in messages:
            self.assertIn(message, report)
        return report

    def write_old_plan(self, rows):
        plan = self.root / "_evidence/figure-plan.tsv"
        plan.parent.mkdir(exist_ok=True)
        with plan.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t")
            writer.writerow(COLUMNS)
            writer.writerows(rows)

    def write_review(self, rows):
        template = (SKILL_DIR / "templates/review.md").read_text(encoding="utf-8")
        content = template.replace("|  |  |  | 通过 / 需修订 / 未核 |", "\n".join(rows))
        path = self.root / "_evidence/review.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_report_alone_locates_images_for_visual_review(self):
        self.check(self.good, 0, "正文图片 1 处", "成图内容待审",
                   f"report.md:7 排气 / {self.name}", "上文摘录　从腔体排气。",
                   "图注　图 1 反应腔与真空泵", "下文摘录　泵维持腔内压力。")
        self.assertFalse((self.root / "_evidence").exists())

    def test_section_opening_figure_uses_following_prose(self):
        body = self.good.replace("从腔体排气。\n\n", "").replace(self.figure, self.picture + "\n\n" + self.caption)
        result = self.check(body, 0, "下文摘录　泵维持腔内压力。")
        self.assertNotIn("上文摘录", result)
        self.assertNotIn("下文摘录　图 1", result)

    def test_unfilled_positions(self):
        for marker in ["<!-- 配图 -->", "<!-- 配图：放大出口 -->", "<!--配图:出口-->"]:
            with self.subTest(marker=marker):
                self.check(self.good.replace(self.figure, marker), 1,
                           "正文图片 0 处", "report.md:7 排气 仍有配图标记")
        self.check(self.good + "\n<!-- 配图 -->", 1, "正文图片 1 处", "仍有配图标记")

    def test_markdown_examples_and_comments_are_not_figures(self):
        body = self.good.replace(self.figure,
            f"```md\n<!-- 配图 -->\n{self.figure}\n```\n\n"
            f"写法为 `<!-- 配图 -->`。\n\n<!--\n{self.figure}\n-->")
        self.check(body, 0, "正文图片 0 处")
        self.check(self.good.replace(self.figure, '<img src="figures/fig-01.png">'), 1, "Markdown 图片语法")

    def test_text_only_needs_no_exemption(self):
        self.check("# 简报\n\n只核对日期。", 0, "正文图片 0 处", final=True)

    def test_caption_belongs_to_standalone_image(self):
        self.check(self.good.replace(self.caption, ""), 1, "编号图注")
        self.check(self.good.replace(self.caption, "*图 2 排气*"), 1, "图号不符")
        self.check(self.good.replace(self.picture, "正文中" + self.picture), 1, "独占一行")

    def test_missing_corrupt_and_outside_assets(self):
        self.check(self.good.replace(self.name, "figures/missing.png"), 1, "图片缺失或无法解码")
        self.check(self.good.replace(self.name, "figures/../elsewhere.png"), 1, "相对路径")
        self.asset.write_bytes(b"not an image")
        self.check(self.good, 1, "无法解码")

    def test_repeated_image_cannot_fill_two_positions(self):
        self.check(self.good + "\n" + self.figure, 1, "正文引用 2 次")
        shutil.copyfile(self.asset, self.asset.with_name("fig-02.png"))
        self.check(self.good + "\n" + self.figure.replace("01.png", "02.png").replace("图 1", "图 2"),
                   1, "图片内容相同")

    def test_old_commitments_still_checked_without_registering_new_sections(self):
        self.write_old_plan([["排气", self.name, "从腔体排气", "从哪里排气？", "批注"]])
        self.check(self.good + "\n## 条件\n\n压力见表 1。", 0, "正文图片 1 处")
        self.check(self.good.replace(self.figure, ""), 1, "正文未引用此图", "从哪里排气")
        self.check(self.good.replace("从腔体排气。", "先校准压力表。"), 1, "位置不符")
        self.check(self.good.replace("从腔体排气。", "从腔体排气到真空泵。\n\n从腔体排气。"), 1, "多次出现")

    def test_new_figures_in_an_old_report_come_from_markdown(self):
        self.write_old_plan([["排气", "-", "-", "当时只有文字", "旧稿"]])
        self.check(self.good, 0, self.name, "成图内容待审")

    def test_final_requires_a_visual_observation_comparison_and_passing_verdict(self):
        self.check(self.good, 1, "缺少 review.md", final=True)
        self.write_review([])
        self.check(self.good, 1, "实际 0 条", final=True)
        for record in [f"| {self.name} | | 排气段 | 通过 |",
                       f"| {self.name} | 尾气箭头指向真空泵 | — | 通过 |"]:
            with self.subTest(record=record):
                self.write_review([record])
                self.check(self.good, 1, "缺少图上所见或与正文、证据的核对结果", final=True)
        for verdict in ["需修订", "未核"]:
            with self.subTest(verdict=verdict):
                self.write_review([f"| {self.name} | 图上为设备和管线 | 正文要求压力曲线 | {verdict} |"])
                self.check(self.good, 1, f"成图内容判定为「{verdict}」", final=True)

    def test_final_uses_current_report_images_and_review_template(self):
        row = f"| `{self.name}` | 尾气箭头从腔体指向真空泵 | 与排气段一致 | 通过 |"
        self.write_review([row])
        self.check(self.good, 0, "逐图审查记录待处理 0 项", final=True)
        self.check(self.good + "\n<!-- 配图 -->", 1, "仍有配图标记", final=True)
        self.write_review([row.replace(self.name, "figures/old.png")])
        self.check(self.good, 1, "实际 0 条", final=True)
        self.write_review([row, row])
        self.check(self.good, 1, "实际 2 条", final=True)


if __name__ == "__main__":
    unittest.main()
