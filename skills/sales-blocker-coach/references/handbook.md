# 销售手册卡点索引

下面是高频卡点的入口，可以先用篇名定位随附 Markdown 中的正文。飞书标题和块 ID 已按[飞书阅读版](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf)第 39 版核对。需要核对飞书时，程序取链接 `#` 后的完整块 ID。

| 同事怎么描述 | 先判断什么 | 候选原文 |
| --- | --- | --- |
| 「我发微信，两天没回」 | 上条消息是发资料，还是已经请对方回答一个具体问题？ | [如何处理客户微信不回复的情况？](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcntApHzkCgbrt8whunOO1VLh) |
| 「他说可以，一直没动作」「客户说有空再约」 | 是否约定了一个清楚、对方能做且有时间点的动作？ | [客户答应了也不见行动？如何实现真正的销售推动](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnPuvEg9jFToEFZTrNzOGXUf) · [TOB销售中的逼单技巧与客户决策](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcngbpJXyjYB5AMp7lD4a5aBe) |
| 「业务负责人嫌额外工作多」「对接人说帮问，但一直没结果」 | 工作量、优先级、岗位权限或操作经验，哪一项在阻碍行动？ | [客户响应与能力边界判断](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnFSM6FkDvcF3VNpLKVyDD6e) |
| 「数字部门支持，生产侧排不上」「他说要回去说服领导」 | 当前联系人能否组织协作？需谁授权或排期？是否缺一份能转发的材料？ | [如何推动项目，避免陷入客户层级的“部门墙”？](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnCrgVoJwmXDMKsm3W0lIjNm) · [帮助客户进行内部说服的销售策略](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnV1p38ZaIZfXrhpSs5m6Lph) |
| 「开完技术交流，客户说挺好」「还不清楚客户最想解决什么」 | 哪个问题值得客户投入时间，由谁确认，可以带什么材料再对一次？ | [如何有效提问以深入了解客户需求](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnKe9yeQkLbDLTYlOhEHdjZg) |
| 「客户口头同意试点，但测试、验证或导入没有开始」 | 是试点范围、负责人、验证价值还是内部决策权没定？ | [销售中的客户关系与决策层级](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnCv4fJKPZweTsTcsKXRb0sg) |
| 「让我们继续做方案，但立项和预算都不明确」 | 是否已有资金来源、上报节点或确认人？什么事实值得我方再投入？ | [避免项目投入浪费：预算与采购合理性分析](https://fa377mbw2gg.feishu.cn/docx/N0Pld2BFIo5kw4xjteScWQpfnCf#doxcnomNVjwdhvcBqw5mzvWFOkm) |

## 本地检索

搜索脚本默认读取 Skill 随附的[《广智的新手销售宝典》Markdown 250418 整理版](sales-handbook-250418.md)，来源为[飞书云盘原件](https://fa377mbw2gg.feishu.cn/file/PX6AbsPqVoB9h7x5yhZcO5bYnwb)。脚本使用 Python 3.10 及以上版本的标准库。Python 不可用时，可在随附文件中按文章标题定位并读取正文。

以下命令从 Skill 目录运行。针对每种可能的原因各用一个 `--query`，结合现场词和手册可能的用词。搜索使用文章标题和正文，正文按 BM25 计分并给标题命中额外权重。

```bash
python3 scripts/search_handbook.py \
  --query '工作量 精力分配 岗位能力' \
  --query '内部说服 协调 排期'
python3 scripts/search_handbook.py --article "$sales_article_id"
```

检索结果含本次文件中的文章编号、标题、卷名和原书起始页。优先回读能够验证或排除主要原因的文章。回答引用原书卷名、篇名和页码。检索排序只用来缩小阅读范围，每条项目判断还要与原文和项目记录核对。

## 工业客户取数示例

数字部门愿意协调，生产业务负责人把额外取数视为负担。先查《客户响应与能力边界判断》看是否该减轻执行成本，再用《帮助客户进行内部说服的销售策略》判断应提供什么协调材料。只有确认现有联系人无法落实有权限的取数人或安排工时，才需要进一步核对「部门墙」一节，评估通过当前联系人请相应负责人作决定。

请数字部门确认最费事的是导 DCS、整理化验记录，还是权限或排期。项目组先列清用途、数据区间和点位，接手格式整理与时间对齐。请生产确认可给范围，由客户有权限的同事按已有格式走交接流程。第一次推进的可见结果是确认取数人、首批范围和可交付日期。按日常操作一键可导的时段可以一次确认，手工整理的记录可优先做一小批。
