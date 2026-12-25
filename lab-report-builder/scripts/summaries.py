# -*- coding: utf-8 -*-
"""每份报告配一份 txt 版“实验总结”，放在报告所在目录，文件名与报告对应。

约定（来自实际交付习惯）：
- 一份报告一份总结，绝不再写进报告 docx 里；
- 纯文本 UTF-8，不加 Markdown 标记——它是手写时的抄写稿；
- 正文一段话，50 字左右，概括“做了什么 / 用了什么方法”；
- 文件名把“实验报告”换成“实验总结”，其余保持一致。

    from summaries import write_summary
    write_summary("操作系统实验报告一（实验1 Linux操作系统的使用）.docx",
                  "完成用户管理、目录与文件操作……")
"""
import os


def summary_path(report_docx):
    """报告 → 总结路径：同目录，文件名从「实验报告」处换成「实验总结」。

    「操作系统实验报告一（实验1 …）.docx」→「实验总结一（实验1 …）.txt」
    """
    stem = os.path.splitext(os.path.basename(report_docx))[0]
    if "实验报告" in stem:
        name = "实验总结" + stem.split("实验报告", 1)[1]
    else:
        name = "实验总结" + stem
    return os.path.join(os.path.dirname(os.path.abspath(report_docx)), name + ".txt")


def write_summary(report_docx, body, title=None):
    """写一份 txt 总结：标题行 + 对应报告行 + 空行 + 一段正文。"""
    stem = os.path.splitext(os.path.basename(report_docx))[0]
    path = summary_path(report_docx)
    head = title or os.path.splitext(os.path.basename(path))[0]
    text = "%s\n对应《%s》\n\n%s\n" % (head, stem, body.strip())
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def check_length(body, low=40, high=80):
    """50 字左右：太短信息量不够，太长手写放不进报告留白。"""
    n = len(body.strip())
    return (low <= n <= high), n
