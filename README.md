# my-skills

个人 Agent Skills 仓库，目前收录用于实机终端截图与课程实验报告排版的两个技能。

- lab-report-builder 负责写实验报告
- terminal-shots 负责在终端截图

课程实验报告适用于安徽理工大学计算机专业实验报告

## 技能一览

| 技能 | 作用 | 入口 |
|---|---|---|
| [`terminal-shots`](terminal-shots/SKILL.md) | 在后台 `Xvfb` 虚拟屏（未安装时回退 X11/XWayland 桌面）启动隔离 `xterm`，复刻用户真实终端（默认 Shell、提示符、路径、配色、字体、`LANG`）逐条执行命令并抓取实机截图，支持 `vim`/`gdb` 等全屏 TUI，附步骤映射 `README.md` | [`terminal-shots/SKILL.md`](terminal-shots/SKILL.md) |
| [`lab-report-builder`](lab-report-builder/SKILL.md) | 生成并排版可直接打印的中文课程实验报告 `.docx`（套用学校模板、控制页数预算与手写留白、嵌入源码与终端运行结果），并生成配套 `.txt` 实验总结；默认调用 `terminal-shots` 抓图，无图形会话或已有 `.txt` 日志时用 `scripts/term.py` 兜底 | [`lab-report-builder/SKILL.md`](lab-report-builder/SKILL.md) |

## 目录结构

```text
.
├── terminal-shots/
│   ├── SKILL.md
│   ├── scripts/
│   │   └── detect_terminal.sh   # 自动探测真实 Shell、LANG、DPI、字体与 16 色板
│   └── references/
│       ├── delivery.md          # 等价替换规则与截图交付 README 模板
│       └── pitfalls.md          # 常见陷阱与排错
├── lab-report-builder/
│   ├── SKILL.md
│   ├── assets/                  # 学校 Word 模板（base.docx / cover_head.xml）
│   ├── scripts/
│   │   ├── report.py            # 封面信息栏、页眉/边框、build()、src_range()、add_shot()
│   │   ├── docxgen.py           # OOXML 文档生成（Doc）
│   │   ├── term.py              # 无头/日志兜底渲染器（bash + Chrome）
│   │   ├── fit_blank.py         # 迭代测量手写留白行数
│   │   ├── summaries.py         # 生成配套 .txt 总结与字数校验
│   │   └── demo.py              # 2 页冒烟样张
│   └── references/
│       ├── layout.md            # 版式参数与封面表格几何
│       └── pitfalls.md          # 排版、转换与截图常见问题
├── .agents/skills/writing-for-agents/  # 第三方公开技能（见 skills-lock.json）
└── skills-lock.json
```

## 依赖安装（Debian / Ubuntu）

### `terminal-shots`

```bash
# 必需
sudo apt install xterm xdotool tmux imagemagick

# 推荐（后台静默抓拍不打扰桌面，并在 Xvfb 内同步真实 Xft.dpi）
sudo apt install xvfb x11-xserver-utils
```

### `lab-report-builder`

```bash
# 必需（soffice / pdfinfo / pdftotext / ImageMagick）
sudo apt install libreoffice poppler-utils imagemagick

# 仅无头兜底脚本 scripts/term.py 需要 google-chrome
```

## 安装到 Agent 技能目录

通过软链挂载到 `~/.agents/skills/`（改动仓库后即时生效）：

```bash
ln -s "$(pwd)/terminal-shots" ~/.agents/skills/terminal-shots
ln -s "$(pwd)/lab-report-builder" ~/.agents/skills/lab-report-builder
```

## 关键特性

### `terminal-shots`

- **忠实还原真实终端**：`scripts/detect_terminal.sh` 仅读取样式项，按优先级探测 Ghostty、Kitty、Alacritty、Xresources、GNOME Terminal 配置，保留默认 Shell、`LANG`、提示符（如 oh-my-zsh / Powerlevel10k / starship）、路径格式、右侧提示符与 TrueColor。
- **后台零打扰抓拍**：`USE_XVFB=auto`（默认）在检测到 `Xvfb` 时自动分配空闲显示号并起 `2560x2560x24` 虚拟屏，同步真实 `Xft.dpi`，不弹窗、不抢焦点；可通过 `USE_XVFB=1` 强制 `Xvfb`、`USE_XVFB=0` 强制真实 `$DISPLAY`。
- **稳定键入与裁切**：使用 `tmux send-keys -l` 字面量发送命令（避免 XWayland 漏字，兼容中文与 `;;`/`&`/`|`）；通过 `standard_deviation` 检测空屏（兼容深浅主题），仅裁掉底部空白以保留左右边距与右侧提示符。

### `lab-report-builder`

- **默认实机抓图**：优先按 `terminal-shots` 抓取真实终端样式 PNG 并通过 `d.image()` 插入报告；仅在无 `$DISPLAY` 或需重绘已有 `.txt` 会话日志时回退到 `scripts/term.py` / `report.add_shot()`。
- **可控排版与留白**：支持按页数预算逐轮缩减与核页，`fit_blank.py` 自动迭代测量「实验总结」手写留白行数，避免「成绩评定」孤行溢出。
- **冒烟自检**：

```bash
python3 lab-report-builder/scripts/demo.py /tmp/demo.docx
soffice --headless --convert-to pdf /tmp/demo.docx --outdir /tmp
pdfinfo /tmp/demo.pdf | awk '/^Pages/{print $2}'   # 预期为 2
```

## 维护说明

- 编写与重构技能文档时参考仓库内的 [`writing-for-agents`](.agents/skills/writing-for-agents/SKILL.md)（来源：`mattpocock/skills`，版本锁定于 [`skills-lock.json`](skills-lock.json)）。
- 修改 `terminal-shots` 后可运行 `bash terminal-shots/scripts/detect_terminal.sh` 检查探测结果，并在 `Xvfb` 下抓取样图核对配色、字体、提示符与清理状态。
