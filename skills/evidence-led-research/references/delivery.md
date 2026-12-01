# 字数、格式与交付

本文件规定“字数怎么算、DOCX 怎么生成、交付前检查什么”。目标是把交付从每次现写脚本变成固定流水线。

## 一、字数口径

中文报告里“字数”至少有三层，不能混用：

| 指标 | 定义 | 用途 |
|---|---|---|
| `raw_chars` | Markdown 原始字符数，含标记、空格、英文、数字、标点 | 只用于文件大小/粗略进度，不能当“字数” |
| `chinese_chars` | 汉字数（Unicode `\u4e00-\u9fff`） | 中文报告默认字数目标 |
| `word_style_count` | 汉字数 + 英文词数（连续字母/数字串） | 接近 Word“字数”，用于和 Word 对齐 |

规则：

- 用户说“3 万字”时，先确认是汉字数还是 Word 字数；未确认时默认按汉字数。
- 报告时必须三者并列，不能只报 `raw_chars` 并称“3 万字”。
- 统计范围：正文 + 判断摘要；不含目录、参考文献、附录、`_evidence/`、Markdown 标记。
- 验收：`word_style_count` 与 Word 字数误差 ≤ 2%；`chinese_chars` 达到目标或说明差距。

使用 `scripts/wordcount.py`：

```bash
python3 scripts/wordcount.py report.md --json
python3 scripts/wordcount.py report.md --exclude-toc --exclude-appendix
```

输出示例：

```json
{"file":"report.md","raw_chars":30788,"chinese_chars":20004,"english_words":1323,"word_style_count":21327}
```

## 二、DOCX 流水线

只在用户要求 DOCX 时执行；不默认生成 PDF、不默认逐页预览。

### 1. 生成参考样式

```bash
pandoc --print-default-data-file reference.docx > /tmp/ref.docx
python3 scripts/make_docx.py style /tmp/ref.docx
```

`make_docx.py style` 设置：

- A4（21 × 29.7 cm），页边距 2.2–2.4 cm
- 中文字体：PingFang SC / Source Han Sans / 宋体（按系统可用）
- 正文 10.5 pt，行距 1.45，段后 6 pt
- 标题层级：H1 16–17 pt，H2 13 pt，H3 11.5 pt
- 表格：0.5 pt 灰色边框，表头浅灰底、加粗、跨页重复
- 图片最大宽度 16 cm
- 页脚页码
- 目录：黑色、无下划线、可点击

### 2. 转换

```bash
pandoc report.md -f gfm -t docx \
  --reference-doc=/tmp/ref.docx \
  --resource-path=. \
  -o report.docx
```

### 3. 后处理

```bash
python3 scripts/make_docx.py postprocess report.docx
```

后处理内容：表格边框/表头/单元格边距、图注样式、目录去项目符号/去蓝色下划线、A4 页面、页码、图片宽度、标题分页。

### 4. 验收

- 页数、A4、字体、行距符合预期
- 图片全部嵌入，路径无丢失
- 表格数量与 Markdown 一致，表头跨页重复
- 目录可点击，无项目符号/蓝色下划线
- 无文字溢出、图片裁剪、表格跨页断裂
- `docx ↔ md` parity：汉字数、标题数、表格数、图片数差异有解释
- 从导出的 DOCX 核对引用呈现、图注和必要署名与 Markdown 一致。检查成品中的段末标注、脚注和外链，保留正文需要的标识及目录、章节和图表导航。按 `references/presentation.md` 判断哪些内容应留在读者版。
- 生成时间 ≤ 5 分钟（不含用户等待/审阅）

### 5. 产物策略

- 只产出用户要求的格式；用户只要 DOCX，就不生成 PDF。
- 需要视觉检查时，用临时目录生成预览，检查完删除；不把 `_preview/`、`report.pdf` 留在交付目录。
- 不默认用 Word AppleScript 导出 PDF；只有用户明确要求 PDF 时才做。
- 交付回复写：文件路径、字数（三种口径）、页数、图表数、实际检查范围、未执行事项。

## 三、交付前检查清单

- [ ] 字数目标与口径已在 brief 中写明
- [ ] `wordcount.py` 输出与正文一致
- [ ] 目录与最终标题一致
- [ ] 逐张打开成图核实内容，待修项已在最终版本复验，`scripts/audit_figures.py <报告目录> --final` 已核对图位、文件、图注及逐图审查记录
- [ ] 数值或图表的条件、口径和必要的证据性质可读，逐行来源已在证据层定位
- [ ] 最终成品符合约定引用口径，必要署名和内部导航已保留
- [ ] 附录 A/B/C 与正文引用一致
- [ ] 正文末尾无 `_evidence/` 附件清单
- [ ] DOCX 验收项通过
- [ ] 交付目录无临时文件（`~$*.docx`、`_preview/`、`report.pdf` 若未要求）

## 四、时间盒

- Markdown 正文：按研究任务估算，不设硬时限。
- DOCX 转换 + 后处理：目标 2 分钟，上限 5 分钟。
- 视觉检查：只检查用户要求或影响结论的页面；不逐页 `pdftoppm` 全量渲染。
- 超过时间盒且验收仍有必检项时，可先交付可用的阶段草稿，列出未完成的检查。定稿仍按 `references/review.md` 的放行条件执行。
