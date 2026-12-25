# -*- coding: utf-8 -*-
"""自动测量“实验总结”栏能留几行空白，使“成绩评定：”正好落在末页底部。

思路：空白行是固定行高的空段落（实测 10.5pt / 1.25 倍行距时约 24.9pt 一行）。
先建一次、转 PDF、读出“成绩评定”的底边 y，再按行高推算还能加几行，循环收敛。

    from fit_blank import fit_blanks

    def make(n):
        def report(d):
            ...
            d.label("实验总结：")
            d.blank(n)
            d.label("成绩评定：")
        path = "/tmp/try.docx"
        build(report, path, fields=FIELDS)
        return path

    n = fit_blanks(make)          # 例如 11
"""
import os, re, subprocess

A4_TEXT_BOTTOM = 769.9     # 正文底边（页高 841.9 - 下边距 72）


def convert_pdf(docx_path):
    out_dir = os.path.dirname(os.path.abspath(docx_path)) or "."
    pdf_path = os.path.join(out_dir, os.path.splitext(os.path.basename(docx_path))[0] + ".pdf")
    if os.path.exists(pdf_path):
        os.remove(pdf_path)
    res = subprocess.run(
        ["soffice", "--headless", "--convert-to", "pdf", "--outdir", out_dir, docx_path],
        capture_output=True, text=True)
    if res.returncode != 0 or not os.path.exists(pdf_path):
        raise RuntimeError("soffice 转换 PDF 失败：%s" % (res.stderr.strip() or res.stdout.strip()))
    return pdf_path


def measure(pdf, label="成绩评定"):
    """返回 (总页数, label 所在页, label 的底边 y)。"""
    info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    for pg in (pages, pages - 1):
        if pg < 1:
            continue
        txt = subprocess.run(["pdftotext", "-bbox", "-f", str(pg), "-l", str(pg), pdf, "-"],
                             capture_output=True, text=True).stdout
        for m in re.finditer(r'<word xMin="[\d.]+" yMin="([\d.]+)" xMax="[\d.]+" '
                             r'yMax="([\d.]+)">([^<]*)</word>', txt):
            if label.rstrip("：") in m.group(3):
                return pages, pg, float(m.group(2))
    return pages, None, None


def fit_blanks(build_with_n, docx_path="/tmp/_fit.docx", label="成绩评定",
               limit=760.0, pitch=24.9, max_rounds=6, verbose=True):
    """build_with_n(n) 生成 docx 并返回路径；返回合适的空白行数。"""
    n = 1
    best = 1
    for _ in range(max_rounds):
        path = build_with_n(n) or docx_path
        pdf = convert_pdf(path)
        pages, pg, ymax = measure(pdf, label)
        if pg is None:
            raise RuntimeError("没找到“%s”，检查标签文字" % label)
        ok = (pg == pages) and (ymax <= limit)
        if verbose:
            print("  留白 %2d 行 → %d 页，标签在第 %d 页底部 y=%.1f %s"
                  % (n, pages, pg, ymax, "OK" if ok else "溢出"))
        if not ok:
            return max(1, n - 1)
        best = n
        step = int((limit - ymax) // pitch)
        if step <= 0:
            return n
        n += step
    return best


def pixel_map(png, width, height, x_range, y_range, cols=110, rows=46):
    """把页面某块区域降采样成字符图——没有视觉能力时用来自检版面高度差。"""
    raw = "/tmp/_page.gray"
    subprocess.run(["convert", png, "-colorspace", "gray", "-depth", "8", "gray:" + raw], check=True)
    d = open(raw, "rb").read()
    chars = " .:-=+*#%@"
    x0, x1 = x_range
    y0, y1 = y_range
    out = []
    for r in range(rows):
        line = ""
        for c in range(cols):
            xs0 = x0 + (x1 - x0) * c // cols
            xs1 = max(xs0 + 1, x0 + (x1 - x0) * (c + 1) // cols)
            ys0 = y0 + (y1 - y0) * r // rows
            ys1 = max(ys0 + 1, y0 + (y1 - y0) * (r + 1) // rows)
            tot = n = 0
            for y in range(ys0, ys1):
                base = y * width
                for x in range(xs0, xs1):
                    tot += d[base + x]
                    n += 1
            line += chars[int((255 - tot / n) / 255 * (len(chars) - 1))]
        out.append(line)
    return "\n".join(out)
