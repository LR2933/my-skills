# 抓拍常见陷阱与排错

格式为 **现象 → 原因 → 做法**。

| 现象 | 原因 | 做法 |
|---|---|---|
| 提示符彩色或带 git 分支 | `starship`/`oh-my-zsh` 覆盖了 `PS1` | 用 `bash --noprofile --norc` 启动并显式 export `PS1` |
| 命令打进去无反应或丢字 | `xterm` 忽略普通焦点合成事件 | 用 `xdotool type/key --window "$WIN"` 精确发往窗口 ID |
| `;;`、`&`、`\|` 被吞或报错 | `tmux send-keys` 会解析分隔符与转义 | 一律用 `xdotool type` 发送命令，不用 `tmux send-keys` 执行实验命令 |
| 截图看不到刚敲的命令 | `clear` 与命令同行，回显一并被清 | `clear` 单独一行发送，等 1s 后再发下一条命令 |
| 中文或表格列错位 | `tmux` 与 CJK 字体宽字符计算不一致 | 保持 `LANG=en_US.UTF-8` 与 `DejaVu Sans Mono` |
| 窗口尺寸改不动 | XWayland/GNOME 窗口管理器限制 | 用 `xdotool windowsize` 强制设置；仍受限时适当增大字号、减少列数 |
| 截图插进 Word 字太小 | 列数过多导致等比缩小 | 维持 70–76 列（22pt 下宽 1376px） |
| 拍到全白或半渲染画面 | `vim`/`gdb` 等 TUI 尚未绘制完成 | 抓拍前 `sleep 2`，并用 `convert img.png -format "%[fx:mean]" info:` 检查（`>0.99` 疑似全白，重拍） |
| 截图泄露 token / 密码 / 隐私 | `set`、`env`、`export`、`alias` 输出完整环境 | 执行前拦截，改用 `set -o`、`env -u TOKEN` 或先过滤脱敏；已拍到的立即删除重拍 |
| `pkill` 误杀自身命令 | 宽泛模式匹配到自身命令行 | 使用专用 `tmux -L labshot` socket 与 `labshot` 窗口标题精准隔离和关闭 |
