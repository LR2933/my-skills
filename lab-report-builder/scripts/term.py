# -*- coding: utf-8 -*-
"""用伪终端驱动真实 bash 会话，并用无头 Chrome 把会话记录渲染成终端风格 PNG。

依赖：bash、google-chrome、ImageMagick(convert/identify)、DejaVu Sans Mono 字体。
"""
import os, pty, select, time, subprocess, re, html, tempfile

PS1 = r"\u@\h:\w\$ "
PROMPT_RE = re.compile(r"^([A-Za-z0-9_.-]+)@([A-Za-z0-9_.-]+):([^$#]*)([$#] )(.*)$")
_PROMPT_SEARCH_RE = re.compile(r"[A-Za-z0-9_.-]+@[A-Za-z0-9_.-]+:[^$#]*[$#] ")
_EXIT_LINE_RE = re.compile(r"^[A-Za-z0-9_.-]+@[A-Za-z0-9_.-]+:.*[$#] exit$")


def _clean(text):
    text = text.replace("\r\n", "\n").replace("\r", "")
    text = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", text)
    text = text.replace("\x07", "")
    m = _PROMPT_SEARCH_RE.search(text)
    if m and m.start() > 0:
        text = text[max(0, text.rfind("\n", 0, m.start()) + 1):]
    lines = text.split("\n")
    while lines and (lines[-1].strip() in ("", "exit", "logout")
                     or _EXIT_LINE_RE.match(lines[-1])):
        lines.pop()
    return "\n".join(lines)


def run_session(steps, cwd=".", default_wait=0.7, env=None, home=None):
    """在伪终端里真实执行命令，返回清理过 ANSI 的会话记录。

    steps: ["ls -l", ("make", 2.0), ...]，字符串或 (命令, 等待秒数)。
    """
    home = home or os.path.expanduser("~")
    os.makedirs(cwd, exist_ok=True)
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(cwd)
        e = dict(os.environ)
        e.update({"HOME": home, "PS1": PS1, "TERM": "xterm-256color",
                  "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "HISTFILE": "/dev/null"})
        if env:
            e.update(env)
        os.execvpe("bash", ["bash", "--noprofile", "--norc", "-i"], e)
        os._exit(1)
    out = bytearray()

    def pump(seconds):
        end = time.time() + seconds
        while time.time() < end:
            r, _, _ = select.select([fd], [], [], 0.05)
            if fd in r:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    return
                if not data:
                    return
                out.extend(data)

    pump(1.2)
    for st in steps:
        cmd, wait = (st, default_wait) if isinstance(st, str) else st
        os.write(fd, (cmd + "\n").encode())
        pump(wait)
    os.write(fd, b"exit\n")
    pump(0.4)
    try:
        os.close(fd)
    except OSError:
        pass
    try:
        os.waitpid(pid, 0)
    except ChildProcessError:
        pass
    return _clean(out.decode("utf-8", "replace"))


def wrap(text, width=82):
    """按列数折行，续行缩进，避免截图过宽。"""
    lines = []
    for ln in text.split("\n"):
        ln = ln.rstrip()
        if len(ln) <= width:
            lines.append(ln)
            continue
        cur = ln
        while len(cur) > width:
            cut = cur.rfind(" ", 0, width)
            if cut < width // 2:
                cut = width
            lines.append(cur[:cut])
            cur = "      " + cur[cut:].lstrip()
        lines.append(cur)
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def render(text, out_png, title="bash", width=82, pointsize=13, workdir=None):
    """把会话记录渲染成带标题栏的终端截图。"""
    rows = []
    for ln in wrap(text, width):
        m = PROMPT_RE.match(ln)
        if m:
            user, host, path, sym, cmd = m.groups()
            color = "#8AE234" if user != "root" else "#EF2929"
            rows.append('<span style="color:%s;font-weight:bold">%s@%s</span>'
                        '<span style="color:#EEEEEC">:</span>'
                        '<span style="color:#729FCF;font-weight:bold">%s</span>'
                        '<span style="color:#EEEEEC">%s</span>'
                        '<span style="color:#FFFFFF">%s</span>'
                        % (color, html.escape(user), html.escape(host), html.escape(path), sym, html.escape(cmd)))
        elif ln.startswith("[") and "]" in ln[:5]:
            rows.append('<span style="color:#FCE94F">%s</span>' % html.escape(ln))
        elif "error" in ln.lower() or "not found" in ln.lower():
            rows.append('<span style="color:#F66151">%s</span>' % html.escape(ln))
        else:
            rows.append('<span style="color:#D3D7CF">%s</span>' % (html.escape(ln) if ln else " "))

    doc = ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>"
           "html,body{margin:0;padding:0;background:#300A24;}"
           "pre{margin:0;padding:18px 20px;font-family:'DejaVu Sans Mono','Noto Sans Mono CJK SC',monospace;"
           "font-size:%dpx;line-height:%dpx;color:#D3D7CF;white-space:pre;}"
           "</style></head><body><pre>%s</pre></body></html>"
           % (pointsize, int(pointsize * 1.45), "\n".join(rows)))

    workdir = workdir or tempfile.mkdtemp(prefix="shot-")
    os.makedirs(workdir, exist_ok=True)
    html_path = os.path.join(workdir, "_shot.html")
    raw = os.path.join(workdir, "_raw.png")
    body = os.path.join(workdir, "_body.png")
    bar = os.path.join(workdir, "_bar.png")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(doc)

    subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
                    "--hide-scrollbars", "--force-device-scale-factor=2",
                    "--window-size=1400,2400", "--screenshot=" + raw,
                    "file://" + html_path], capture_output=True, text=True)
    subprocess.run(["convert", raw, "-trim", "+repage",
                    "-bordercolor", "#300A24", "-border", "20x16", body], check=True)
    w = subprocess.run(["identify", "-format", "%w", body],
                       capture_output=True, text=True).stdout.strip()
    subprocess.run(["convert", "-size", "%sx30" % w, "xc:#3C3C3C",
                    "-fill", "#E8E8E8", "-font", "DejaVu-Sans", "-pointsize", "12",
                    "-gravity", "center", "-annotate", "0", title, bar], check=True)
    subprocess.run(["convert", bar, body, "-append",
                    "-bordercolor", "#1B1B1B", "-border", "1", out_png], check=True)
    return out_png
