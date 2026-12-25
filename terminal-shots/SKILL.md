---
name: terminal-shots
description: 在后台 Xvfb 虚拟屏（或回退 X11/XWayland 桌面）通过 xterm 窗口复刻用户真实终端环境（Shell、提示符、路径、配色、字体与语言）逐条键入命令并抓取实机终端截图（支持 vim/gdb 等全屏 TUI），附步骤映射 README。需要真实窗口抓拍或把操作过程截下来插进实验报告时使用；若只需无头批量渲染终端输出，可由 lab-report-builder 的 scripts/term.py 处理。
---

# 实机终端截图（terminal-shots）

把实验指导中的操作步骤转为一组**实机抓拍**的终端截图，外观、Shell、提示符、路径格式、配色与字体均与用户真实终端保持一致，并交付「截图 ↔ 步骤 ↔ 命令」映射 `README.md`。

**适用边界**：仅覆盖终端/CLI 与 TUI 步骤；图形界面安装/IDE 操作和纯文字分析报告不适用，需在交付说明中单独标注。

## 核心底线

- **实机抓拍**：每张图均在本机隔离 `xterm` 窗口中加载用户真实 Shell 配置、真实键入命令并按窗口 ID 截取，保留命令行与输出同屏；保持原画面，不做文本替换、后期合成或输出伪造。
- **忠实还原**：继承用户真实默认 Shell（及其 `.zshrc`/`.bashrc`/`oh-my-zsh`/`p10k`/`starship` 等配置）、提示符、路径显示方式、语言环境 `LANG`、字体字号与终端配色；仅在用户明确要求时覆盖背景/字体等样式。
- **脱敏**：对 `set`、`env`、`export`、`alias`、历史记录或配置文件等易泄露信息的命令先拦截脱敏；已抓拍到 token、密码、内网地址或真实姓名的图片立即删除重拍。

## 工作流

### 1. 环境自检与真实终端探测

```bash
echo "DISPLAY=$DISPLAY  SESSION=$XDG_SESSION_TYPE"
for c in xterm xdotool import convert identify tmux Xvfb xrdb; do printf "%-8s " "$c"; command -v "$c" || echo "(缺)"; done
SKILL_DIR="$HOME/.agents/skills/terminal-shots"   # 实际路径按安装位置调整
bash "$SKILL_DIR/scripts/detect_terminal.sh"
```

| 依赖 | 安装包（Debian/Ubuntu） | 必要性 |
|---|---|---|
| `xterm` | `sudo apt install xterm` | 必需 |
| `xdotool` | `sudo apt install xdotool` | 必需 |
| `tmux` | `sudo apt install tmux` | 必需 |
| `import` / `convert` / `identify` | `sudo apt install imagemagick` | 必需 |
| `Xvfb` | `sudo apt install xvfb` | 推荐（后台静默抓拍，不弹窗不打扰用户；未装时回退真实 `$DISPLAY`） |
| `xrdb` | `sudo apt install x11-xserver-utils` | 推荐（在 `Xvfb` 内同步真实 `Xft.dpi`） |

若 `TERM_SOURCE=fallback`，说明未自动读到终端配置，开工前向用户确认期望的背景、前景与字体；若 `Xvfb` 缺失，提前说明将回退到真实桌面弹窗抓拍（建议用户安装 `xvfb`）；若步骤需要 `sudo`，也提前确认权限或密码，避免中途阻塞。

**完成标准**：必需的 6 个命令均可用，已确认抓拍模式（`Xvfb` 静默 / 真实 `$DISPLAY`），`detect_terminal.sh` 输出的 Shell、语言、字体与配色已核对（必要时已和用户确认）。

### 2. 启动还原真实终端的隔离会话

`detect_terminal.sh` 会自动读取 Ghostty、Kitty、Alacritty、Xresources 或 GNOME Terminal 的配色、16 色调色板、字体与字号，并探测用户真实默认 Shell 与 `LANG`（仅读取样式项，不接触凭据）。**先在真实 `$DISPLAY` 上完成探测，再切到 `Xvfb` 虚拟屏启动 `xterm`**——这样既能继承真实 DPI/配色，又完全不弹窗、不抢焦点、不打扰用户工作。

可通过 `USE_XVFB` 控制模式：`auto`（默认，有 `Xvfb` 就静默抓拍，无则回退真实 `$DISPLAY`）、`1`（强制 `Xvfb`）、`0`（强制真实 `$DISPLAY`）。

```bash
SOCK=labshot
USE_XVFB="${USE_XVFB:-auto}"
eval "$(bash "$SKILL_DIR/scripts/detect_terminal.sh")"
SHOT_DPI="${SHOT_DPI:-$XFT_DPI}"
XVFB_PID=""

if [[ "$USE_XVFB" != "0" ]] && command -v Xvfb >/dev/null 2>&1; then
  for d in $(seq 99 120); do
    if [[ ! -e "/tmp/.X${d}-lock" ]]; then DISP="$d"; break; fi
  done
  test -n "${DISP:-}" || { echo "无可用 Xvfb 显示编号"; exit 1; }
  Xvfb ":$DISP" -screen 0 2560x2560x24 -nolisten tcp -dpi "$SHOT_DPI" >/dev/null 2>&1 &
  XVFB_PID=$!
  echo "$XVFB_PID" > /tmp/labshot_xvfb.pid
  export DISPLAY=":$DISP"
  sleep 0.5
  kill -0 "$XVFB_PID" || { echo "Xvfb 启动失败"; exit 1; }
  if command -v xrdb >/dev/null 2>&1; then
    printf 'Xft.dpi: %s\n' "$SHOT_DPI" | xrdb -merge
  fi
  SHOT_MODE="Xvfb (:$DISP, ${SHOT_DPI}dpi)"
elif [[ "$USE_XVFB" == "1" ]]; then
  echo "未安装 Xvfb（sudo apt install xvfb）"; exit 1
else
  export DISPLAY="${DISPLAY:-:1}"   # 替换为步骤 1 实测值
  SHOT_MODE="desktop ($DISPLAY)"
fi
echo "SHOT_MODE=$SHOT_MODE"

PAL_ARGS=()
for i in $(seq 0 15); do
  var="TERM_COLOR_${i}"
  [[ -n "${!var:-}" ]] && PAL_ARGS+=(-xrm "XTerm*color${i}: ${!var}")
done

tmux -L "$SOCK" kill-server 2>/dev/null || true

xterm -name labshot \
      -fa "$TERM_FONT" -fs "$TERM_FS" \
      -bg "$TERM_BG" -fg "$TERM_FG" -cr "$TERM_CR" \
      -xrm "XTerm*termName: xterm-256color" \
      -xrm "XTerm*vt100.utf8: true" \
      -xrm "XTerm*internalBorder: 12" \
      -xrm "XTerm*scrollBar: false" \
      -xrm "XTerm*allowSendEvents: true" \
      "${PAL_ARGS[@]}" \
      -geometry 76x40 -title labshot \
      -e env TERM=xterm-256color LANG="$REAL_LANG" \
        tmux -L "$SOCK" -f /dev/null \
          start-server \; \
          set -g status off \; \
          set -g history-limit 5000 \; \
          set -g default-terminal tmux-256color \; \
          set -ga terminal-features ',xterm-256color:RGB' \; \
          new-session -A -s lab "exec '$REAL_SHELL' -l" &
XPID=$!
sleep 3

WIN=$(xdotool search --pid "$XPID" 2>/dev/null | tail -1)
[[ -n "$WIN" ]] || WIN=$(xdotool search --classname '^labshot$' 2>/dev/null | tail -1)
test -n "$WIN" || { echo "未找到 labshot 窗口"; exit 1; }
echo "WIN=$WIN  PANE=$(tmux -L "$SOCK" display-message -p '#{pane_width}x#{pane_height}')"
```

按需切换到实验目标目录后，提示符里的路径会随真实 Shell 规则自然更新。

**完成标准**：`$WIN` 非空；若使用 `Xvfb` 则用户桌面无弹窗；窗口字体、背景、配色、提示符与路径显示方式和用户真实终端一致；无 tmux 状态栏；列数约 70–84 列便于阅读与排版。

### 3. 封装动作并拍样图

`shot()` 使用标准差检空屏（兼容深浅主题），并通过 `%@` **仅裁掉底部空白**，完整保留左/右边距与右侧提示符（如 Powerlevel10k 时间戳）。

```bash
send() {   # 字面量键入（不漏字、兼容中文及 ;;&|）并回车
  test -n "$WIN" || { echo "WIN 为空"; return 1; }
  tmux -L "$SOCK" send-keys -t lab -l -- "$1"
  tmux -L "$SOCK" send-keys -t lab Enter
  sleep "${2:-1.2}"
}

shot() {   # 抓窗 → 检空屏（兼容深浅主题） → 仅裁底部留白 → 等宽输出
  test -n "$WIN" || { echo "WIN 为空"; return 1; }
  import -window "$WIN" /tmp/_raw.png
  STD=$(convert /tmp/_raw.png -format "%[fx:standard_deviation]" info:)
  awk "BEGIN{exit ($STD < 0.005)}" || { echo "警告：疑似空白画面 std=$STD ($1)"; return 1; }
  RAW_W=$(identify -format "%w" /tmp/_raw.png)
  RAW_H=$(identify -format "%h" /tmp/_raw.png)
  AT=$(convert /tmp/_raw.png -fuzz 2% -format "%@" info:)
  IFS='x+' read -r _ TH _ TY <<< "$AT"
  CROP_H=$((TY + TH + 20))
  (( CROP_H > RAW_H )) && CROP_H="$RAW_H"
  convert /tmp/_raw.png -crop "${RAW_W}x${CROP_H}+0+0" +repage "$1"
}
```

先执行 `shot /tmp/step01.png` 给用户确认与真实终端的一致度（配色、字体、提示符、路径、清晰度）。

**完成标准**：样图非空屏、提示符与真实终端一致、右侧提示符未被裁切、字号清晰。

### 4. 按子实验执行并分段交付

- **单行命令**：`send 'ls -al /'` → `shot "实验1截图/1-2_目录操作/1-2-01_ls-al-root.png"`。
- **多行结构**（`if`/`for`/`while`/`case`）：逐行 `send`，每行回车一次，保留真实 Shell 的续行提示符。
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
  printf "%s  std=%s  size=%s\n" "$f" \
    "$(convert "$f" -format '%[fx:standard_deviation]' info:)" \
    "$(identify -format '%wx%h' "$f")"
done
```

**完成标准**：
- 无空白/半渲染图（`std >= 0.005`）、所有截图宽度与样图一致；
- 每张图提示符与路径风格符合用户真实终端，且同时可见输入命令与对应输出；
- 含环境变量、历史记录或配置的截图均已完成人工/视觉**脱敏**确认。

### 6. 交付 README 并清理现场

按 [`references/delivery.md`](references/delivery.md) 的目录结构与模板生成 `README.md`，确保表格与图片文件 1:1 对应且完整记录所有**等价替换**，然后清理会话与临时文件：

```bash
tmux -L labshot kill-server 2>/dev/null || true
xdotool search --classname '^labshot$' windowkill 2>/dev/null || true
if [[ -f /tmp/labshot_xvfb.pid ]]; then
  kill "$(cat /tmp/labshot_xvfb.pid)" 2>/dev/null || true
  rm -f /tmp/labshot_xvfb.pid
fi
rm -f /tmp/_raw.png
```

**完成标准**：`README.md` 与截图文件集合完全一致（无缺漏、无多余）；`labshot` 会话/窗口与 `Xvfb` 进程已关闭，临时文件已删除。

## 按需参考

- 遇到 `Xvfb` 截断/模糊/残留进程、窗口找不到、漏字、提示符颜色/图标异常、高 DPI 列数过少、深色主题误判空屏或敏感命令拦截时，读 [`references/pitfalls.md`](references/pitfalls.md)。
- 查常见教材环境**等价替换**规则、目录示例或 `README.md` 模板时，读 [`references/delivery.md`](references/delivery.md)。
