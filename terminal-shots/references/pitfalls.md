# 抓拍常见陷阱与排错

格式为 **现象 → 原因 → 做法**。

| 现象 | 原因 | 做法 |
|---|---|---|
| `Xvfb` 抓图底部被截断或报 `BadMatch` | 虚拟屏默认分辨率小于高 DPI 下的 `xterm` 窗口高度（如 192 DPI 40 行约 1728px） | 启动 `Xvfb` 时显式指定 `-screen 0 2560x2560x24` |
| `Xvfb` 内文字偏小或不够锐利 | 新起 `Xvfb` 默认 `96 DPI`，未继承桌面缩放 | 在真实 `$DISPLAY` 上先跑 `detect_terminal.sh` 取得 `XFT_DPI`，再传 `-dpi "$SHOT_DPI"` 并用 `xrdb -merge` 写入 `Xft.dpi` |
| `Xvfb` 无窗口管理器导致 `windowactivate` 报错 | `Xvfb` 默认无 WM，不支持 `_NET_ACTIVE_WINDOW` | 默认 `send()` 使用 `tmux send-keys -l`，无需激活窗口 |
| 退出后残留 `Xvfb` 进程或锁文件 | 未终止后台虚拟屏进程 | 启动时写入 `/tmp/labshot_xvfb.pid`，收尾按 PID `kill` 并删锁/临时文件 |
| `xdotool search --name '^labshot$'` 找不到窗口 | 真实 Shell（如 oh-my-zsh/p10k/bashrc）会通过 OSC 序列覆写窗口标题 | 启动时加 `-name labshot`，改用 `xdotool search --pid "$XPID"` 或 `--classname '^labshot$'` 定位 |
| 提示符图标方块/颜色发灰与真实终端不符 | 缺少 Nerd Font 或未启用 TrueColor | 用 `detect_terminal.sh` 读取真实终端字体与 16 色板，并给 `tmux` 配置 `default-terminal tmux-256color` 和 `terminal-features ',xterm-256color:RGB'` |
| `detect_terminal.sh` 输出 `TERM_SOURCE=fallback` | 使用了脚本暂未覆盖的终端或未创建配置文件 | 手动传入 `TERM_FONT`、`TERM_FS`、`TERM_BG`、`TERM_FG`、`PAL_ARGS`，并与用户核对样图 |
| 命令打进去无反应 | `xterm` 在 XWayland/非焦点状态下忽略合成事件 | 启动时加 `-xrm "XTerm*allowSendEvents: true"`，并用 `xdotool type/key --window "$WIN"` 精确发往窗口 ID |
| 命令漏字、中文乱序或 `;;`/`&`/`\|` 被吞 | XWayland 下 `xdotool type` 易丢字；不带 `-l` 的 `tmux send-keys` 会解析按键名 | 默认用 `tmux -L "$SOCK" send-keys -t lab -l -- "$cmd"` 再 `send-keys -t lab Enter`；仅特殊按键（如 `Escape`、`C-x`）不加 `-l` |
| 截图看不到刚敲的命令 | `clear` 与命令同行，回显一并被清 | `clear` 单独一行发送，等 1s 后再发下一条命令 |
| 中文或表格列错位 | `tmux` 与 CJK 字体宽字符计算不一致 | 确认 `REAL_LANG` 为 UTF-8（如 `zh_CN.UTF-8` / `en_US.UTF-8`），并使用包含等宽/回退字形的真实终端字体 |
| 高 DPI 下列数过少或字号巨大 | `Xft.dpi` 放大了 `xterm` 的 `-fs` 像素尺寸（如 192 DPI） | 使用真实终端字号（如 Ghostty 的 `12`），或按 `tmux display-message -p '#{pane_width}'` 检查并微调 `-fs` / `-geometry`，保持 70–84 列 |
| 深色主题被误判为空白或裁出白边 | `mean > 0.99` 与 `-background white` 仅适用于白底 | 用 `standard_deviation < 0.005` 判空屏，用 `%@` 仅裁底部留白，保留原主题背景与右侧提示符 |
| 拍到全白/全黑或半渲染画面 | `vim`/`gdb` 等 TUI 或 `p10k` 尚未绘制完成 | 启动后等 3s、TUI 启动后 `sleep 2` 再抓拍；`std < 0.005` 时重拍 |
| 截图泄露 token / 密码 / 隐私 | `set`、`env`、`export`、`alias` 输出完整环境 | 执行前拦截，改用 `set -o`、`env -u TOKEN` 或先过滤脱敏；已拍到的立即删除重拍 |
| `pkill` 误杀自身命令 | 宽泛模式匹配到自身命令行 | 使用专用 `tmux -L labshot` socket 与 `xdotool search --classname '^labshot$' windowkill` 精准关闭 |
