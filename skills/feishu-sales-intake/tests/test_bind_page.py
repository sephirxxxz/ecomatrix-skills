import copy
import json
import unittest
from unittest.mock import patch

from scripts import bind_page as bp


PAGE = "pgeExample"
CUSTOMER = "示例项目"


def widgets():
    blocks = {name: {"type": "view", "widget_id": name,
                     "data_config": {"base_token": bp.MASTER, "table_name": name,
                                     "filter": bp.widget_filter(name, bp.TEMPLATE),
                                     "visible_fields": ["自定义字段"]}}
              for name in bp.DETAILS}
    blocks[bp.CARD] = {
        "type": "list", "sub_type": "card", "widget_id": "archive",
        "data_config": {"base_token": bp.MASTER, "table_name": bp.TABLE_NAME,
                        "fields": ["最新进展", "项目卡点"], "filter": bp.page_filter(bp.TEMPLATE)},
    }
    return blocks


class Bindings(unittest.TestCase):
    def setUp(self):
        self.template = widgets()
        self.target = copy.deepcopy(self.template)

    def plan(self):
        return bp.plan_bindings(self.template, self.target, PAGE)

    def test_change_only_page_filters(self):
        self.target[bp.CARD]["data_config"]["fields"].append("扩展字段")
        plan = self.plan()
        self.assertEqual(len(plan), 3)
        for name, _, config in plan:
            self.target[name]["data_config"] = config
            if name == bp.CARD:
                self.assertEqual(config["base_token"], bp.MASTER)
                self.assertEqual(config["filter"], bp.page_filter(PAGE))
                self.assertIn("扩展字段", config["fields"])
            else:
                self.assertEqual(config["base_token"], bp.MASTER)
                self.assertEqual(config["visible_fields"], ["自定义字段"])
                self.assertEqual(config["filter"]["conditions"][-1]["value"], PAGE)
                if name == "客户关键人情报":
                    self.assertEqual(config["filter"]["conditions"][0],
                                     {"field_name": "姓名", "operator": "isNotEmpty"})
        self.assertEqual(self.plan(), [])

    def test_reject_other_project_and_missing_filter(self):
        for value in (None, bp.page_filter("pgeOther")):
            self.target[bp.CARD]["data_config"]["filter"] = value
            with self.assertRaises(ValueError):
                self.plan()

    def test_reject_unrelated_detail_source(self):
        self.target["历史材料与版本"]["data_config"]["base_token"] = "other"
        with self.assertRaises(ValueError):
            self.plan()

    def test_reject_wrong_detail_filter_or_missing_name_guard(self):
        for condition in (bp.widget_filter("客户关键人情报", "pgeOther"), bp.page_filter(PAGE), None):
            self.target["客户关键人情报"]["data_config"]["filter"] = condition
            with self.assertRaises(ValueError):
                self.plan()

    @patch.object(bp, "base_call")
    def test_shared_view_id_blocks_write(self, api):
        pages = [{"page_id": bp.TEMPLATE}, {"page_id": PAGE}]
        api.return_value = {"page": {"widgets": [{"widget_id": "客户关键人情报"}]}}
        with self.assertRaisesRegex(ValueError, "重复"):
            bp.check_view_ids(pages, PAGE, self.plan())
        api.assert_called_once_with("+app-page-get", "--app-token", bp.APP, "--page-id", bp.TEMPLATE)
        api.return_value = {"page": {"widgets": [{"widget_id": "archive"}]}}
        bp.check_view_ids(pages, PAGE, self.plan())

    @patch.object(bp, "base_call")
    def test_missing_relation(self, api):
        api.return_value = {"fields": [{"name": "项目页标识", "type": "text"}]}
        with self.assertRaises(ValueError):
            bp.check_schema()

    def test_restart_updates_only_remaining_widget(self):
        for name in (bp.CARD, "历史材料与版本"):
            self.target[name]["data_config"]["filter"] = bp.widget_filter(name, PAGE)
        self.assertEqual([n for n, _, _ in self.plan()], ["客户关键人情报"])


class Records(unittest.TestCase):
    def setUp(self):
        self.row = {"客户项目": CUSTOMER, "汇总范围": ["在列"], "项目页标识": None, "项目入口": None}

    @patch.object(bp, "base_call")
    def test_duplicate_ids(self, api):
        api.return_value = {"has_more": False, "data": [[], []]}
        with self.assertRaises(ValueError):
            bp.ensure_row(CUSTOMER, PAGE, True)
        self.assertEqual(api.call_count, 1)

    @patch.object(bp, "base_call")
    @patch.object(bp, "find_rows")
    def test_dry_run_and_existing_page_do_not_write(self, find, api):
        find.side_effect = [[], [], [("rec1", dict(self.row, 项目页标识=PAGE))]]
        self.assertIsNone(bp.ensure_row(CUSTOMER, PAGE, False))
        self.assertEqual(bp.ensure_row(CUSTOMER, PAGE, True), "rec1")
        api.assert_not_called()

    @patch.object(bp, "base_call")
    @patch.object(bp, "find_rows")
    def test_do_not_claim_other_page_or_template(self, find, api):
        find.side_effect = [[], [("rec1", dict(self.row, 项目页标识="pgeOther"))],
                            [("rec2", dict(self.row, 汇总范围=["模板"]))]]
        for _ in range(2):
            with self.assertRaises(ValueError):
                bp.ensure_row(CUSTOMER, PAGE, True)
        api.assert_not_called()

    @patch.object(bp, "base_call")
    @patch.object(bp, "find_rows")
    def test_create_or_reuse_unbound_record(self, find, api):
        fields = {"fields": [{"name": name} for name in self.row]}
        link = f"[{CUSTOMER}](https://fa377mbw2gg.feishu.cn/app/{bp.APP}?pageId={PAGE})"
        updated = dict(self.row, 项目页标识=PAGE, 项目入口=link)
        for exists in (True, False):
            api.side_effect = [fields, {}]
            find.side_effect = [[], [("rec1", self.row)] if exists else [], [("rec1", updated)]]
            self.assertEqual(bp.ensure_row(CUSTOMER, PAGE, True), "rec1")
            args = api.call_args[0]
            self.assertEqual(args[0], "+record-upsert")
            self.assertIn(bp.TABLE, args)
            self.assertEqual("--record-id" in args, exists)
            expected = {"项目页标识": PAGE, "项目入口": link} if exists else updated
            self.assertEqual(json.loads(args[-1]), expected)


if __name__ == "__main__":
    unittest.main()
