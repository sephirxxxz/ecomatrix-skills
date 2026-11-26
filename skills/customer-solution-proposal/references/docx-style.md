# DOCX 制作与出稿

客户指定模板优先。默认 A4 纵向、页边距 2.5 cm、宋体正文 11 pt、Arial 西文、正文 1.5 倍行距，文题黑体 22 pt、一级标题 16 pt、二级 14 pt，表格和图注 9–10 pt。表头含单位、跨页重复，图表编号、版本日期和连续页码清晰。保留样式的层级关系。

## 生成

用安装了 python-docx 的 Python 运行。当前工作站可用 /opt/miniconda3/bin/python，也可在独立环境安装 python-docx。命令中的路径以 Skill 根目录为基准。工作稿 JSON 留在临时项目目录。

```sh
python scripts/build_docx.py 项目内容.json 客户_项目_技术方案_v1.0.docx
python scripts/check_docx.py 客户_项目_技术方案_v1.0.docx --version v1.0
```

JSON 输入示意（内容为格式示例，实际使用时按项目填写）：

```json
{"title":"银粉批次一致性试点方案","version":"v1.0","date":"2026-11-26","blocks":[
  {"type":"heading","level":1,"text":"试点目标"},
  {"type":"paragraph","text":"用固定配方的标准浆料比较独立粉批的应用表现。"},
  {"type":"table","caption":"首轮交付与验证","headers":["成果","验证方法"],"rows":[["批次偏差清单","按独立粉批回放并用实测结果复核"]]}
]}
```

支持两级 heading、paragraph、带 caption 的 table，以及 image（path 相对 JSON，必填 caption，可选 width_cm）。图表编号由脚本生成。输出使用新文件名；保留历次版本。若使用 --template 指定有封面或附录的模板，在副本中放置唯一独立段落 {{方案正文}} 指定插入点。客户模板的表格样式、特殊节、公式和现有内容按需在 Word 副本中保留和调整。

## 出稿检查

脚本检验 OOXML 包、正文、样式引用、表格结构、内部链接及占位符。另用 Word、Pages 或 LibreOffice 导出临时 PDF，按实际页面核对字体替换、表题与表格分离、图注、溢出、孤行、空白尾页和页码。若需两页简案，核对实际页数。涉及技术图或公式时对照原始文件检查符号与单位。内部检索笔记、审校意见和未清理的占位符均不进入客户成稿。
