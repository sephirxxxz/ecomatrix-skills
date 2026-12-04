# 飞书操作步骤

以下命令使用已登录的 `lark-cli` 用户身份。页面编辑可用已登录的飞书浏览器。客户名、分组、日期都从本次输入取值。通过脚本传递客户原话时，使用参数数组和 JSON 编码，保留引号、换行等原始内容。

## 定位页面和底库

从销售管道读取当前页面、工作区和华东模板实际引用的数据源。下面的 `jq` 只投影相关字段。

```bash
app=Demibe9eqax6z2szUeFcHTSFnbd
template_page=pge21RtnZAgYnCy4
lark-cli base +app-get --as user --app-token "$app" |
  jq '.data | {workspace_token, pages}'
lark-cli base +app-page-get --as user --app-token "$app" --page-id "$template_page" |
  jq '.data.page.widgets[] | {name, type, sub_type, widget_id}'
```

从上一步取「项目档案」的 widget_id 和工作区 token，分别赋给 `archive_widget`、`workspace`。如项目页已存在，也用同样方法读取该页组件的 `data_config.base_token`。若它指向华东示例或多个项目的数据源，先处理绑定再写资料。

```bash
lark-cli base +app-block-get --as user --app-token "$app" \
  --page-id "$template_page" --block-id "$archive_widget" |
  jq '.data.block.data_config | {base_token, table_name}'
lark-cli base +workspace-entity-list --as user --workspace-token "$workspace" \
  --type base --page-size 30
```

有 `has_more` 时按返回的游标翻页。对照客户名和简称查重，识别「客户名 · 项目底库」和「客户名 · 项目底库（华东模板）」。已有独立底库就沿用其 token。相同名称对应几个底库时，优先采用现有客户页已经绑定的那份；仍有歧义时确认项目身份。

## 新项目建档和归组

1. **复制表结构。** 用华东「项目档案」组件返回的 `base_token` 作为 `source_base`，将用户给出的项目名赋给 `customer`。仅在缺少目标底库时执行复制，记下返回的 `data.base.base_token` 作为 `customer_base`。用工作区命令将它移入销售管道所在的工作区。

   ```bash
   lark-cli base +base-copy --as user --base-token "$source_base" \
     --name "$customer · 项目底库" --without-content --time-zone Asia/Shanghai
   lark-cli base +workspace-move-in --as user --workspace-token "$workspace" \
     --entity-token "$customer_base"
   ```

   结构复制会保留项目档案明细、关键人、跟进、背景资料、卡点、版本和节点等原表。飞书若提示 `base is copying`，用已返回的 token 等待复制完成。复制超时且未取得 token 时，先在个人飞书云盘按完整底库名和创建时间找回副本。刚复制但尚未移入工作区的库，只查工作区清单会漏掉。用找到的 token 继续；无法判定复制结果时先报告卡点。每个项目依次操作。

2. **复制页面。** 在销售管道的编辑模式，找到「test 组」下的「华东某化工」，从该页的侧栏菜单选择「复制 / Copy」。将**副本**改为客户项目名，取新页面 URL 里的 `pageId` 作为 `customer_page`。中断后若看到尚未改名的模板副本，结合本次创建回执或页面 ID 确认归属。页面副本最初仍展示华东的数据，写客户记录前先完成下一步。用页面复制可直接保留原生视图与布局。

3. **切换组件数据源。** 从技能目录运行。脚本读取模板的当前组件配置，将副本里的数据源换成新客户底库，保留卡片字段、原生视图、筛选和排序。省略 `--apply` 可只看计划。执行中断时，用同一组 ID 重跑，已完成的绑定会跳过。飞书返回第三方底库或模板结构不一致时，先定位正确的副本和底库。

   ```bash
   python3 scripts/bind_page.py --customer "$customer" \
     --page-id "$customer_page" --base-token "$customer_base" --apply
   ```

4. **归组。** 在**客户副本**的侧栏菜单选择「移动到 / Move To」，再选「合作项目」或「渠道项目」。可以复用已在目标分组的页面。分组由页面在侧栏的父组决定；在旧库的「销售项目分组」字段写值不会移动页面。最终链接为 `https://fa377mbw2gg.feishu.cn/app/<app_token>?pageId=<customer_page>`。

## 写入客户资料

所有记录都写入刚绑定的客户底库。用 `+table-list` 取它自己的表 ID，或直接传表名。按实际字段选择写入，系统字段和公式由飞书计算。

| 用户给了什么 | 落到哪里 | 怎么填 |
| --- | --- | --- |
| 客户名、目前进展、下次交流 | 项目档案明细 | 主记录填「客户项目」。按已知内容填「下一步动作」「节点状态」「当前节点反馈」「上次客户联系日」「下次跟进日」。日字段只显示日期时，在下一步动作保留具体时分。 |
| 姓名、微信名、称呼、职级 | 客户关键人情报 | 填「姓名」「职位」，已明确属于客户时填「人员归属＝客户内部」。可以写「昵称（某总）」「VP 级别」。 |
| 一次有日期的实际沟通 | 跟进记录 | 填「记录」「日期」「参与人」「客户反馈要点」「下一步」「下次时间」中的已知项。已约见面是本次沟通的结果。 |
| 明确的障碍、材料、销售节点变化 | 卡点与缺失材料、历史材料与版本、节点推进 | 写对应事实及已有原文链接。用户只给了联系人和一个约定时间时，这些视图保持空白。 |

模板还有纵向的「项目档案」。新底库从华东这张表只读「档案项目」「顺序」，在客户表中按相同标签和顺序建行，「当前内容」仅填本客户的已知值。把客户自己的档案表链接填进「项目档案明细」的「旧档案历史」，格式为 `[查看旧档案](https://fa377mbw2gg.feishu.cn/base/<customer_base>?table=<客户项目档案表ID>)`。后续新事实涉及两处共有的字段时同步更新。

`+record-upsert` 省略 `--record-id` 就会新增。写前按「客户项目」、联系人姓名及别称、沟通日期和事项，或纵向档案的标签匹配已有行。存在就带它的记录 ID，仅修改本次有依据的字段；未知值在新增时省略，在补录时保留原值。新增批次按 `{"create_records":[...]}` 传参，超时后按同一业务信息查找已落库的行，只补缺项。

下面以「林总」示例。先查重，按查询结果只执行新增或更新中的一项。按当前客户实际信息构造 JSON。

```bash
lark-cli base +record-search --as user --base-token "$customer_base" \
  --table-id 客户关键人情报 --search-field 姓名 --keyword 林总

# 查无此人时新增
lark-cli base +record-upsert --as user --base-token "$customer_base" \
  --table-id 客户关键人情报 \
  --json '{"姓名":"林总","职位":"VP 级别","人员归属":["客户内部"]}'

# 若命中同一人，使用查到的记录 ID 补录
lark-cli base +record-upsert --as user --base-token "$customer_base" \
  --table-id 客户关键人情报 --record-id "$contact_record" --json '{"职位":"VP 级别"}'
```

新建与补录都以收到写入回执为准。中途权限或客户端能力受限时，保留已完成的页面和底库，说明具体剩余步骤；现有看板、其他客户和华东样例继续使用原数据。
