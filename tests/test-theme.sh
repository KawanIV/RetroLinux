#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{home,bin}
script=config/includes.chroot/usr/local/bin/retrolinux-theme
cat > "$tmp/bin/zenity" <<'MOCK'
#!/bin/sh
printf '%s\n' "$@" > "$HOME/zenity-args"
test "${CANCEL:-0}" = 0 || exit 1
printf '%s\n' "${THEME_CHOICE:-classic}"
MOCK
chmod +x "$tmp/bin/zenity"
export HOME="$tmp/home" PATH="$tmp/bin:$PATH"
CANCEL=1 sh "$script"
test ! -e "$HOME/.config/retrolinux/theme"
grep -A1 -Fx TRUE "$HOME/zenity-args" | grep -Fxq horizonte
THEME_CHOICE=classic sh "$script"
grep -Fxq classic "$HOME/.config/retrolinux/theme"
test "$(stat -c %a "$HOME/.config/retrolinux/theme")" = 600
THEME_CHOICE=horizonte sh "$script"
grep -A1 -Fx TRUE "$HOME/zenity-args" | grep -Fxq classic
grep -Fxq horizonte "$HOME/.config/retrolinux/theme"
THEME_CHOICE=invalid sh "$script"
grep -Fxq horizonte "$HOME/.config/retrolinux/theme"
CANCEL=1 sh "$script"
grep -Fxq horizonte "$HOME/.config/retrolinux/theme"
grep -Fq '"Tema da interface") retrolinux-theme' config/includes.chroot/usr/local/bin/retrolinux-settings
echo 'OK: tema padrão, troca de tema, persistência, cancelamento e opção no menu.'
