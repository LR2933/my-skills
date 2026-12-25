# -*- coding: utf-8 -*-
"""冒烟测试：生成一份两页样张，用来确认封面、页眉、页面边框、正文都正常。

    python3 scripts/demo.py /tmp/demo.docx
    soffice --headless --convert-to pdf /tmp/demo.docx --outdir /tmp
    pdfinfo /tmp/demo.pdf | awk '/^Pages/{print $2}'      # 应为 2
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from report import build

FIELDS = [("课程名称", "操作系统"), ("班    级", "计科24-1"), ("学    号", "2024000001"),
          ("姓    名", "张三"), ("指导教师", "王老师"),
          ("实验日期", "2026.10.8"), ("实验地点", "A101")]


def sample(d):
    d.label("实验名称：", "实验一  Linux 操作系统的使用")
    d.label("实验目的：")
    d.lines(["1. 熟悉 Linux 常用命令与用户管理；",
             "2. 掌握目录、文件的基本操作和权限设置。"])
    d.label("实验环境：")
    d.text("Ubuntu 20.04 LTS；Bash 5.0、gcc 9.4。")
    d.label("实验内容（算法、程序、步骤和方法）：")
    d.sub("一、目录与文件操作")
    d.text("在用户主目录下建立 lh 子树，练习 mkdir、cp、mv、rm 等命令，"
           "再用 chmod 修改权限，比较 644 与 a+x 的差别。")
    d.sub("二、shell 程序设计")
    d.text("shell 脚本首行用 #!/bin/sh 指明解释器，用 for 循环批量建立目录。")
    d.code("#!/bin/sh\nfor i in 0 1 2 3 4\ndo\n    mkdir us$i\ndone")
    d.label("实验结果（输入、输出、数据记录和计算）：")
    d.text("执行后 lh 下出现 2 个子目录和 3 个文件，权限位与预期一致。")
    d.label("实验总结：")
    d.blank(3)
    d.label("成绩评定：")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/demo.docx"
    build(sample, out, fields=FIELDS)
    print("built", out)
