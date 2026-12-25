#!/usr/bin/env bash
# 检测当前用户真实终端的 Shell、语言、字体、字号、配色方案（仅读取样式项，不涉及凭据或环境变量敏感信息）。
# 用法：eval "$(bash /path/to/detect_terminal.sh)"
set -euo pipefail

REAL_SHELL="$(getent passwd "${USER:-$(id -un)}" 2>/dev/null | cut -d: -f7 || true)"
[[ -n "$REAL_SHELL" && -x "$REAL_SHELL" ]] || REAL_SHELL="${SHELL:-/bin/bash}"

REAL_LANG="${LANG:-en_US.UTF-8}"
XFT_DPI="$(xrdb -query 2>/dev/null | awk '/^Xft\.dpi:/ {print int($2); exit}' || true)"
[[ -n "$XFT_DPI" ]] || XFT_DPI=96

TERM_SOURCE="fallback"
TERM_BG=""
TERM_FG=""
TERM_CR=""
TERM_FONT=""
TERM_FS=""
declare -A TERM_COLORS=()

trim() {
  local s="$1"
  s="${s#"${s%%[![:space:]]*}"}"
  s="${s%"${s##*[![:space:]]}"}"
  printf '%s' "$s"
}

emit() {
  printf 'REAL_SHELL=%q\n' "$REAL_SHELL"
  printf 'REAL_LANG=%q\n' "$REAL_LANG"
  printf 'XFT_DPI=%q\n' "$XFT_DPI"
  printf 'TERM_SOURCE=%q\n' "$TERM_SOURCE"
  printf 'TERM_BG=%q\n' "$TERM_BG"
  printf 'TERM_FG=%q\n' "$TERM_FG"
  printf 'TERM_CR=%q\n' "$TERM_CR"
  printf 'TERM_FONT=%q\n' "$TERM_FONT"
  printf 'TERM_FS=%q\n' "$TERM_FS"
  local i
  for i in $(seq 0 15); do
    if [[ -n "${TERM_COLORS[$i]:-}" ]]; then
      printf 'TERM_COLOR_%d=%q\n' "$i" "${TERM_COLORS[$i]}"
    fi
  done
}

# 1. Ghostty
if command -v ghostty >/dev/null 2>&1 && { [[ -d "$HOME/.config/ghostty" ]] || [[ "${TERM_PROGRAM:-}" == "ghostty" ]]; }; then
  g_user="$(ghostty +show-config 2>/dev/null || true)"
  g_def="$(ghostty +show-config --default 2>/dev/null || true)"

  g_get() {
    local key="$1" val
    val="$(printf '%s\n' "$g_user" | awk -v k="$key" 'index($0, k " = ") == 1 {sub(/^[^=]*= /, ""); print; exit}')"
    if [[ -z "$val" ]]; then
      val="$(printf '%s\n' "$g_def" | awk -v k="$key" 'index($0, k " = ") == 1 {sub(/^[^=]*= /, ""); print; exit}')"
    fi
    trim "$val"
  }

  g_pal() {
    local idx="$1" val
    val="$(printf '%s\n' "$g_user" | awk -v k="palette = ${idx}=" 'index($0, k) == 1 {sub(/^[^=]*=[^=]*=/, ""); print; exit}')"
    if [[ -z "$val" ]]; then
      val="$(printf '%s\n' "$g_def" | awk -v k="palette = ${idx}=" 'index($0, k) == 1 {sub(/^[^=]*=[^=]*=/, ""); print; exit}')"
    fi
    trim "$val"
  }

  TERM_SOURCE="ghostty"
  TERM_BG="$(g_get background)"
  TERM_FG="$(g_get foreground)"
  TERM_CR="$(g_get cursor-color)"
  TERM_FONT="$(g_get font-family)"
  TERM_FS="$(g_get font-size)"
  for i in $(seq 0 15); do
    c="$(g_pal "$i")"
    [[ -n "$c" ]] && TERM_COLORS[$i]="$c"
  done

# 2. Kitty
elif [[ -f "$HOME/.config/kitty/kitty.conf" ]]; then
  k_conf="$HOME/.config/kitty/kitty.conf"
  k_get() {
    awk -v k="$1" '$1 == k && $0 !~ /^[[:space:]]*#/ {$1=""; sub(/^[[:space:]]+/, ""); val=$0} END {print val}' "$k_conf"
  }
  TERM_SOURCE="kitty"
  TERM_BG="$(trim "$(k_get background)")"
  TERM_FG="$(trim "$(k_get foreground)")"
  TERM_CR="$(trim "$(k_get cursor)")"
  TERM_FONT="$(trim "$(k_get font_family)")"
  TERM_FS="$(trim "$(k_get font_size)")"
  for i in $(seq 0 15); do
    c="$(trim "$(k_get "color${i}")")"
    [[ -n "$c" ]] && TERM_COLORS[$i]="$c"
  done

# 3. Alacritty (TOML)
elif [[ -f "$HOME/.config/alacritty/alacritty.toml" ]]; then
  a_conf="$HOME/.config/alacritty/alacritty.toml"
  TERM_SOURCE="alacritty"
  TERM_BG="$(awk -F'"' '/^[[:space:]]*background[[:space:]]*=/ {print $2; exit}' "$a_conf" || true)"
  TERM_FG="$(awk -F'"' '/^[[:space:]]*foreground[[:space:]]*=/ {print $2; exit}' "$a_conf" || true)"
  TERM_FONT="$(awk -F'"' '/^[[:space:]]*family[[:space:]]*=/ {print $2; exit}' "$a_conf" || true)"
  TERM_FS="$(awk -F'=' '/^[[:space:]]*size[[:space:]]*=/ {gsub(/[[:space:]]/, "", $2); print $2; exit}' "$a_conf" || true)"

# 4. Xresources
elif xrdb -query 2>/dev/null | grep -qiE '^(XTerm|\*)\.(background|foreground|faceName):|^XTerm\*(background|foreground|faceName):'; then
  x_q="$(xrdb -query 2>/dev/null || true)"
  x_get() {
    printf '%s\n' "$x_q" | awk -v pat="$1" '$1 ~ pat {sub(/^[^:]*:[[:space:]]*/, ""); print; exit}'
  }
  TERM_SOURCE="xresources"
  TERM_BG="$(trim "$(x_get '^(XTerm|\*)[.*]background:$')")"
  TERM_FG="$(trim "$(x_get '^(XTerm|\*)[.*]foreground:$')")"
  TERM_CR="$(trim "$(x_get '^(XTerm|\*)[.*]cursorColor:$')")"
  TERM_FONT="$(trim "$(x_get '^(XTerm|\*)[.*]faceName:$')")"
  TERM_FS="$(trim "$(x_get '^(XTerm|\*)[.*]faceSize:$')")"
  for i in $(seq 0 15); do
    c="$(trim "$(x_get "^(XTerm|\\*)[.*]color${i}:$")")"
    [[ -n "$c" ]] && TERM_COLORS[$i]="$c"
  done

# 5. GNOME Terminal
elif command -v gsettings >/dev/null 2>&1 && gsettings list-schemas 2>/dev/null | grep -q '^org.gnome.Terminal.ProfilesList$'; then
  prof="$(gsettings get org.gnome.Terminal.ProfilesList default 2>/dev/null | tr -d "'" || true)"
  if [[ -n "$prof" ]]; then
    schema="org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:${prof}/"
    TERM_SOURCE="gnome-terminal"
    use_sys_font="$(gsettings get "$schema" use-system-font 2>/dev/null || echo true)"
    if [[ "$use_sys_font" == "false" ]]; then
      font_raw="$(gsettings get "$schema" font 2>/dev/null | tr -d "'" || true)"
      TERM_FS="$(printf '%s' "$font_raw" | awk '{print $NF}')"
      TERM_FONT="$(trim "$(printf '%s' "$font_raw" | sed -E 's/[[:space:]]+[0-9.]+$//')")"
    fi
    use_theme="$(gsettings get "$schema" use-theme-colors 2>/dev/null || echo true)"
    if [[ "$use_theme" == "false" ]]; then
      TERM_BG="$(gsettings get "$schema" background-color 2>/dev/null | tr -d "'" || true)"
      TERM_FG="$(gsettings get "$schema" foreground-color 2>/dev/null | tr -d "'" || true)"
    fi
  fi
fi

# 兜底默认值
if [[ -z "$TERM_BG" ]]; then
  TERM_BG="#FFFFFF"
  [[ "$TERM_SOURCE" == "fallback" ]] || TERM_SOURCE="${TERM_SOURCE}+fallback-bg"
fi
[[ -n "$TERM_FG" ]] || TERM_FG="#333333"
[[ -n "$TERM_CR" ]] || TERM_CR="$TERM_FG"
if [[ -z "$TERM_FONT" ]]; then
  TERM_FONT="$(fc-match -f '%{family}' monospace 2>/dev/null | cut -d, -f1 || echo 'DejaVu Sans Mono')"
fi
[[ -n "$TERM_FS" ]] || TERM_FS=12

emit
