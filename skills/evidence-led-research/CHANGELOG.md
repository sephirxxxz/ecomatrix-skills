# Changelog

## 0.6.2 — 2026-11-27

- 提纲检查结构位置、机制中间状态和测量边界是否需要配图，并记录读者问题和证据。
- 对抗性阅读检查纯文字或表格段落中的关键关系，并登记有证据支撑的补图项。

## 0.6.1 — 2026-11-25

- 默认供公司内部学习，读者说明按需填写。工艺正文以时序轴为主线，其他覆盖维度用于查漏。
- 独立审查者把判断和发现交给主 agent。主 agent 继续修订，组织必要复验，验收实际成品并签发交付。

## 0.6.0 — 2026-11-25

- 工艺培训与排查稿按关键状态和可观测信号组织。用一个案例连接输入、中间状态与结果，用可判别的观测连接异常与候选成因。
- 明确 Markdown 与 DOCX 的读者版默认省去行内文献引注。保留条件、口径、证据性质和必要署名。完整来源留在证据层，关键论断可反查原文。
- 研究用途、读者目标或范围实质变更时更新简报与证据映射。成稿重新编排后复核覆盖位置。仅改格式或引用呈现时检查内容一致性与成品。
- 作者复核后由未参与写作的 subagent 独立验收适用稿件。逐项查关键论断的原始来源与支持关系，核对内容、图表和适用边界，按实际成品版本登记结果，并复验阻断项。
- 版本字段移入 `metadata.version`，同时更新文件检查与 brief。

## 0.5.1 — 2026-11-11

### 合并 0.4.1 图风格与 0.5.0 时序轴

- 内容锁定与 S 编号：改绘图内保留原图步骤名，对应正文 S 编号写在图注；新绘图直接用 S 编号（`figures.md`）。
- 阶段不是身份：S0–Sn 靠位置与环节轴区分，不按阶段上色（`figure-style.md` 2.1）。
- 环节轴导航：第 1 章总览图画完整 S0–Sn，各阶段章示意图复用同一环节轴并高亮当前阶段，只用墨色深浅（`figure-style.md` 第 4、6 节；`figures.md` 放置表；`templates/figure-schematic.html` 新增 `.tick-on`/`.t-stage`/`.t-stage-on` 与示例）。
- 阶段章示意图复用同一设备底图（`structure.md` 时序轴写法第 5 条）。
- brief 的 Pass A 表改为过程链主题必填，即正文章节骨架，新增“对应正文章”列；`outline.md` 阶段表与之一致；`templates/review.md` 图风格检查项同步。

## 0.5.0 — 2026-11-11

### 正文组织：过程链主题改用时序轴

- 涉及制造、加工、化学反应、能源转化、设备系统或材料工艺等有明确过程链的主题，正文主章按生命周期/时序（S0 → Sn）排列；跨阶段分析（速率控制、变体/选项空间、能力边界）排在阶段章之后，只引用前文已建立的机制。
- 无明确流程的主题（政策、市场、文献综述）仍按读者问题链组织。
- 动机：读者问题链允许某个阶段只在表格里占一行即算覆盖，且章节按好奇心排序、不按机制依赖排序；时序轴同时保证全链覆盖与读者无需回翻前置知识。
- `references/structure.md`：第二节改为“时序轴 / 读者问题链”双模式；CVD 示例改为 10 章时序版；体裁表与默认结构同步。
- `templates/coverage.md`：Pass A 格子必须落在正文段落，只在表格里占一行不算覆盖。
- `templates/outline.md`：主章组织分为时序阶段表（含机制、失效、耦合、交接列）与读者问题表。
- `references/review.md`：阅读逻辑与放行增加阶段顺序、Pass A 正文落点、机制依赖与跨阶段章位置检查。
- `SKILL.md`、`references/presentation.md`、`references/search.md`、`references/INDEX.md`：同步上述规则。

## 0.4.1 — 2026-11-11

### 图风格

- 新增 `references/figure-style.md`，作为全文唯一视觉规范，替代 `presentation.md` 原“图风格统一规范”的抽象原则：适用范围、报告配色（一份报告一套、最多 3 种身份色、三套已校验参考配色：明快/沉稳/高对比）、固定中性色、统一正视投影与截面表达、字体字号与版式、HTML+SVG 制作与无头 Chrome 导出、视觉验收清单。只出浅色，不做深色模式。
- 合并并删除 `references/schematic.md`（f1597e6 引入），修复 `INDEX.md` 末尾未入表的 `schematic.md` 裸行。
- 新增 `templates/figure-schematic.html` 起稿模板；新增风格样例 `references/user/exemplars/ald-process-flat.html` 并在 `references/user/INDEX.md` 登记。
- `references/figures.md`：改绘增加“内容锁定”（逐字抄录原图文字，不做同义替换，不增标注）；工具一节指向 `figure-style.md`。
- `templates/figure-spec.md` 增加原图文字清单、身份色分配；`templates/brief.md` 增加图配色；`templates/review.md` 增加图风格检查项。
- `SKILL.md` 第 5、6 步与启动清单、`references/INDEX.md`、`scripts/check_skill.sh` 同步更新。

## 0.4.0 — 2026-11-10

### 结构与内容归属

- 恢复 `1fc8160` / `23f0e89` 中被 `0330d0a` 回退的读者层结构：删除“问题与范围 / 必要概念 / 核心分析 / 综合讨论与结论 / 剩余未知”固定章节。
- 新增 `references/structure.md`：内容归属矩阵、读者问题链、开头/结尾规则、章节准入与删除测试、体裁与比较闸门。
- 更新 `templates/outline.md`：从固定章节改为读者问题槽位。

### 覆盖机制

- 新增 `templates/coverage.md`：3–5 次正交扫描、格子归宿、外部锚点 diff、缺席探针、链更新日志、闭包检查。
- 更新 `references/search.md`：加入覆盖设计、外部锚点、缺席探针、链更新。
- 更新 `templates/brief.md`：删除自证检查，加入 coverage passes、体裁、比较必要性、主题预算。
- 更新 `references/review.md`、`templates/review.md`：覆盖审计改为查台账，不再查“阶段是否出现在正文”。

### 审查

- 新增对抗性阅读、主题一致性、KQ 来源审计。
- 新增机制一致性检查：方向/符号、跨节矛盾、来源总体 vs 断言总体、举例 vs 典型、定义漂移、单位/条件、模型适用域。

### 字数与交付

- 新增 `references/delivery.md`：三种字数口径、DOCX 流水线、验收清单、时间盒。
- 新增 `scripts/wordcount.py`、`scripts/check_skill.sh`。

### 运行

- `SKILL.md` 启动清单加入 `version`、`sources.md`、`coverage.md`、`structure.md`、`delivery.md`。
- 缺文件/版本不一致时硬停，不再“备注后继续”。
- 单一事实源：`~/.pi/agent/skills/evidence-led-research` 为 canonical repo；`.claude` 副本应同步或软链。
