---
name: lab-report-builder
description: 生成并排版可直接打印的中文课程实验报告 `.docx`（套用学校模板、控制页数预算与手写留白、嵌入源码片段与终端运行结果），并为每份报告生成配套 `.txt` 实验总结。用户提到实验报告、实验总结、实验指导书或要把运行结果放进 Word 报告时使用。
---

# 实验报告排版（lab-report-builder）

技能自带可运行脚本（`assets/base.docx` 与 `cover_head.xml` 为**安徽理工大学计算机科学与工程学院**模板：`base.docx` 提供样式/主题/字体表和 `rId2` 校徽图，正文页眉文字由 `docxgen.py` 动态写入 `word/header1.xml`）。外部命令依赖：`soffice`、`pdfinfo`、`pdftotext`、`identify`/`convert`（ImageMagick）；默认实机截图委托给 `terminal-shots` 技能（推荐 `Xvfb` 后台静默抓拍，另需 `xterm`、`xdotool`、`tmux`；无 `Xvfb` 时回退真实 `$DISPLAY`），无头兜底 `term.py` 另需 `google-chrome`。

```
scripts/
├── report.py      # 封面信息栏、页面边框与页眉、build()、src_range()、add_shot()
├── docxgen.py     # OOXML 生成：Doc（label/sub/text/lines/blank/code/image/table/save）
├── term.py        # 无头/日志兜底：伪终端跑命令 + Chrome 渲染终端截图
├── fit_blank.py   # 迭代测量“实验总结”手写留白行数 + pixel_map() 区域字符图
├── summaries.py   # 生成同目录配套 txt 总结 + check_length()
└── demo.py        # 冒烟测试：生成 2 页样张
```

## 先定分支与约束

开工前先确认三项约束（未说明则先问清）：

1. **分几份**：多个实验合成一份，还是每个实验一份。
2. **页数预算**：每份页数上限（例如 ≤6 页），它决定后续裁剪强度。
3. **手写留白**：实验总结、成绩评定是留白手写还是打印。

并从用户输入或材料中读取封面字段（课程名称、班级、学号、姓名、指导教师、实验日期、实验地点）；缺失字段直接询问，避免猜测。

| 决策点 | 分支 A | 分支 B |
|---|---|---|
| 模板来源 | 未另给模板且适用自带学校模板 → 直接用 `report.build()` | 用户另给 `.docx` 模板 → 以该文件为骨架解包修改，保留其原有排版、样式与文档结构，使内容与模板格式一致 |
| 终端截图 | 优先调用 `terminal-shots` 技能抓取真实终端样式 PNG（复刻 Shell/提示符/路径/配色/字体，支持 TUI）→ 用 `d.image()` 插图 | 无图形会话（无 `$DISPLAY`）或已有 `.txt` 会话日志 → 兜底用 `scripts/term.py` / `report.add_shot()`（Ubuntu 深色主题） |
| 配套总结 | 需要独立手写抄写稿 → 执行步骤 7（`scripts/summaries.py`） | 用户明确不需要 → 跳过步骤 7 |

## 核心底线

- **模板权威**：以目标 `.docx` 模板为最终格式依据，保留其原有样式、边距、字体与结构，只替换内容。
- **真实输出**：仅嵌入真实执行得到的终端输出与截图；缺权限、缺工具等导致无法运行的步骤如实标明跳过原因。

## 工作流

### 1. 读全输入并锁定栏目

```bash
pdftotext -layout 实验指导.pdf - | head -80              # 实验要求与期望输出
pandoc -t markdown 模板.docx                             # 整体结构
unzip -p 模板.docx word/document.xml | head -c 3000      # 真实 XML 格式
```

确认模板固定栏目顺序（常见为：实验名称 / 实验目的 / 实验环境 / 实验内容 / 实验结果 / 实验总结 / 成绩评定）。

**完成标准**：明确每个实验的标题/步骤/期望输出、最终份数、页数上限、留白栏位和栏目顺序。

### 2. 冒烟验证并搭建骨架

先运行 `python3 scripts/demo.py /tmp/demo.docx`，确认能转出 2 页 PDF（封面 + 正文）；再按以下接口编写构建脚本：

```python
import sys; sys.path.insert(0, "scripts")
from report import build, src_range

def make_report(d):
    d.label("实验名称：", "实验一  <实验标题>")
    d.label("实验目的：")
    d.lines(["1. ……", "2. ……"])
    d.label("实验环境：")
    d.text("Ubuntu 20.04 LTS；gcc 9.4。")
    d.label("实验内容（算法、程序、步骤和方法）：")
    d.sub("一、<子实验标题>")
    d.text("……")
    d.code(src_range("prog.c", "int main", "}"))   # 函数级关键片段
    d.label("实验结果（输入、输出、数据记录和计算）：")
    d.text("……")
    d.label("实验总结：")
    d.blank(3)
    d.label("成绩评定：")

build(make_report, "报告.docx", fields=[
    ("课程名称", "<课程名>"), ("班    级", "<班级>"), ("学    号", "<学号>"),
    ("姓    名", "<姓名>"), ("指导教师", "<教师>"),
    ("实验日期", "<日期>"), ("实验地点", "<地点>")])
```

`Doc` 常用方法：`label(text, value=None)`、`sub()`、`text()`、`lines()`、`blank(n)`、`code()`、`image()`、`table()`。

**完成标准**：`demo.py` 通过，且构建脚本可独立重复生成目标 `.docx`。

### 3. 填入内容、代码与真实输出

- 源码用 `src_range()` 截取函数级关键行；长输出先压缩（合并连续相同行、每个时间片一行、单行 ≤82 列）。
- **默认截图（`terminal-shots` 实机抓拍）**：按 `terminal-shots` 技能在真实终端样式的隔离 `xterm` 窗口中抓取 PNG（建议把截图集中存放在 `截图/` 目录并保留步骤映射），再通过 `d.image()` 插入报告（可按版面在 `9.4–14` cm 间调整宽度）：

```python
d.image("截图/2-1_sched.png", width_cm=11.0, caption="图 2-1  调度结果")
```

- **兜底截图（无 `$DISPLAY` 或已有 `.txt` 日志）**：仅在无图形会话或需重绘已有纯文本会话日志时使用 `term.py` / `report.add_shot()`：

```python
import term
text = term.run_session(["gcc -Wall -o sched sched.c", ("./sched", 1.5)], cwd=SRC)
term.render(text, "shot.png", title="user@ubuntu: ~/os-lab")
```

或把已有真实会话日志交给 `report.add_shot(d, "out.txt", "2-1", "调度结果")`。

**完成标准**：每个实验的栏目按模板顺序填齐，所有代码/输出均为真实内容，受限未跑的步骤已在正文中注明原因。

### 4. 控制页数预算（逐轮核页）

超出页数预算时，按顺序逐轮缩减：**图片张数 → 代码长度 → 重复解释 → 图表二选一**。每改一轮立即删除旧 PDF、转新 PDF 并查页数：

```bash
rm -f 报告.pdf && soffice --headless --convert-to pdf 报告.docx --outdir .
pdfinfo 报告.pdf | awk '/^Pages/{print $2}'
```

**完成标准**：总页数 ≤ 目标上限，且未出现因一次性删减过多导致的内容缺失。

### 5. 测量手写留白

- `实验总结：` 默认用 `d.blank(3)`（实测约 24.9pt/行）；`成绩评定：` 只占一行。
- 需要让留白填满末页剩余空间时，调用 `scripts/fit_blank.py`（默认留余量防 Word 重排），**用返回的 `n` 重新生成最终报告**：

```python
from fit_blank import fit_blanks
n = fit_blanks(lambda n: build(make_report(n), "/tmp/try.docx", fields=FIELDS))
build(make_report(n), "报告.docx", fields=FIELDS)
```

**完成标准**：已用最终 `n` 重建报告，`成绩评定：` 与前文同页且未溢出到新页。

### 6. 验收排版

```bash
rm -f 报告.pdf && soffice --headless --convert-to pdf 报告.docx --outdir .
pdfinfo 报告.pdf | awk '/^Pages/{print $2}'         # 核对页数
pdftotext -f <末页> -l <末页> 报告.pdf - | sed '/^$/d'  # 核对末页无孤行
```

无视觉工具时，可用 `fit_blank.pixel_map()` 把指定区域转成灰度字符图核对封面左右底边是否齐平：

```python
from fit_blank import pixel_map
print(pixel_map("/tmp/p-1.png", 1654, 2339, (380, 1290), (1120, 1300)))
```

**完成标准**：页数达标、末页饱满无孤行、封面信息栏下划线与左右文字相对齐平。

### 7. 生成配套总结并交付

**每份报告配一份独立 `.txt` 配套总结**（与报告留白内的手写区分离）：

- 路径与格式：与 `.docx` 同目录，文件名从「实验报告」起替换为「实验总结」（如 `操作系统实验报告一（实验1 …）.docx` → `实验总结一（实验1 …）.txt`）；UTF-8 纯文本，首行标题、第二行「对应《报告名》」、空行、一段正文。
- 正文要求：**50 字左右**（`check_length()` 默认 40–80 字），直接概括关键命令、算法名、方法与现象，写成便于手写誊抄的一段话。

```python
from summaries import write_summary, check_length
body = "完成用户管理、目录与文件操作、shell 脚本编写及 gcc、gdb 调试，理解了权限位与命令的对应关系。"
ok, n = check_length(body)
assert ok, f"长度 {n} 超出 40~80 字"
write_summary("实验报告/操作系统实验报告一（实验1 Linux操作系统的使用）.docx", body)
```

交付时将 `.docx` 与同名 `.txt` 放回课程目录并保留构建脚本，说明：每份页数、包含哪些实验、哪些栏位留白手写、总结文件清单。

**完成标准**：每份交付 `.docx` 都有对应 `.txt` 且 `check_length()` 返回 `True`；构建脚本已留存；目录内仅保留 `.docx`（若曾转换 `.doc`，原件或中间产物已按需清理）。

## 按需参考

- 调整版式参数、封面表格几何、页边距/页眉/边框或手写 OOXML 片段时，读 [`references/layout.md`](references/layout.md)。
- 遇到行高撑开、空行翻倍、转换缓存、字体替代误差或截图清晰度问题时，读 [`references/pitfalls.md`](references/pitfalls.md)。
