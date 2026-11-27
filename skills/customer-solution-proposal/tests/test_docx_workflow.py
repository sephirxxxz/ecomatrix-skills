"""Regression tests for commercial proposal generation and release checks."""
import base64
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document

from scripts.build_docx import DEFAULT_TEMPLATE, render
from scripts.check_docx import check


class ProposalWorkflowTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.input_path = self.folder / "input.json"
        self.spec = {"title": "首期诊断", "version": "v1.0", "date": "2026-11-26",
                     "blocks": [{"type": "paragraph", "text": "试点范围由双方确认。"}]}

    def generate(self, filename="proposal.docx", template=DEFAULT_TEMPLATE):
        self.input_path.write_text(json.dumps(self.spec, ensure_ascii=False), encoding="utf-8")
        result = self.folder / filename
        render(self.input_path, template, result)
        return result

    def test_shared_value_updates_everywhere_without_disclosing_internal_basis(self):
        record = {"display": "4 周（建议）", "basis": "internal-only-evidence-location"}
        self.spec.update(customer="甲方", issuer="乙方", status="讨论稿", metrics={"cycle": record})
        ref = "{{metric:cycle}}"
        self.spec["blocks"] = [
            {"type": "paragraph", "text": ref},
            {"type": "table", "caption": "首期排期", "headers": ["成果", "建议周期"],
             "rows": [["诊断报告", ref]], "source": "排期估算", "note": ref, "column_weights": [1, 2]},
        ]
        for index, value in enumerate(("4 周（建议）", "6 周（建议）")):
            record["display"] = value
            path = self.generate(f"revision-{index}.docx")
            doc = Document(path)
            self.assertIn(value, [p.text for p in doc.paragraphs])
            self.assertIn("口径　" + value, doc.paragraphs[-1].text)
            self.assertEqual(doc.tables[0].cell(1, 1).text, value)
            self.assertGreater(doc.tables[0].cell(1, 1).width, doc.tables[0].cell(1, 0).width)
            self.assertEqual(doc.core_properties.content_status, "讨论稿")
            with ZipFile(path) as package:
                for name in package.namelist():
                    if name.endswith(".xml"):
                        self.assertNotIn(record["basis"].encode(), package.read(name))
            self.assertEqual(check(path, "v1.0", numbered_captions=True), [])

    def test_invalid_source_cannot_publish_or_replace_a_delivered_version(self):
        original = self.generate()
        original_bytes = original.read_bytes()
        with self.assertRaises(FileExistsError):
            self.generate()
        self.assertEqual(original.read_bytes(), original_bytes)
        self.spec["blocks"][0]["text"] = "{{metric:unconfirmed}}"
        with self.assertRaisesRegex(ValueError, "unconfirmed"):
            self.generate("invalid.docx")
        self.assertFalse((self.folder / "invalid.docx").exists())
        self.input_path.write_text('{"metrics":{"cycle":{},"cycle":{}}}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "cycle"):
            render(self.input_path, DEFAULT_TEMPLATE, self.folder / "duplicate.docx")
        self.assertFalse((self.folder / "duplicate.docx").exists())

    def test_filled_customer_cover_is_used_once_and_stale_cover_is_rejected(self):
        template = self.folder / "cover.docx"
        doc = Document(DEFAULT_TEMPLATE)
        marker = doc.paragraphs[0]
        marker.insert_paragraph_before(self.spec["title"], style="Title")
        marker.insert_paragraph_before("v1.0　｜　2026-11-26", style="Subtitle")
        marker.insert_paragraph_before("客户甲　出具单位乙")
        doc.add_paragraph("附录保留的历史版本 v0.9")
        doc.save(template)
        self.spec.update(customer="客户甲", issuer="单位乙")
        result = self.generate(template=template)
        paragraphs = [p.text for p in Document(result).paragraphs]
        self.assertEqual(paragraphs.count(self.spec["title"]), 1)
        self.assertEqual(paragraphs[-1], "附录保留的历史版本 v0.9")
        self.assertEqual(check(result, "v1.0"), [])
        self.spec["version"] = "v1.1"
        self.spec["use_template_cover"] = True
        with self.assertRaisesRegex(ValueError, "模板封面"):
            self.generate("stale.docx", template=template)

    def test_detects_stale_cover_even_with_valid_version_in_history_and_properties(self):
        self.spec["blocks"][0]["text"] = "本次 v1.0 承接 v0.9。"
        path = self.generate()
        doc = Document(path)
        doc.paragraphs[1].text = "v1.01　｜　2026-11-26"
        footer = doc.sections[0].footer.paragraphs[0]
        footer.add_run("　文档版本：v0.9　")
        footer.add_run("{{cli")
        footer.add_run("ent}}")
        doc.save(path)
        issues = check(path, "v1.0")
        self.assertTrue(any("封面版本行" in i for i in issues))
        self.assertTrue(any("footer" in i and "占位符" in i for i in issues))
        self.assertTrue(any("footer" in i and "v0.9" in i for i in issues))

    def test_agreement_and_its_source_proposal_have_independent_cover_versions(self):
        doc = Document(DEFAULT_TEMPLATE)
        marker = doc.paragraphs[0]
        marker.insert_paragraph_before(self.spec["title"], style="Title")
        own_version = marker.insert_paragraph_before("文档版本：v0.8")
        source = marker.insert_paragraph_before("依据《项目主方案》版本 v1.0")
        marker.insert_paragraph_before(self.spec["date"])
        template = self.folder / "agreement-template.docx"
        doc.save(template)
        with self.assertRaisesRegex(ValueError, "封面标注版本 v0.8"):
            self.generate("stale.docx", template=template)
        own_version.text = ""
        doc.save(template)
        with self.assertRaisesRegex(ValueError, "模板封面未找到完整版本"):
            self.generate("source-only.docx", template=template)

        own_version.text = "文档版本：v1.0"
        source.text = "依据《项目主方案》版本 v1.4"
        doc.save(template)
        self.spec["blocks"] = [
            {"type": "heading", "level": 1, "text": "已签协议摘录"},
            {"type": "paragraph", "text": "文档版本：v0.7"},
        ]
        result = self.generate(template=template)
        self.assertEqual(check(result, "v1.0"), [])
        edited = Document(result)
        edited.paragraphs[1].text = "文档版本：v0.8"
        edited.paragraphs[2].text = "依据《项目主方案》版本 v1.0"
        edited.save(result)
        self.assertTrue(any("封面标注版本 v0.8" in issue for issue in check(result, "v1.0")))
        edited.paragraphs[1].text = ""
        edited.save(result)
        self.assertTrue(any("未找到完整版本" in issue for issue in check(result, "v1.0")))

    def test_cited_version_in_plain_body_after_generated_cover(self):
        self.spec["blocks"] = [
            {"type": "paragraph", "text": "所据试点协议摘要"},
            {"type": "paragraph", "text": "文档版本：v0.7"},
        ]
        self.assertEqual(check(self.generate(), self.spec["version"]), [])

    def test_checks_independent_figure_and_table_sequences(self):
        # A one-pixel image exercises actual Word drawing relationships.
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0l"
                               "EQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=")
        (self.folder / "figure.png").write_bytes(png)
        self.spec["blocks"] = [
            {"type": "image", "path": "figure.png", "width_cm": 1, "caption": "输入输出"},
            {"type": "table", "caption": "范围", "headers": ["成果"], "rows": [["报告"]]},
        ]
        path = self.generate()
        self.assertEqual(check(path, numbered_captions=True), [])
        doc = Document(path)
        doc.paragraphs[-1].text = "表 2　范围"
        doc.save(path)
        self.assertTrue(any("题注次序" in i for i in check(path, numbered_captions=True)))
