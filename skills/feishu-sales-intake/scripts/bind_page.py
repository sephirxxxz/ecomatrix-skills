#!/usr/bin/env python3
"""Bind the project card to one shared record and keep materials and contacts isolated."""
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


def plan_bindings(template, target, base_token, table_names, page_id):
    if set(template) != DETAILS | {CARD} or set(template) != set(target):
        raise ValueError("页面栏目与华东模板不一致，请核对副本")
    sources = {template[key]["data_config"].get("base_token") for key in DETAILS}
    if len(sources) != 1 or not all(sources) or base_token in sources | {MASTER} or MASTER in sources:
        raise ValueError("华东资料、项目资料和项目主表的数据源须彼此独立")
    source = sources.pop()
    plan = []
    for name, original in template.items():
        block = target[name]
        if (block["type"], block.get("sub_type")) != (original["type"], original.get("sub_type")):
            raise ValueError(f"{name} 的组件类型与模板不符")
        current = block["data_config"]
        config = original["data_config"]
        if name == CARD:
            if (config.get("base_token") != MASTER or config.get("table_name") != TABLE_NAME
                    or config.get("filter") != page_filter(TEMPLATE)):
                raise ValueError("华东卡片的主表或单项目筛选已变化")
            expected = dict(current, filter=page_filter(page_id))
            if (current.get("base_token") != MASTER or current.get("table_name") != TABLE_NAME
                    or current.get("filter") not in (config["filter"], expected["filter"])):
                raise ValueError("项目卡片已有其他来源或筛选，请核对项目归属")
        else:
            if current.get("table_name") != name or config.get("table_name") != name:
                raise ValueError(f"{name} 的来源表与栏目不一致")
            expected = dict(current, base_token=base_token)
            if name not in table_names:
                raise ValueError(f"客户底库缺少 {name} 对应的表")
            if current.get("base_token") not in (base_token, source):
                raise ValueError(f"{name} 已指向第三个底库，请确认项目归属")
        if current != expected:
            plan.append((name, block["widget_id"], expected))
    return plan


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


def bind(customer, page_id, base_token, apply):
    if (page_id == TEMPLATE or not re.fullmatch(r"pge[A-Za-z0-9]+", page_id)
            or not customer.strip() or customer == "华东某化工"):
        raise ValueError("目标必须是客户的页面副本")
    app = base_call("+app-get", "--app-token", APP)
    base = base_call("+base-get", "--base-token", base_token)["base"]
    names = {f"{customer} · 项目底库", f"{customer} · 项目底库（华东模板）"}
    if base["name"] not in names or base["workspace_token"] != app["workspace_token"]:
        raise ValueError("底库名称或工作区与客户项目不符，请核对目标资源")
    template = page_widgets(TEMPLATE, "华东某化工")
    target = page_widgets(page_id, customer)
    tables = base_call("+table-list", "--base-token", base_token)["tables"]
    table_names = {t["name"] for t in tables}
    plan = plan_bindings(template, target, base_token, table_names, page_id)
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
    if apply and plan_bindings(template, page_widgets(page_id, customer), base_token, table_names, page_id):
        raise ValueError("回读仍有栏目与模板不符，请核对后继续")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customer", required=True, help="与客户页面完全一致的项目名")
    parser.add_argument("--page-id", required=True, help="复制后客户页面的 pageId")
    parser.add_argument("--base-token", required=True, help="新客户的专属底库 token")
    parser.add_argument("--apply", action="store_true", help="执行绑定，省略时仅读取")
    args = parser.parse_args()
    try:
        bind(args.customer, args.page_id, args.base_token, args.apply)
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"未完成绑定。{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
