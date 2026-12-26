#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{home,bin}
src=config/includes.chroot/usr/local/bin/retrolinux-session
# Replace only the absolute launcher path; other commands are mocked by PATH.
sed -e "s|/usr/local/bin/retrolinux-menu|$tmp/bin/menu|g" -e "s|/usr/local/bin/retrolinux-supervisor|$(realpath config/includes.chroot/usr/local/bin/retrolinux-supervisor)|g" "$src" > "$tmp/session.sh"
cat > "$tmp/bin/id" <<'MOCK'
#!/bin/sh
echo 1000
MOCK
cat > "$tmp/bin/systemd-detect-virt" <<'MOCK'
#!/bin/sh
echo oracle
MOCK
cat > "$tmp/bin/menu" <<'MOCK'
#!/bin/sh
echo "${SDL_RENDER_DRIVER:-automatico}" >> "$HOME/menu-started"
exit 0
MOCK
for cmd in xset openbox lxpolkit pulseaudio zenity; do
  printf '#!/bin/sh\nexit 1\n' > "$tmp/bin/$cmd"
done
# Any attempt to use xdg-mime before the menu causes an obvious failure.
printf '#!/bin/sh\ntouch "$HOME/mime-called"\nsleep 30\n' > "$tmp/bin/xdg-mime"
chmod +x "$tmp/bin/"*
set +e
timeout 5s env -u SDL_RENDER_DRIVER HOME="$tmp/home" PATH="$tmp/bin:$PATH" sh "$tmp/session.sh"
rc=$?
set -e
[[ "$rc" -eq 124 ]] || { echo "Unexpected session status: $rc"; exit 1; }
grep -qx automatico "$tmp/home/menu-started"
grep -Fq "Abrindo menu (renderer=software direto)" "$tmp/home/.local/state/retrolinux/session.log"
test ! -e "$tmp/home/mime-called"
for console in NES MegaDrive SNES PS1 MasterSystem N64 Saturn; do
  test -d "$tmp/home/RetroLinux/Jogos/$console"
  test -d "$tmp/home/RetroLinux/Capas/$console"
done
grep -qx 'libretro_info_path = "/usr/share/libretro/info/"' "$tmp/home/.config/retroarch/retroarch.cfg"
grep -qx 'savestate_auto_save = "false"' "$tmp/home/.config/retroarch/retroarch.cfg"
grep -qx 'savestate_auto_load = "false"' "$tmp/home/.config/retroarch/retroarch.cfg"
grep -q 'Abrindo menu' "$tmp/home/.local/state/retrolinux/session.log"
test "$(stat -c %a "$tmp/home/.config/retroarch/retroarch.cfg")" = 600
grep -q 'cheevos_enable = "false"' "$tmp/home/.config/retroarch/retroarch.cfg"
echo 'OK: menu inicia mesmo se os auxiliares falharem; renderer direto e registro ativos.'
