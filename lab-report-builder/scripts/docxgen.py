# -*- coding: utf-8 -*-
"""基于学校模板生成实验报告 docx（正文用页面边框 + 页眉还原模板版式）。"""
import os, subprocess, zipfile

_HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(os.path.dirname(_HERE), "assets", "base.docx")
COVER_HEAD_PATH = os.path.join(os.path.dirname(_HERE), "assets", "cover_head.xml")
EMU_CM = 360000

def esc(t):
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

def rpr(size=24, bold=False, cn="宋体", en="Times New Roman", color=None, space=None):
    s = ('<w:rPr><w:rFonts w:ascii="%s" w:hAnsi="%s" w:eastAsia="%s" w:cs="%s"/>'
         % (en, en, cn, en))
    if bold:
        s += "<w:b/><w:bCs/>"
    if color:
        s += '<w:color w:val="%s"/>' % color
    if space:
        s += '<w:spacing w:val="%d"/>' % space
    s += '<w:sz w:val="%d"/><w:szCs w:val="%d"/></w:rPr>' % (size, size)
    return s

def run(text, **kw):
    return '<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr(**kw), esc(text))

def para(runs, jc=None, line=360, before=0, after=0, ind_chars=0, left=0,
         shd=None, keep_next=False):
    p = "<w:pPr>"
    if keep_next:
        p += "<w:keepNext/>"
    if shd:
        p += '<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % shd
    p += '<w:spacing w:before="%d" w:after="%d" w:line="%d" w:lineRule="auto"/>' % (before, after, line)
    if ind_chars:
        p += '<w:ind w:firstLineChars="%d" w:firstLine="%d"/>' % (ind_chars, ind_chars * 240)
    elif left:
        p += '<w:ind w:left="%d"/>' % left
    if jc:
        p += '<w:jc w:val="%s"/>' % jc
    p += "</w:pPr>"
    return "<w:p>" + p + "".join(runs) + "</w:p>"

class Doc:
    def __init__(self):
        self.body = []
        self.media = []
        self.img_id = 0
        self.rel_id = 100

    def label(self, text, value=None):
        runs = [run(text, size=24, bold=True)]
        if value:
            runs.append(run(value, size=24, bold=True))
        self.body.append(para(runs, line=300, before=120, after=60, keep_next=True))

    def sub(self, text):
        self.body.append(para([run(text, size=21, bold=True)], line=300, before=60, after=30,
                              ind_chars=2, keep_next=True))

    def text(self, s, ind=2, size=21, bold=False, jc=None, before=0, after=0, keep_next=False):
        self.body.append(para([run(s, size=size, bold=bold)], ind_chars=ind, line=300,
                              before=before, after=after, jc=jc, keep_next=keep_next))

    def lines(self, items, ind=2, size=21):
        for s in items:
            self.text(s, ind=ind, size=size)

    def blank(self, n=1, size=21):
        for _ in range(n):
            self.body.append(para([run("", size=size)], line=300))

    def code(self, text, size=15):
        for ln in text.split("\n"):
            ln = ln.rstrip() or " "
            self.body.append(
                '<w:p><w:pPr>'
                '<w:shd w:val="clear" w:color="auto" w:fill="F5F5F5"/>'
                '<w:snapToGrid w:val="0"/>'
                '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
                '<w:ind w:left="120"/>'
                '<w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:sz w:val="%d"/></w:rPr>'
                '</w:pPr><w:r><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:eastAsia="宋体"/>'
                '<w:sz w:val="%d"/><w:szCs w:val="%d"/></w:rPr>'
                '<w:t xml:space="preserve">%s</w:t></w:r></w:p>' % (size, size, size, esc(ln)))

    def image(self, png, width_cm=11.0, max_h_cm=19.5, caption=None):
        w, h = subprocess.run(["identify", "-format", "%w %h", png],
                              capture_output=True, text=True).stdout.split()
        w, h = int(w), int(h)
        cx = int(width_cm * EMU_CM)
        cy = int(cx * h / w)
        if cy > max_h_cm * EMU_CM:
            cy = int(max_h_cm * EMU_CM)
            cx = int(cy * w / h)
        self.img_id += 1
        self.rel_id += 1
        name = "shot%d.png" % self.img_id
        self.media.append((name, png))
        rid = "rId%d" % self.rel_id
        did = self.img_id
        self.body.append(
            '<w:p><w:pPr><w:keepNext/>'
            '<w:spacing w:before="80" w:after="30" w:line="240" w:lineRule="auto"/>'
            '<w:jc w:val="center"/></w:pPr>'
            '<w:r><w:rPr></w:rPr><w:drawing>'
            '<wp:inline distT="0" distB="0" distL="0" distR="0">'
            '<wp:extent cx="%d" cy="%d"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
            '<wp:docPr id="%d" name="图片 %d"/>'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic><pic:nvPicPr><pic:cNvPr id="%d" name="%s"/><pic:cNvPicPr/></pic:nvPicPr>'
            '<pic:blipFill><a:blip r:embed="%s"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
            '</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'
            % (cx, cy, did, did, did, name, rid, cx, cy))
        if caption:
            self.body.append(para([run(caption, size=18)], jc="center", line=240,
                                  before=0, after=100))

    def table(self, headers, rows, widths_cm, size=21):
        def cell(txt, w, bold=False, shade=None):
            tc = ('<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>'
                  '<w:vAlign w:val="center"/>%s</w:tcPr>'
                  '<w:p><w:pPr><w:snapToGrid w:val="0"/>'
                  '<w:spacing w:before="40" w:after="40" w:line="240" w:lineRule="auto"/>'
                  '<w:jc w:val="center"/></w:pPr>%s</w:p></w:tc>'
                  % (int(w * 567),
                     '<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % shade if shade else "",
                     run(txt, size=size, bold=bold)))
            return tc
        grid = "".join('<w:gridCol w:w="%d"/>' % int(w * 567) for w in widths_cm)
        trs = "<w:tr>" + "".join(cell(h, w, True, "F2F2F2") for h, w in zip(headers, widths_cm)) + "</w:tr>"
        for row in rows:
            trs += "<w:tr>" + "".join(cell(str(c), w) for c, w in zip(row, widths_cm)) + "</w:tr>"
        borders = ('<w:tblBorders>'
                   '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
                   '<w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
                   '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
                   '<w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
                   '<w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
                   '<w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
                   '</w:tblBorders>')
        self.body.append('<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:jc w:val="center"/>%s</w:tblPr>'
                         '<w:tblGrid>%s</w:tblGrid>%s</w:tbl>' % (borders, grid, trs))
        self.body.append(para([run("")], line=240, before=0, after=60))

    def save(self, path, cover_xml, sect_cover, sect_body, header_text):
        NS = ('xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
              'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
              'xmlns:v="urn:schemas-microsoft-com:vml" '
              'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
              'xmlns:w10="urn:schemas-microsoft-com:office:word" '
              'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
              'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
              'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" '
              'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" '
              'mc:Ignorable="w14"')
        doc_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                   '<w:document %s><w:body>%s%s%s<w:sectPr>%s</w:sectPr></w:body></w:document>'
                   % (NS, cover_xml, sect_cover, "".join(self.body), sect_body))
        hdr_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                   '<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                   '<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
                   '<w:jc w:val="center"/></w:pPr><w:r><w:rPr>'
                   '<w:rFonts w:ascii="宋体" w:hAnsi="宋体" w:eastAsia="宋体"/>'
                   '<w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr>'
                   '<w:t>%s</w:t></w:r></w:p></w:hdr>' % esc(header_text))

        zin = zipfile.ZipFile(TPL)
        items = {n: zin.read(n) for n in zin.namelist()}
        zin.close()

        rels = items["word/_rels/document.xml.rels"].decode("utf-8")
        add = ('<Relationship Id="rIdHdr" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>')
        for i, (name, _p) in enumerate(self.media):
            add += ('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/%s"/>'
                    % (101 + i, name))
        rels = rels.replace("</Relationships>", add + "</Relationships>")
        items["word/_rels/document.xml.rels"] = rels.encode("utf-8")

        ct = items["[Content_Types].xml"].decode("utf-8")
        ct = ct.replace("</Types>",
                        '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/></Types>')
        items["[Content_Types].xml"] = ct.encode("utf-8")

        items["word/document.xml"] = doc_xml.encode("utf-8")
        items["word/header1.xml"] = hdr_xml.encode("utf-8")
        for name, img_path in self.media:
            items["word/media/" + name] = open(img_path, "rb").read()

        out = zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED)
        for n, data in items.items():
            out.writestr(n, data)
        out.close()
        return path
