#!/usr/bin/env python3
"""Bind the three project widgets to shared tables filtered by the same page ID."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import re
import subprocess
import sys
import time


APP = "Demibe9eqax6z2szUeFcHTSFnbd"
TEMPLATE = "pge21RtnZAgYnCy4"
MASTER = "TZMzbwkvfan3uYsLluWcMhoPnvb"
TABLE = "tblk6mkn8lSkY9xu"
TABLE_NAME = "项目推进总表"
CARD = "项目档案"
DETAILS = {"历史材料与版本", "客户关键人情报"}
MASTER_ARGS = ("--base-token", MASTER, "--table-id", TABLE)


def base_call(command, *args):
    proc = subprocess.run(
        ["lark-cli", "base", command, "--as", "user", *args],
        capture_output=True, text=True, timeout=60,
    )
    result = json.loads(proc.stdout or proc.stderr)
    if proc.returncode or not result.get("ok"):
        raise ValueError(f"{command}: {result.get('error', result)}")
    return result["data"]


def page_widgets(page_id, expected_name):
    page = base_call("+app-page-get", "--app-token", APP, "--page-id", page_id)["page"]
    if page["name"] != expected_name:
        raise ValueError(f"页面名称应为 {expected_name}，实际为 {page['name']}")

    def detail(widget):
        return base_call(
            "+app-block-get", "--app-token", APP, "--page-id", page_id,
            "--block-id", widget["widget_id"],
        )["block"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        blocks = {b["name"]: b for b in pool.map(detail, page["widgets"])}
    if not blocks or len(blocks) != len(page["widgets"]):
        raise ValueError(f"{expected_name} 的组件为空或包含同名组件")
    return blocks


def page_filter(page_id):
    return {"conjunction": "and", "conditions": [
        {"field_name": "项目页标识", "operator": "is", "value": page_id}
    ]}


def widget_filter(name, page_id):
    result = page_filter(page_id)
    if name == "客户关键人情报":
        result["conditions"].insert(0, {"field_name": "姓名", "operator": "isNotEmpty"})
    return result


def plan_bindings(template, target, page_id):
    if set(template) != DETAILS | {CARD} or set(template) != set(target):
        raise ValueError("页面栏目与华东模板不一致，请核对副本")
    plan = []
    for name, original in template.items():
        block = target[name]
        table = TABLE_NAME if name == CARD else name
        for item in (original, block):
            config = item["data_config"]
            if config.get("base_token") != MASTER or config.get("table_name") != table:
                raise ValueError(f"{name} 未使用共享库中的{table}")
            if name == CARD:
                if (item["type"], item.get("sub_type")) != ("list", "card"):
                    raise ValueError("项目档案应为卡片")
            elif item["type"] != "view":
                raise ValueError(f"{name} 应为原生视图")
        source_filter = widget_filter(name, TEMPLATE)
        if original["data_config"].get("filter") != source_filter:
            raise ValueError(f"华东模板的{name}筛选已变化")
        current = block["data_config"]
        expected = dict(current, filter=widget_filter(name, page_id))
        if current == expected:
            continue
        if current.get("filter") != source_filter:
            raise ValueError(f"{name} 已有其他项目或额外筛选，请核对归属")
        plan.append((name, block["widget_id"], expected))
    return plan


def check_view_ids(pages, page_id, plan):
    # Copied views can share an ID. Updating such an ID can change a different page.
    pending = {wid for name, wid, _ in plan if name in DETAILS}
    if not pending:
        return
    others = [p["page_id"] for p in pages if p["page_id"] != page_id]

    def conflicts(pid):
        page = base_call("+app-page-get", "--app-token", APP, "--page-id", pid)["page"]
        return any(w["widget_id"] in pending for w in page["widgets"])

    with ThreadPoolExecutor(max_workers=4) as pool:
        if any(pool.map(conflicts, others)):
            raise ValueError("资料组件编号与其他页面重复。请在新页面内分别复制关键人和材料组件，"
                             "保留新副本并移除本页原组件，再重试。")


def check_schema():
    for name in sorted(DETAILS):
        fields = base_call("+field-list", "--base-token", MASTER, "--table-id", name)["fields"]
        schema = {f["name"]: f for f in fields}
        link = schema.get("关联项目", {})
        if (schema.get("项目页标识", {}).get("type") != "text"
                or link.get("type") != "link" or link.get("link_table") != TABLE):
            raise ValueError(f"{name} 缺少项目页标识或未正确关联项目推进总表")


def find_rows(field, value):
    match = {"logic": "and", "conditions": [[field, "==", value]]}
    result = base_call("+record-list", *MASTER_ARGS, "--format", "json", "--limit", "2",
                       "--field-id", "客户项目", "--field-id", "项目页标识",
                       "--field-id", "汇总范围", "--field-id", "项目入口",
                       "--filter-json", json.dumps(match, ensure_ascii=False))
    if result["has_more"] or len(result["data"]) > 1:
        raise ValueError(f"主表中有多条相同的{field}，请先核对记录")
    if len(result["record_id_list"]) != len(result["data"]):
        raise ValueError("无法确认主表记录编号")
    return [(rid, dict(zip(result["fields"], row)))
            for rid, row in zip(result["record_id_list"], result["data"])]


def ensure_row(customer, page_id, apply):
    matches = find_rows("项目页标识", page_id)
    if matches:
        rid, row = matches[0]
        if row["汇总范围"] != ["在列"]:
            raise ValueError("该页关联的是模板或已移出的记录，请核对原记录")
        return rid
    matches = find_rows("客户项目", customer)
    if matches:
        rid, row = matches[0]
        if row["项目页标识"] or row["项目入口"] or row["汇总范围"] != ["在列"]:
            raise ValueError("同名记录已有归属或不在总览中，请核对项目")
    print(("绑定已有主表记录" if matches else "新增主表记录") + f" · {customer}")
    if not apply:
        return None
    fields = {f["name"] for f in base_call("+field-list", *MASTER_ARGS)["fields"]}
    if not {"客户项目", "项目页标识", "项目入口", "汇总范围"} <= fields:
        raise ValueError("项目主表缺少名称或绑定字段")
    label = customer.replace("[", "【").replace("]", "】").replace("\n", " ")
    patch = {"项目页标识": page_id,
             "项目入口": f"[{label}](https://fa377mbw2gg.feishu.cn/app/{APP}?pageId={page_id})"}
    args = ["--record-id", rid] if matches else []
    if not matches:
        patch.update({"客户项目": customer, "汇总范围": ["在列"]})
    base_call("+record-upsert", *MASTER_ARGS, *args, "--json", json.dumps(patch, ensure_ascii=False))
    for delay in (0, 1, 2, 4):
        time.sleep(delay)
        found = find_rows("项目页标识", page_id)
        if (found and found[0][1]["客户项目"] == customer and found[0][1]["汇总范围"] == ["在列"]
                and found[0][1]["项目入口"] == patch["项目入口"]):
            if matches and found[0][0] != rid:
                raise ValueError("主表记录编号不一致")
            return found[0][0]
    raise ValueError("主表写入后尚未回读到对应记录，请先查重再继续")


def bind(customer, page_id, apply):
    if (page_id == TEMPLATE or not re.fullmatch(r"pge[A-Za-z0-9]+", page_id)
            or not customer.strip() or customer == "华东某化工"):
        raise ValueError("目标必须是客户的页面副本")
    app = base_call("+app-get", "--app-token", APP)
    page_ids = {p["page_id"] for p in app["pages"]}
    if not {TEMPLATE, page_id} <= page_ids or MASTER not in app["ref"]:
        raise ValueError("请核对销售管道中的页面和共享库")
    check_schema()
    template = page_widgets(TEMPLATE, "华东某化工")
    target = page_widgets(page_id, customer)
    plan = plan_bindings(template, target, page_id)
    check_view_ids(app["pages"], page_id, plan)
    rid = ensure_row(customer, page_id, apply)
    print(f"{customer} · 主表记录 {rid or '待绑定'} · 需要绑定 {len(plan)} 个栏目", flush=True)
    for name, widget_id, config in plan:
        if apply:
            base_call(
                "+app-block-update", "--app-token", APP, "--page-id", page_id,
                "--block-id", widget_id, "--no-validate",
                "--data-config", json.dumps(config, ensure_ascii=False),
            )
        print(f"{'已绑定' if apply else '待绑定'} {name} → {config['table_name']}", flush=True)
    if apply and plan:
        for delay in (1, 2, 4):
            time.sleep(delay)
            if not plan_bindings(template, page_widgets(page_id, customer), page_id):
                return
        raise ValueError("回读仍有栏目与模板不符，请核对后继续")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customer", required=True, help="与客户页面完全一致的项目名")
    parser.add_argument("--page-id", required=True, help="复制后客户页面的 pageId")
    parser.add_argument("--apply", action="store_true", help="执行绑定，省略时仅读取")
    args = parser.parse_args()
    try:
        bind(args.customer, args.page_id, args.apply)
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"未完成绑定。{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
