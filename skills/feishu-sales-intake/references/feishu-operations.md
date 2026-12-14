# 飞书操作步骤

以下命令使用已登录的 `lark-cli` 用户身份。页面编辑可用已登录的飞书浏览器。客户名、分组和日期以用户指示、已有项目档案及核实的原始材料为准。通过脚本传递客户原话时，使用参数数组和 JSON 编码，保留引号、换行等原始内容。

查询和查重可以先做。复制页面、绑定组件和写入记录前，先按[主流程](../SKILL.md)向用户说明拟添加的内容，取得明确确认。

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

按事项整理，再依下文[字段对照](#写入客户资料)补录。给进展或材料记录附上已有的原文链接。没有链接时，在现有文本字段注明平台、会话、发言人和消息时间，必要时摘一句原话。只写与项目有关的事实。区分客户原话与同事转述，转述注明是谁说的。同一事项从微信转到飞书，或重复运行技能时，匹配已有记录，只补新增事实和来源。改期按最新明确约定更新档案，进展中保留改期经过。两边说法冲突且无法判定时，保留已确认的项目状态，回报待核实的具体差异。

查不到原文、微信记录不可读或飞书权限不足时，继续处理其他已核实事项，回执说明哪一来源或事项未核实。没有新增事实时直接回报查询结果。

## 定位页面和共享表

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

用同样的命令查询客户页。取各栏目的 `widget_id`，核对数据源与筛选条件。三个组件的 `base_token` 都应为 `$master`，分别引用「项目推进总表」「客户关键人情报」「历史材料与版本」，全部按本页的「项目页标识」筛选。关键人还要求「姓名」非空，材料按日期倒序排列。

```bash
lark-cli base +app-block-get --as user --app-token "$app" \
  --page-id "$customer_page" --block-id "$widget_id" |
  jq '.data.block.data_config | {base_token, table_name, filter, sort_by}'
```

## 新项目建档和归组

1. **确认项目。** 对照主表和销售管道页面，已有项目继续使用原行和原页。只登记商机时在主表新增「客户项目」，「汇总范围」选「在列」。[业务总览](https://fa377mbw2gg.feishu.cn/app/Demibe9eqax6z2szUeFcHTSFnbd?pageId=pgekdHn3PwCSNS9W)按下次跟进日是否为空分成两份清单。华东、教学页和未启用的空白页保持「模板」标记。
2. **复制页面。** 在销售管道编辑模式下，从华东某化工的侧栏菜单复制页面。副本改为客户项目名，把网址中的 `pageId` 赋给 `customer_page`。复制后仍显示华东样例，完成绑定前不要录入。中断后先根据页面 ID 找回已有副本。无需复制底库。
3. **绑定三个栏目。** 从技能目录运行下面的命令。省略 `--apply` 只预览。脚本先核对共享表及页面归属，按页面 ID 复用主表记录。新页面优先绑定同名、在列、未绑定的唯一商机，找不到时才新建一行。先确认同名记录属于本项目。脚本填写「项目入口」并更新三栏的页面筛选，保留字段顺序、视图和布局。

   ```bash
   python3 scripts/bind_page.py --customer "$customer" --page-id "$customer_page"
   python3 scripts/bind_page.py --customer "$customer" --page-id "$customer_page" --apply
   ```

   飞书复制页面后，两个页面可能共用同一资料组件编号。脚本发现冲突会在写入前停止。只在新页面内，依次把关键人、历史材料组件各复制一次到当前页面。确认新副本各有一个，移除本页原有的两个显示组件，保留表和记录。按档案、关键人、材料排列后重跑。已有其他项目筛选时核对副本归属，禁止覆盖其他项目。
4. **归组和回查。** 重新运行预览命令，确认返回主表记录 ID 和「需要绑定 0 个栏目」。核实档案只显示本项目一行，主表「项目入口」能打开对应页面，两栏资料只显示本项目内容，华东仍显示样例。用副本侧栏菜单「移动到」选择「合作项目」或「渠道项目」。最终链接为 `https://fa377mbw2gg.feishu.cn/app/<app_token>?pageId=<customer_page>`。

**启用已绑定的空白页。** 先核实原页面、主表行和两张资料表确实空白。不存在同一商机时，改页面名称，沿用原「项目页标识」，把原记录的「客户项目」「项目入口」改成新名称及本页链接，最后将「汇总范围」改为「在列」。已有同一商机时，按上面的流程绑定已有行，保留空白页备用。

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

在共享库维护[客户关键人情报](https://fa377mbw2gg.feishu.cn/base/TZMzbwkvfan3uYsLluWcMhoPnvb?table=tblPZZHDnCfXYqfs)和[历史材料与版本](https://fa377mbw2gg.feishu.cn/base/TZMzbwkvfan3uYsLluWcMhoPnvb?table=tble2KYYmgxNnvfJ)。每条记录只关联一个主表项目，页面筛选使用该行的「项目页标识」。业务进程统计由飞书计算。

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
| 一次有日期的实际沟通 | 项目推进总表 → 最新进展 | 保留沟通日期、参与人、结果和原文出处。补录早期沟通时保留较新的结论。会议纪要等文件另登记到材料表。 |
| 已收到或已发出的材料 | 历史材料与版本 | 登记材料名称、已知版本和日期，把原件地址填入「文件链接」。 |

「项目档案」当前显示 17 个字段。新增通用字段只在主表建一列。需要展示时，再更新华东和对应项目卡片的字段清单，保留原有顺序、布局和各自的页面筛选。页面筛选只控制显示范围，访问权限由飞书权限设置决定。

历史档案、跟进记录、旧节点和卡点等在共享库的[项目历史留档](https://fa377mbw2gg.feishu.cn/base/TZMzbwkvfan3uYsLluWcMhoPnvb?table=tblfhalDtYtA3gJp)中按项目追溯。保留已有「旧档案历史」和「来源记录标识」。新项目无需建立旧档案行。

`+record-upsert` 省略 `--record-id` 就会新增。写前按主表记录 ID、联系人姓名及别称、沟通日期和事项匹配对应表的已有行。存在就带它的记录 ID，仅修改本次有依据的字段；未知值在新增时省略，在补录时保留原值。新增批次按 `{"create_records":[...]}` 传参，超时后按同一业务信息查找已落库的行，只补缺项。

下面以「林总」为例。查询两张共享表中本项目已有的全部记录，分页读取到 `has_more` 为假。核对「关联项目」与主表记录 ID 一致，名字和别称对得上。归属缺失或冲突时先核实。按查询结果只执行新增或更新中的一项。

```bash
for detail in 客户关键人情报 历史材料与版本; do
  lark-cli base +record-list --as user --base-token "$master" \
    --table-id "$detail" --format json --filter-json "$page_filter"
done

# 新增关键人。登记材料时同样带上这两项归属字段。
ownership=$(jq -cn --arg page "${customer_page:?缺少项目页标识}" \
  --arg rid "${project_record:?缺少主表记录 ID}" \
  '{"项目页标识":$page,"关联项目":[{"id":$rid}]}')
contact=$(jq -cn --argjson link "$ownership" \
  '$link + {"姓名":"林总","职位":"VP 级别","人员归属":["客户内部"]}')
lark-cli base +record-upsert --as user --base-token "$master" \
  --table-id 客户关键人情报 --json "$contact"

# 补录同一项目下的已有联系人
lark-cli base +record-upsert --as user --base-token "$master" \
  --table-id 客户关键人情报 --record-id "${contact_record:?缺少关键人记录 ID}" \
  --json '{"职位":"VP 级别"}'
```

新建与补录后，按本页标识重新查询，核实归属、内容和条数。中途权限或客户端能力受限时，保留已完成的页面和记录，说明具体剩余步骤。
