---
name: terminal-shots
description: 在 X11 桌面通过真实 xterm 窗口逐条键入命令并抓取实机终端截图（白底教材风、支持 vim/gdb 等全屏 TUI），附步骤映射 README。需要真实窗口抓拍或把操作过程截下来插进实验报告时使用；若只需无头批量渲染终端输出，可由 lab-report-builder 的 scripts/term.py 处理。
---

# 实机终端截图（terminal-shots）

把实验指导中的操作步骤转为一组**实机抓拍**的终端截图，并交付「截图 ↔ 步骤 ↔ 命令」映射 `README.md`。

**适用边界**：仅覆盖终端/CLI 与 TUI 步骤；图形界面安装/IDE 操作和纯文字分析报告不适用，需在交付说明中单独标注。

## 核心底线

- **实机抓拍**：每张图均在本机隔离 `xterm` 窗口中真实键入命令并按窗口 ID 截取，保留命令行与输出同屏；保持原画面，不做文本替换、后期合成或输出伪造。
- **脱敏**：对 `set`、`env`、`export`、`alias`、历史记录或配置文件等易泄露信息的命令先拦截脱敏；已抓拍到 token、密码、内网地址或真实姓名的图片立即删除重拍。

## 工作流

### 1. 环境自检

```bash
echo "DISPLAY=$DISPLAY  SESSION=$XDG_SESSION_TYPE"
for c in xterm xdotool import convert identify tmux; do printf "%-8s " "$c"; command -v "$c" || echo "(缺)"; done
fc-list | grep -i "dejavu sans mono" | head -1
```

| 依赖 | 安装包（Debian/Ubuntu） |
|---|---|
| `xterm` | `sudo apt install xterm` |
| `xdotool` | `sudo apt install xdotool` |
| `tmux` | `sudo apt install tmux` |
| `import` / `convert` / `identify` | `sudo apt install imagemagick` |

若步骤需要 `sudo`，在开工前向用户确认权限或密码，避免中途阻塞。

**完成标准**：6 个命令与 `DejaVu Sans Mono` 均可用，`$DISPLAY` 已确认，`sudo` 需求已提前对齐。

### 2. 启动隔离终端会话

标准配置：`DejaVu Sans Mono` 22pt、白底 `#FFFFFF` 深灰字 `#333333`、`76×49` 列行（窗口宽 `1376px`，加 1px 边框后 `1378px`）、`LANG=en_US.UTF-8`、无彩色提示符 `[\u@\h \W]\$`（如 `[user@host ~]$`）、专用 `tmux` socket。用 `--noprofile --norc` 绕过 `starship`/`oh-my-zsh`。

```bash
export DISPLAY="${DISPLAY:-:1}"   # 替换为步骤 1 实测值
SOCK=labshot

xterm -fa 'DejaVu Sans Mono' -fs 22 \
      -bg '#FFFFFF' -fg '#333333' \
      -geometry 76x49 -title labshot \
      -e bash --noprofile --norc -c "
        export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
        export PS1='[\\u@\\h \\W]\\\$ '
        exec tmux -L $SOCK new-session -A -s lab
      " &
sleep 2

WIN=$(xdotool search --name '^labshot$' | head -1)
test -n "$WIN" || { echo "未找到 labshot 窗口"; exit 1; }
xdotool windowsize "$WIN" 1376 1300
xdotool windowactivate --sync "$WIN"
tmux -L "$SOCK" set -g status off
tmux -L "$SOCK" set -g history-limit 5000
```

若提示符仍被覆盖，再执行 `tmux -L "$SOCK" send-keys 'export PS1="[\\u@\\h \\W]\\$ "' Enter`。

**完成标准**：`$WIN` 非空，窗口呈白底、无状态栏、无彩色提示符。

### 3. 封装动作并拍样图

```bash
send() {   # 逐字符键入并回车
  test -n "$WIN" || { echo "WIN 为空"; return 1; }
  xdotool windowactivate --sync "$WIN"
  xdotool type --window "$WIN" --delay 30 --clearmodifiers -- "$1"
  xdotool key --window "$WIN" Return
  sleep "${2:-1.2}"
}

shot() {   # 抓窗 → 检全白 → 裁白边 → 统一 1376px 宽 → 加 1px 灰框
  test -n "$WIN" || { echo "WIN 为空"; return 1; }
  import -window "$WIN" /tmp/_raw.png
  MEAN=$(convert /tmp/_raw.png -format "%[fx:mean]" info:)
  awk "BEGIN{exit ($MEAN > 0.99)}" || { echo "警告：疑似全白画面 mean=$MEAN ($1)"; return 1; }
  convert /tmp/_raw.png -fuzz 1% -trim +repage /tmp/_t.png
  H=$(identify -format "%h" /tmp/_t.png)
  convert /tmp/_t.png -gravity west -background white -extent "1376x${H}" \
          -bordercolor '#CCCCCC' -border 1 "$1"
}
```

先执行 `shot /tmp/step01.png` 给用户确认风格（字号、提示符、清晰度）。

**完成标准**：样图非全白、宽度 1378px、字号清晰、提示符符合预期。

### 4. 按子实验执行并分段交付

- **单行命令**：`send 'ls -al /'` → `shot "实验1截图/1-2_目录操作/1-2-01_ls-al-root.png"`。
- **多行结构**（`if`/`for`/`while`/`case`）：逐行 `send`，每行回车一次，让 bash 显示 `>` 续行提示符。
- **清屏**：`clear` 单独发一行并等待 1s，再发下一条命令。
- **全屏程序**（`vim`/`less`/`gdb`）：启动后 `sleep 2` 再抓拍，拍完立即退出（如 `send ':wq' 2`）。
- **命名**：`{实验号}-{子步号}-{两位序号}_{英文小写连字符含义}.png`，按执行顺序连续编号。
- **等价替换**：教材环境与本机有差异时按等价操作执行，并记录替换原因（对照见 [`references/delivery.md`](references/delivery.md)）。
- **分段交付**：每完成一个子实验，向用户汇报本组张数、覆盖步骤与异常/跳过项。

**完成标准**：所有可执行步骤已截图且命名连续；受阻或跳过步骤已记录原因。

### 5. 全量校验与脱敏

逐张核对截图：

```bash
for f in 实验X截图/*/*.png; do
  printf "%s  mean=%s  size=%s\n" "$f" \
    "$(convert "$f" -format '%[fx:mean]' info:)" \
    "$(identify -format '%wx%h' "$f")"
done
```

**完成标准**：
- 无全白/半渲染图（`mean < 0.99`）、宽度统一为 `1378px`；
- 每张图提示符一致，且同时可见输入命令与对应输出；
- 含环境变量、历史记录或配置的截图均已完成人工/视觉**脱敏**确认。

### 6. 交付 README 并清理现场

按 [`references/delivery.md`](references/delivery.md) 的目录结构与模板生成 `README.md`，确保表格与图片文件 1:1 对应且完整记录所有**等价替换**，然后清理会话与临时文件：

```bash
tmux -L labshot kill-server
xdotool search --name '^labshot$' windowkill 2>/dev/null
rm -f /tmp/_raw.png /tmp/_t.png
```

**完成标准**：`README.md` 与截图文件集合完全一致（无缺漏、无多余）；`labshot` 会话/窗口已关闭，临时文件已删除。

## 按需参考

- 遇到提示符被覆盖、按键无反应、`;;`/`&`/`|` 被吞、中文错位、窗口尺寸锁死、全白半渲染、`pkill` 误杀或敏感命令拦截时，读 [`references/pitfalls.md`](references/pitfalls.md)。
- 查常见教材环境**等价替换**规则、目录示例或 `README.md` 模板时，读 [`references/delivery.md`](references/delivery.md)。
