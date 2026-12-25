# -*- coding: utf-8 -*-
"""实验报告骨架：封面信息栏、页面边框 / 页眉、正文入口、截图插桩。

典型用法：

    from report import build, src_range

    def r1(d):
        d.label("实验名称：", "实验一  Linux 操作系统的使用")
        d.label("实验目的：")
        d.lines(["1. ……", "2. ……"])
        d.label("实验内容（算法、程序、步骤和方法）：")
        d.text("……")
        d.code(src_range("/path/prog.c", "int main", "}"))
        d.label("实验结果（输入、输出、数据记录和计算）：")
        d.label("实验总结：")
        d.blank(3)
        d.label("成绩评定：")

    build(r1, "报告.docx",
          fields=[("课程名称", "操作系统"), ("班    级", "计科24-1"),
                  ("学    号", "2024000001"), ("姓    名", "张三"),
                  ("指导教师", "王老师"), ("实验日期", "2026.10.8"),
                  ("实验地点", "A101")])
"""
import os, re, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docxgen import Doc, para, run, esc, COVER_HEAD_PATH

COVER_HEAD = open(COVER_HEAD_PATH, encoding="utf-8").read()

SCHOOL_HEADER = "安徽理工大学计算机科学与工程学院实验报告"

# 封面信息栏几何（twips，1cm = 567）
LABEL_W = 1928      # 3.4cm 名称列
VALUE_W = 3742      # 6.6cm 下划线（数值单元格底边框）
LABEL_MB = 12       # 名称列底边距，用来和右侧数值底边对齐
ROW_H = 860         # 行高（atLeast），43pt

# 封面节：无页眉、无页面边框
SECT_COVER = ('<w:type w:val="nextPage"/><w:pgSz w:w="11906" w:h="16838"/>'
              '<w:pgMar w:top="1440" w:right="1800" w:bottom="1440" w:left="1800" '
              'w:header="851" w:footer="0" w:gutter="0"/>'
              '<w:docGrid w:type="lines" w:linePitch="312"/>')

# 正文节：页眉 + 四边黑框
SECT_BODY = ('<w:headerReference w:type="default" r:id="rIdHdr"/>'
             '<w:type w:val="nextPage"/><w:pgSz w:w="11906" w:h="16838"/>'
             '<w:pgMar w:top="1701" w:right="1800" w:bottom="1440" w:left="1800" '
             'w:header="760" w:footer="0" w:gutter="0"/>'
             '<w:pgBorders w:offsetFrom="text">'
             '<w:top w:val="single" w:sz="4" w:space="10" w:color="000000"/>'
             '<w:left w:val="single" w:sz="4" w:space="10" w:color="000000"/>'
             '<w:bottom w:val="single" w:sz="4" w:space="10" w:color="000000"/>'
             '<w:right w:val="single" w:sz="4" w:space="10" w:color="000000"/>'
             '</w:pgBorders>'
             '<w:docGrid w:type="lines" w:linePitch="312"/>')

SECT_BREAK = '<w:p><w:pPr><w:sectPr>' + SECT_COVER + '</w:sectPr></w:pPr></w:p>'


def _rpr_x(size, bold=True, cn="仿宋"):
    return ('<w:rPr><w:rFonts w:ascii="%s" w:hAnsi="%s" w:eastAsia="%s"/>%s'
            '<w:sz w:val="%d"/><w:szCs w:val="%d"/></w:rPr>'
            % (cn, cn, cn, "<w:b/><w:bCs/>" if bold else "", size, size))


def _p_x(text, size=40, jc="left", bold=True):
    return ('<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
            '<w:jc w:val="%s"/><w:rPr>%s</w:rPr></w:pPr>'
            '<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r></w:p>'
            % (jc, _rpr_x(size, bold), _rpr_x(size, bold), esc(text)))


def _cell(w, inner, bottom=False, valign="bottom", mb=0):
    borders = ('<w:tcBorders>'
               '<w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
               '<w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
               '<w:bottom w:val="%s" w:sz="8" w:space="0" w:color="000000"/>'
               '<w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
               '</w:tcBorders>') % ("single" if bottom else "none")
    mar = '<w:tcMar><w:bottom w:w="%d" w:type="dxa"/></w:tcMar>' % mb if mb else ""
    return ('<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>%s<w:vAlign w:val="%s"/>%s</w:tcPr>%s</w:tc>'
            % (w, borders, valign, mar, inner))


def cover_xml(fields):
    """fields: [(名称, 内容), ...] → 带等宽下划线的封面信息表格。"""
    rows = ""
    for label, value in fields:
        rows += ('<w:tr><w:trPr><w:trHeight w:val="%d" w:hRule="atLeast"/></w:trPr>%s%s</w:tr>'
                 % (ROW_H,
                    _cell(LABEL_W, _p_x(label, 40), valign="bottom", mb=LABEL_MB),
                    _cell(VALUE_W, _p_x(value, 36, jc="center"), bottom=True, valign="bottom", mb=0)))
    tbl = ('<w:tbl><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:jc w:val="center"/>'
           '<w:tblBorders><w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
           '<w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
           '<w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
           '<w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
           '<w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
           '<w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/></w:tblBorders>'
           '<w:tblLayout w:type="fixed"/>'
           '<w:tblCellMar><w:left w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar>'
           '</w:tblPr><w:tblGrid><w:gridCol w:w="%d"/><w:gridCol w:w="%d"/></w:tblGrid>%s</w:tbl>'
           % (LABEL_W + VALUE_W, LABEL_W, VALUE_W, rows))
    return (COVER_HEAD + '<w:p><w:pPr><w:spacing w:line="240" w:lineRule="auto"/></w:pPr></w:p>' + tbl)


def build(report, out_docx, fields=None, header=SCHOOL_HEADER):
    """report(d) 里往 Doc 上追加正文；封面由 fields 生成。"""
    d = Doc()
    report(d)
    d.save(out_docx, cover_xml(fields or []), SECT_BREAK, SECT_BODY, header)
    return out_docx


# ---------------- 源码片段 ----------------
def src(path):
    return open(path, encoding="utf-8").read().rstrip("\n")


def src_range(path, start, end=None, keep_end=True):
    """按起始/结束行前缀截取源码片段，报告里只放关键几行。"""
    lines = open(path, encoding="utf-8").read().split("\n")
    i = next(k for k, l in enumerate(lines) if l.startswith(start))
    if end is None:
        j = len(lines)
    else:
        j = next(k for k, l in enumerate(lines) if k >= i and l.startswith(end))
        if keep_end:
            j += 1
    return "\n".join(lines[i:j]).rstrip("\n")


# ---------------- 终端截图 ----------------
PROMPT_LINE_RE = re.compile(r"^[A-Za-z0-9_.-]+@[A-Za-z0-9_.-]+:[^$#]*[$#] ")


def _split_text(text, max_lines=24):
    lines = text.split("\n")
    n = len(lines)
    if n <= max_lines:
        return [text]
    parts = -(-n // max_lines)
    size = -(-n // parts)
    chunks, start = [], 0
    while start < n:
        end = min(start + size, n)
        if end < n:
            k = end
            while k < min(end + 8, n) and not PROMPT_LINE_RE.match(lines[k]):
                k += 1
            if k < n:
                end = k
        chunks.append("\n".join(lines[start:end]).strip("\n"))
        start = end
    return [c for c in chunks if c.strip()]


def add_shot(d, txt_path, fig_no, caption, max_lines=24, width_cm=9.4,
             title=None, out_dir=None):
    """把终端会话文本渲染成截图插进正文；过长会自动拆成多张（1/2）。"""
    import term
    text = open(txt_path, encoding="utf-8").read()
    base = os.path.basename(txt_path).replace(".txt", "")
    out_dir = out_dir or tempfile.mkdtemp(prefix="shots-")
    os.makedirs(out_dir, exist_ok=True)
    parts = _split_text(text, max_lines)
    for i, part in enumerate(parts):
        png = os.path.join(out_dir, "%s_%d.png" % (base, i + 1))
        term.render(part, png, title=title or "bash")
        cap = "图 %s  %s" % (fig_no, caption)
        if len(parts) > 1:
            cap += "（%d/%d）" % (i + 1, len(parts))
        d.image(png, width_cm=width_cm, caption=cap)
    return len(parts)
