# 飞书操作步骤

以下命令使用已登录的 `lark-cli` 用户身份。页面编辑可用已登录的飞书浏览器。客户名、分组和日期以用户指示、已有项目档案及核实的原始材料为准。通过脚本传递客户原话时，使用参数数组和 JSON 编码，保留引号、换行等原始内容。

查询和查重可以先做。复制页面、创建底库、绑定组件和写入记录前，先按[主流程](../SKILL.md)向用户说明拟添加的内容，取得明确确认。

## 从微信和飞书核对项目进展

先从项目卡或用户指示确定客户、项目简称、相关联系人和查询时段。知道项目群或联系人会话时优先读该会话，能找到“可以，周五发”这类没提项目名的回复。会话未知时用客户名或独特项目名搜索，再核对对方身份和上下文。同一群涉及多个项目时，只取能归到目标项目的事项。

以下变量用实际会话名、关键词、ID 和时间替换。微信日期按本地时间，飞书消息时间用带时区的 ISO 8601 时间。

```bash
wechat-cli search "$keyword" --start-time "$wechat_start" --end-time "$wechat_end" --limit 20
wechat-cli history "$wechat_chat" --start-time "$wechat_start" --end-time "$wechat_end"
lark-cli im +messages-search --as user --query "$keyword" --start "$start_iso" --end "$end_iso"
lark-cli im +chat-messages-list --as user --chat-id "$chat_id" --start "$start_iso" --end "$end_iso" --order asc
```

按指定时段翻页或缩小时间窗口读全相关对话。查已收数据、客户反馈或已发方案时，沿项目卡的 SA Master 入口或消息链接核对原件和收发记录。也可用 `lark-cli docs +search --as user --query "$keyword"` 定位文档，再用 `lark-cli docs +fetch --as user --doc "$doc_url"` 读取正文。内部写了“准备发方案”只能支持内部下一步；标为“已发送”要有发送记录。

按事项整理，再依下文[字段对照](#写入客户资料)补录。给跟进记录或材料记录附上已有的原文链接。没有链接时，在现有文本字段注明平台、会话、发言人和消息时间，必要时摘一句原话。只写与项目有关的事实。区分客户原话与同事转述，转述注明是谁说的。同一事项从微信转到飞书，或重复运行技能时，匹配已有记录，只补新增事实和来源。改期按最新明确约定更新档案，跟进记录保留改期经过。两边说法冲突且无法判定时，保留已确认的项目状态，回报待核实的具体差异。

查不到原文、微信记录不可读或飞书权限不足时，继续处理其他已核实事项，回执说明哪一来源或事项未核实。没有新增事实时直接回报查询结果。

## 定位页面和底库

从销售管道读取当前页面、工作区和华东模板实际引用的数据源。下面的 `jq` 只投影相关字段。

```bash
app=Demibe9eqax6z2szUeFcHTSFnbd
template_page=pge21RtnZAgYnCy4
master=TZMzbwkvfan3uYsLluWcMhoPnvb
projects=tblk6mkn8lSkY9xu
lark-cli base +record-search --as user --base-token "$master" \
  --table-id "$projects" --search-field 客户项目 --keyword "$keyword"
lark-cli base +app-get --as user --app-token "$app" |
  jq '.data | {workspace_token, pages}'
lark-cli base +app-page-get --as user --app-token "$app" --page-id "$template_page" |
  jq '.data.page.widgets[] | {name, type, sub_type, widget_id}'
```

取「历史材料与版本」的 widget_id 和工作区 token，分别赋给 `materials_widget`、`workspace`。华东「客户关键人情报」与「历史材料与版本」使用同一资料底库。复制空表结构时用这个库，切勿复制「项目档案」引用的共享主表。已有项目页按相同方式核对三个组件的 `data_config`，档案的筛选条件必须指向本页，另外两个组件必须指向本项目的资料底库。

```bash
lark-cli base +app-block-get --as user --app-token "$app" \
  --page-id "$template_page" --block-id "$materials_widget" |
  jq '.data.block.data_config | {base_token, table_name, filter}'
lark-cli base +workspace-entity-list --as user --workspace-token "$workspace" \
  --type base --page-size 30
```

有 `has_more` 时按返回的游标翻页。对照客户名和简称查重，识别「客户名 · 项目底库」和「客户名 · 项目底库（华东模板）」。已有独立底库就沿用其 token。相同名称对应几个底库时，优先采用现有客户页已经绑定的那份；仍有歧义时确认项目身份。

## 新项目建档和归组

**只登记商机。** 查重后，在[项目推进总表](https://fa377mbw2gg.feishu.cn/base/TZMzbwkvfan3uYsLluWcMhoPnvb?table=tblk6mkn8lSkY9xu&view=vewf2DvXx6)填「客户项目」，确认「汇总范围」为「在列」。留空「项目页标识」「项目入口」。飞书自动统计有名称且在列的项目，侧栏页面另行创建。补录这类项目时先核实主表记录 ID。

**新建独立项目页。** 查重后按下列步骤完成。已有页面直接核对绑定，无需再次复制。

1. **复制资料底库的空表结构。** 用华东「历史材料与版本」组件返回的 `base_token` 作为 `source_base`，将用户给出的项目名赋给 `customer`。仅在缺少目标底库时执行复制，记下返回的 `data.base.base_token` 作为 `customer_base`。用工作区命令将它移入销售管道所在的工作区。

   ```bash
   lark-cli base +base-copy --as user --base-token "$source_base" \
     --name "$customer · 项目底库" --without-content --time-zone Asia/Shanghai
   lark-cli base +workspace-move-in --as user --workspace-token "$workspace" \
     --entity-token "$customer_base"
   ```

   底库副本保留模板里各张表的结构，包括「卡点与缺失材料」「节点推进」等明细表。页面上有哪些组件，以建档时华东项目页的 `widgets` 清单为准。飞书若提示 `base is copying`，用已返回的 token 等待复制完成。复制超时且未取得 token 时，先在个人飞书云盘按完整底库名和创建时间找回副本。刚复制但尚未移入工作区的库，只查工作区清单会漏掉。用找到的 token 继续。无法判定复制结果时先报告卡点。每个项目依次操作。

2. **复制页面。** 在销售管道的编辑模式，定位上一步核对过的「华东某化工」模板页，从该页的侧栏菜单选择「复制 / Copy」。将**副本**改为客户项目名，取新页面 URL 里的 `pageId` 作为 `customer_page`。中断后若看到尚未改名的模板副本，结合本次创建回执或页面 ID 确认归属。页面副本最初仍展示华东的数据，写客户记录前先完成下一步。用页面复制可直接保留原生视图与布局。

3. **切换组件数据源。** 从技能目录运行。脚本按「项目页标识」查主表，已有记录直接复用。新页面优先绑定同名、在列、未绑定的唯一商机，找不到才新建一行。先核实同名商机属于本项目。脚本填写「项目入口」，把档案筛选改为本页 ID，将关键人和材料切换到新资料底库。省略 `--apply` 可只看计划。执行中断时，用同一组 ID 重跑，已完成的绑定会跳过。飞书返回第三方底库或模板结构不一致时，先定位正确的副本和底库。

   ```bash
   python3 scripts/bind_page.py --customer "$customer" \
     --page-id "$customer_page" --base-token "$customer_base" --apply
   ```

   用同一条命令去掉 `--apply` 回读副本。确认返回主表记录 ID 和「需要绑定 0 个栏目」。脚本只修改档案的筛选条件和两个资料栏目的数据源，保留现有字段顺序、视图及布局。再按下文查询，确认该页只显示本项目一条档案，点击主表「项目入口」能回到原页。

4. **归组。** 在**客户副本**的侧栏菜单选择「移动到 / Move To」，再选「合作项目」或「渠道项目」。可以复用已在目标分组的页面。分组由页面在侧栏的父组决定；在旧库的「销售项目分组」字段写值不会移动页面。最终链接为 `https://fa377mbw2gg.feishu.cn/app/<app_token>?pageId=<customer_page>`。

**启用已绑定的空白页。** 先核对页面、原主表记录及独立资料底库。不存在同一商机时，改页面和资料底库名称，沿用原「项目页标识」，把原记录的「客户项目」「项目入口」改成新名称及本页链接，最后将「汇总范围」从「模板」改为「在列」。已有同一商机时，按上面的新建页面流程绑定已有行，保留空白页备用。华东、教学页和未启用的空白页归在「模板与空白页」，保持「模板」标记。

## 写入客户资料

「项目档案」和[业务进程](https://fa377mbw2gg.feishu.cn/app/Demibe9eqax6z2szUeFcHTSFnbd?pageId=pgej8vImphJ6eQJz)使用同一条主表记录。按页面 URL 中的 `pageId` 精确查主表。确认只返回一行、没有下一页、项目名称与内容对应且「汇总范围」为「在列」。取 `record_id_list` 中的主表记录 ID 作为 `project_record`。字段「项目记录标识」保存迁移前的旧记录 ID，仅供追溯。查询结果缺失或重复时先核实绑定。

```bash
page_filter=$(jq -cn --arg page "$customer_page" '{logic:"and",conditions:[["项目页标识","==",$page]]}')
lark-cli base +record-list --as user --base-token "$master" \
  --table-id "$projects" --format json --filter-json "$page_filter"

# 将已核实且发生变化的字段编码为 JSON，赋给 patch
lark-cli base +record-upsert --as user --base-token "$master" \
  --table-id "$projects" --record-id "${project_record:?缺少主表记录 ID}" --json "$patch"
```

仅在项目资料底库中维护「客户关键人情报」「历史材料与版本」及已有的「跟进记录」。用 `+table-list` 取本项目的表 ID，或直接传表名。公式和业务进程统计由飞书计算。

回读「项目档案」卡片的 `data_config.fields`，核对前七项依次为「签约阶段」「最新进展」「下一步动作」「下次跟进日」「项目卡点」「需求简述」「当前阶段交付截止日」。其余字段沿用华东模板。「项目卡点」单独显示，日常跟进时按实际变化更新。

| 用户给了什么 | 落到哪里 | 怎么填 |
| --- | --- | --- |
| 客户与项目名、签约阶段 | 项目推进总表 | 主记录填「客户项目」。有明确依据时在「签约阶段」选择对应选项。 |
| 最近一次沟通或交付的结果 | 项目推进总表 → 最新进展 | 写日期、已完成的事项和对方反馈。已约会面只写约定结果。补录较早的沟通时保留较新的进展。 |
| 下一步分工 | 项目推进总表 → 下一步动作 | 写清谁要做什么、需要取得什么结果。约好具体时分时写明几点。 |
| 下次联系或拜访时间 | 项目推进总表 → 下次跟进日 | 选择已约定的跟进日期。 |
| 当前卡点或待补材料 | 项目推进总表 → 项目卡点 | 写清哪一步受阻、还缺什么。先读取原值，移除已确认解决的事项，保留其余卡点。没有卡点时留空。 |
| 需求和目标 | 项目推进总表 → 需求简述 | 用一两句话写清对方要解决的问题和期望结果。建档时填写，需求变化时更新。 |
| 本阶段的交付期限 | 项目推进总表 → 当前阶段交付截止日 | 只填已确定的本阶段交付日期。下次联系日期单独记录。 |
| 预计签单日、预计金额、立项概率和赢率 | 项目推进总表 | 按原始来源填报，金额以千人民币为单位。总览以万元显示，加权金额由飞书计算。未报金额留空。 |
| 姓名、微信名、称呼、职级 | 客户关键人情报 | 填「姓名」「职位」，已明确属于客户时填「人员归属＝客户内部」。可以写「昵称（某总）」「VP 级别」。 |
| 一次有日期的实际沟通 | 跟进记录 | 先核对本项目底库的表名。已有「跟进记录」的项目，填「记录」「日期」「参与人」「客户反馈要点」「下一步」「下次时间」中的已知项。老项目缺少这张表时，在「最新进展」保留日期和结论，注明沟通原文出处。 |
| 已收到或已发出的材料 | 历史材料与版本 | 登记材料名称、已知版本和日期，把原件地址填入「文件链接」。 |

「项目档案」当前显示 17 个字段。新增通用字段只在主表建一列。需要展示时，再更新华东和对应项目卡片的字段清单，保留原有顺序、布局和各自的页面筛选。页面筛选只控制显示范围，访问权限由飞书权限设置决定。

原资料底库的「项目档案明细」、纵向「项目档案」、旧节点及「精简前原文」仅供追溯。保留既有「旧档案历史」链接。新项目无需建立旧档案行。旧库中的「卡点与缺失材料」「节点推进」仅在用户要求维护明细时按对应表补录。

`+record-upsert` 省略 `--record-id` 就会新增。写前按主表记录 ID、联系人姓名及别称、沟通日期和事项匹配对应表的已有行。存在就带它的记录 ID，仅修改本次有依据的字段；未知值在新增时省略，在补录时保留原值。新增批次按 `{"create_records":[...]}` 传参，超时后按同一业务信息查找已落库的行，只补缺项。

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
