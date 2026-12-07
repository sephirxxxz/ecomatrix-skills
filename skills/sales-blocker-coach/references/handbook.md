# 手册索引

## 本地检索

复制或下载整个 `sales-blocker-coach` 目录后，使用 Python 3.10 及以上版本搜索两份随附的 Markdown 正文。广智正文是 [250418 整理版](sales-handbook-250418.md)，峰哥正文是[飞书第 82 版整理稿](feng-handbook.md)。也可在两个 Markdown 文件里直接按标题或关键词查找。

从 skill 目录运行。默认搜索两本，用 `--source` 限定手册。多个可能原因可各用一个 `--query`。

```bash
python3 scripts/search_handbook.py --query '试点 范围 客户确认'
python3 scripts/search_handbook.py --source guangzhi --query '工作量 精力分配 岗位能力'
python3 scripts/search_handbook.py --source feng --query '团队交涉 分工 异议'
python3 scripts/search_handbook.py --article "$coach_article_id"
```

把搜索结果的 `article` 原样传给 `--article` 回读全文。广智的编号是数字，峰哥的编号带 `feng:` 前缀。广智结果含原书起始页，峰哥结果含飞书篇目链接。排序用于找候选，回答前回读正文并与项目事实核对。

## 广智手册

下面是高频销售卡点的入口，可以先用篇名定位随附 Markdown 中的正文。飞书标题和块 ID 已按第 39 版核对。[广智手册飞书阅读版](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf)

| 同事怎么描述 | 先判断什么 | 候选原文 |
| --- | --- | --- |
| 「我发微信，两天没回」 | 上条消息是发资料，还是已经请对方回答一个具体问题？ | [如何处理客户微信不回复的情况？](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcntApHzkCgbrt8whunOO1VLh) |
| 「他说可以，一直没动作」「客户说有空再约」 | 是否约定了一个清楚、对方能做且有时间点的动作？ | [客户答应了也不见行动？如何实现真正的销售推动](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnPuvEg9jFToEFZTrNzOGXUf) · [TOB销售中的逼单技巧与客户决策](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcngbpJXyjYB5AMp7lD4a5aBe) |
| 「业务负责人嫌额外工作多」「对接人说帮问，但一直没结果」 | 工作量、优先级、岗位权限或操作经验，哪一项在阻碍行动？ | [客户响应与能力边界判断](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnFSM6FkDvcF3VNpLKVyDD6e) |
| 「数字部门支持，生产侧排不上」「他说要回去说服领导」 | 当前联系人能否组织协作？需谁授权或排期？是否缺一份能转发的材料？ | [如何推动项目，避免陷入客户层级的“部门墙”？](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnCrgVoJwmXDMKsm3W0lIjNm) · [帮助客户进行内部说服的销售策略](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnV1p38ZaIZfXrhpSs5m6Lph) |
| 「开完技术交流，客户说挺好」「还不清楚客户最想解决什么」 | 哪个问题值得客户投入时间，由谁确认，可以带什么材料再对一次？ | [如何有效提问以深入了解客户需求](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnKe9yeQkLbDLTYlOhEHdjZg) |
| 「客户口头同意试点，但测试、验证或导入没有开始」 | 是试点范围、负责人、验证价值还是内部决策权没定？ | [销售中的客户关系与决策层级](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnCv4fJKPZweTsTcsKXRb0sg) |
| 「让我们继续做方案，但立项和预算都不明确」 | 是否已有资金来源、上报节点或确认人？什么事实值得我方再投入？ | [避免项目投入浪费：预算与采购合理性分析](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnomNVjwdhvcBqw5mzvWFOkm) |

广智 250418 整理版来源为[飞书云盘原件](https://fa377mbw2gg.feishu.cn/file/PX6AbsPqVoB9h7x5yhZcO5bYnwb)。

## 峰哥手册

按沟通中待解决的问题选案例，在[本地整理稿](feng-handbook.md)中回读正文。该稿保留第 82 版的 447 篇逐字稿以及目录中 57 条待补片源的记录。大部分正文是标注待校对的自动转写，关键措辞、数字或歧义可回听对应原视频。[峰哥手册飞书原文](https://fa377mbw2gg.feishu.cn/docx/Y0Pjd7f6pou4bRxa1dpcTWIvnhd)

| 同事怎么描述 | 案例里值得核对的动作 | 候选原文 |
| --- | --- | --- |
| 「我们几个人去谈试点，对方可能会压预算、缩范围」 | 约好谁开场讲目标、谁接异议、谁解释技术或费用细节，最后由谁收口 | [专业级“团队交涉配合术”](https://fa377mbw2gg.feishu.cn/docx/Y0Pjd7f6pou4bRxa1dpcTWIvnhd#doxcnpG1jxETKK8DJI6PGyiLKvc) |
| 「领导说你看着办，具体能不能调整安排还不清楚」 | 拿着具体方案确认哪一步已经授权，哪一步需要重新请示 | [当领导说“你看着办吧”那我要让他开开眼](https://fa377mbw2gg.feishu.cn/docx/Y0Pjd7f6pou4bRxa1dpcTWIvnhd#doxcnEahWiXcZPKN3c5R9hPgeXg) |
| 「我觉得现方案有问题，想让领导考虑备选」 | 准备可比较的证据或样例，在需要作决定时提出备选 | [向上提建议的专业级操作](https://fa377mbw2gg.feishu.cn/docx/Y0Pjd7f6pou4bRxa1dpcTWIvnhd#doxcnt1xQgtsXEjN73xo3AnQCfc) |
| 「上面已经同意，有执行权限的部门还没参与」 | 先征询执行侧的条件和可承诺范围，再落实安排 | [体制内您非得在人家的权限地盘蹦迪吗](https://fa377mbw2gg.feishu.cn/docx/Y0Pjd7f6pou4bRxa1dpcTWIvnhd#doxcnDfxbGmvZ40nhT1V9fV3aWg) |
| 「说是一起负责，没人知道哪个环节谁来做」 | 按交付物拆任务，逐项明确主责及最终汇总人 | [体制内领导安排多人共同工作时务必不要省略的2步](https://fa377mbw2gg.feishu.cn/docx/Y0Pjd7f6pou4bRxa1dpcTWIvnhd#doxcnGJZOYu4xrlzXdfT1sRzXBh) |
| 「答应了，但关键节点前我还得确认资源到不到位」 | 按延期后果决定核实深度，确认人员和资源是否真的排上，必要时安排备份 | [体制内专家级工作留痕1-4级](https://fa377mbw2gg.feishu.cn/docx/Y0Pjd7f6pou4bRxa1dpcTWIvnhd#doxcnCAef3XVbZbgZVhtmqu0nJh) |

## 飞书检索

设 `coach_handbook_doc` 为所选手册的飞书文档链接，`coach_heading_id` 为文章链接 `#` 后的完整块 ID。通过本机 Lark CLI 以用户身份读取有访问权限的文档。

```bash
lark-cli docs +fetch --as user --doc "$coach_handbook_doc" \
  --scope section --start-block-id "$coach_heading_id" --detail with-ids
```

锚点未覆盖或失效时，用 `--scope outline --detail with-ids` 查当前目录，按需用 `--scope keyword --keyword '关键词甲|关键词乙' --detail with-ids` 找线索，再按标题读取正文。引用地址用 `文档URL#块ID`。

## 试点谈范围示例

客户认可试点，但提出把范围砍一半。按广智《客户答应了也不见行动？如何实现真正的销售推动》，把这次会的目标定为让客户确认首批要验证的结果及范围。先请客户说清主要约束是预算、现场工作量还是验证优先级。

如果我方多人参会，按峰哥《专业级“团队交涉配合术”》安排发言。销售先问客户最想保留哪个结果，技术同事结合这个结果说明哪些项可后移、哪些项是得出结论的必要条件。主谈人最后请客户确认首批验证范围，以及后续由谁确认现场排期。回答给出一段能直接用于这场会的沟通稿，有需要再加会前分工。

## 工业客户取数示例

数字部门愿意协调，生产业务负责人把额外取数视为负担。先查《客户响应与能力边界判断》看是否该减轻执行成本，再用《帮助客户进行内部说服的销售策略》判断应提供什么协调材料。只有确认现有联系人无法落实有权限的取数人或安排工时，才需要进一步核对「部门墙」一节，评估通过当前联系人请相应负责人作决定。

请数字部门确认最费事的是导 DCS、整理化验记录，还是权限或排期。项目组先列清用途、数据区间和点位，接手格式整理与时间对齐。请生产确认可给范围，由客户有权限的同事按已有格式走交接流程。第一次推进的可见结果是确认取数人、首批范围和可交付日期。按日常操作一键可导的时段可以一次确认，手工整理的记录可优先做一小批。
