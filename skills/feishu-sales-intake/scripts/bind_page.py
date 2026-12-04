#!/usr/bin/env python3
"""Bind a copy of the Huadong sales page to its customer's own Feishu Base."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
import sys


APP = "Demibe9eqax6z2szUeFcHTSFnbd"
TEMPLATE = "pge21RtnZAgYnCy4"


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


def plan_bindings(template, target, base_token, table_names):
    if set(template) != set(target):
        raise ValueError("页面栏目与华东模板不一致，请选用完整的模板页面副本")
    sources = {block["data_config"].get("base_token") for block in template.values()}
    if len(sources) != 1 or not all(sources) or base_token in sources:
        raise ValueError("请确认模板的来源与客户专属底库，二者必须相互独立")
    source = sources.pop()
    plan = []
    for name, original in template.items():
        block = target[name]
        if (block["type"], block.get("sub_type")) != (original["type"], original.get("sub_type")):
            raise ValueError(f"{name} 的组件类型与模板不符")
        expected = dict(original["data_config"], base_token=base_token)
        current = block["data_config"]
        if expected.get("table_name") not in table_names:
            raise ValueError(f"客户底库缺少 {name} 对应的表 {expected.get('table_name')}")
        if current.get("base_token") not in (base_token, source):
            raise ValueError(f"{name} 已指向第三个底库，请确认正在续做哪个项目")
        if current != expected:
            plan.append((name, block["widget_id"], expected))
    return plan


def bind(customer, page_id, base_token, apply):
    if page_id == TEMPLATE or customer == "华东某化工":
        raise ValueError("目标必须是客户的页面副本")
    app = base_call("+app-get", "--app-token", APP)
    base = base_call("+base-get", "--base-token", base_token)["base"]
    names = {f"{customer} · 项目底库", f"{customer} · 项目底库（华东模板）"}
    if base["name"] not in names or base["workspace_token"] != app["workspace_token"]:
        raise ValueError("底库名称或工作区与客户项目不符，请核对目标资源")
    template = page_widgets(TEMPLATE, "华东某化工")
    target = page_widgets(page_id, customer)
    tables = base_call("+table-list", "--base-token", base_token)["tables"]
    plan = plan_bindings(template, target, base_token, {t["name"] for t in tables})
    print(f"{customer} · 共 {len(template)} 个栏目，需要绑定 {len(plan)} 个", flush=True)
    for name, widget_id, config in plan:
        if apply:
            base_call(
                "+app-block-update", "--app-token", APP, "--page-id", page_id,
                "--block-id", widget_id, "--no-validate",
                "--data-config", json.dumps(config, ensure_ascii=False),
            )
        print(f"{'已绑定' if apply else '待绑定'} {name} → {config['table_name']}", flush=True)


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
