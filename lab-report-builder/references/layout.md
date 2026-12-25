# 版式参数与 OOXML 片段

单位：`w:sz` 为半磅（21 = 10.5pt）；`w:spacing/@w:line` 与 `w:pgMar` 为 twips（1/20 pt，567 twips = 1cm）。

## 模板结构与关键参数

| 项目 | 值 |
|---|---|
| 自带模板资源 | `assets/base.docx`（样式/主题/字体表/`rId2` 校徽图 `word/media/image1.jpeg`，不含页眉图） |
| 封面抬头 | `assets/cover_head.xml`（校徽锚点图 +「计算机科学与工程学院」+「实验报告」） |
| 封面节 | 单独一节，无 `headerReference` 与 `pgBorders`，上下边距 1440、左右 1800 |
| 正文页边距 | 上 1701、左右 1800、下 1440、页眉 760（twips） |
| 页眉文字 | 「安徽理工大学计算机科学与工程学院实验报告」，宋体 sz 32 居中，`line=240`（动态写入 `word/header1.xml`） |
| 页面边框 | 四边 `single` sz 4，`offsetFrom="text"`，space 10 |
| 正文网格与行距 | `docGrid` 312（15.6pt），正文段落 `line=300`（1.25 倍） |

## 正文章节 XML

```xml
<w:sectPr>
  <w:headerReference w:type="default" r:id="rIdHdr"/>
  <w:type w:val="nextPage"/>
  <w:pgSz w:w="11906" w:h="16838"/>
  <w:pgMar w:top="1701" w:right="1800" w:bottom="1440" w:left="1800"
           w:header="760" w:footer="0" w:gutter="0"/>
  <w:pgBorders w:offsetFrom="text">
    <w:top w:val="single" w:sz="4" w:space="10" w:color="000000"/>
    <w:left w:val="single" w:sz="4" w:space="10" w:color="000000"/>
    <w:bottom w:val="single" w:sz="4" w:space="10" w:color="000000"/>
    <w:right w:val="single" w:sz="4" w:space="10" w:color="000000"/>
  </w:pgBorders>
  <w:docGrid w:type="lines" w:linePitch="312"/>
</w:sectPr>
```

写入 `word/header1.xml` 时，同步在 `[Content_Types].xml` 加 header Override，并在 `word/_rels/document.xml.rels` 加 `rIdHdr`。封面与正文之间用只含 `<w:sectPr>` 的空段落分隔。

## 正文元素

| 元素 | XML 要点 |
|---|---|
| 段落 | `w:spacing before/after/line="300" lineRule="auto"`，`w:ind firstLineChars="200"` |
| 栏目标签 | 宋体 sz 24 加粗，`before=120 after=60`，`w:keepNext` |
| 小节标题 | sz 21 加粗，缩进 2 字符，`before=60 after=30`，`w:keepNext` |
| 代码行 | `shd fill="F5F5F5"` + `snapToGrid="0"` + `line="240"` + `ind left="120"` + Consolas sz 15 |
| 图 | `<wp:inline>`，`extent cx/cy` 用 EMU（1cm = 360000），`wp:docPr id` 唯一，默认宽 ≥9.4cm |
| 图注 | sz 18，居中，`line=240`，`after=100` |
| 表格 | `Doc.table()` 使用 `tblW="0" type="auto"` + `tblGrid` + `tcW`；手写固定列宽表格时同时设 `tblLayout=fixed`、`tblGrid`、`tcW` 并保持三处一致 |

图片需登记到 `word/_rels/document.xml.rels`（`rId` 从 101 递增）并写入 `word/media/`。

## 封面信息栏

两列表格，总宽 `LABEL_W + VALUE_W = 5670`（10cm），表格居中，`tblLayout=fixed`，行属性 `<w:trHeight w:val="860" w:hRule="atLeast"/>`（43pt 行距）。

```xml
<!-- 左列：名称（贴底 + 微调 bottom margin） -->
<w:tc><w:tcPr><w:tcW w:w="1928" w:type="dxa"/>
  <w:tcBorders><w:top w:val="none"/><w:left w:val="none"/>
    <w:bottom w:val="none"/><w:right w:val="none"/></w:tcBorders>
  <w:vAlign w:val="bottom"/>
  <w:tcMar><w:bottom w:w="12" w:type="dxa"/></w:tcMar>
</w:tcPr><w:p>…仿宋 sz 40 加粗…</w:p></w:tc>

<!-- 右列：数值 + 单元格底边框下划线 -->
<w:tc><w:tcPr><w:tcW w:w="3742" w:type="dxa"/>
  <w:tcBorders><w:top w:val="none"/><w:left w:val="none"/>
    <w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>
    <w:right w:val="none"/></w:tcBorders>
  <w:vAlign w:val="bottom"/>
</w:tcPr><w:p><w:pPr><w:spacing w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>
  …宋体 sz 36，居中…</w:p></w:tc>
```

实测（200dpi 渲染，A4 = 1654×2339 px，Noto 替代字体下）：

- 下划线 x 约 700→1220 px，间距 119.5 px（43pt）
- 文字墨迹底边距下划线：左侧约 17~19 px，右侧约 20~25 px（Word 安装仿宋时更贴近）

## 留白与末页估算

- `Doc.blank()` 当前生成 `line=300`、sz 21 且**不带** `snapToGrid="0"` 的空段落，LibreOffice 实测约 24.9pt/行（即 `fit_blank.py` 的默认 `pitch`）。
- 「成绩评定：」标签高约 17.2pt，`before=6pt`。
- 末页正文底边：841.9 − 72 = 769.9pt；`fit_blank.py` 默认 `limit=760.0` 并留约 10pt+ 安全余量。
