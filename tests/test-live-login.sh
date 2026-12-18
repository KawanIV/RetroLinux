#!/usr/bin/env bash
set -euo pipefail
# Test a copy of the Live bootstrap with mock account-management commands.
# The test never writes to the running machine's /etc or changes its users.
cd "$(dirname "${BASH_SOURCE[0]}")/.."
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{bin,lightdm}
printf 'boot=live components username=retro\n' > "$tmp/cmdline"
touch "$tmp/filesystem.squashfs"
sed -e "s|/proc/cmdline|$tmp/cmdline|g" \
    -e "s|/run/live/medium/live/filesystem.squashfs|$tmp/filesystem.squashfs|g" \
    -e "s|/etc/lightdm/lightdm.conf.d|$tmp/lightdm|g" \
    config/includes.chroot/usr/local/libexec/retrolinux-live-login > "$tmp/login.sh"
export MOCKROOT="$tmp" PATH="$tmp/bin:$PATH"
cat > "$tmp/bin/getent" <<'MOCK'
#!/bin/sh
case "$1" in
  passwd) test -f "$MOCKROOT/retro.exists" ;;
  group) exit 0 ;;
esac
MOCK
cat > "$tmp/bin/useradd" <<'MOCK'
#!/bin/sh
printf '%s\n' "$*" >> "$MOCKROOT/useradd.log"
touch "$MOCKROOT/retro.exists"
MOCK
cat > "$tmp/bin/chpasswd" <<'MOCK'
#!/bin/sh
cat > "$MOCKROOT/chpasswd.log"
MOCK
cat > "$tmp/bin/usermod" <<'MOCK'
#!/bin/sh
printf '%s\n' "$*" >> "$MOCKROOT/usermod.log"
MOCK
chmod +x "$tmp/bin/"*
sh "$tmp/login.sh"
test -s "$tmp/useradd.log"
grep -qx 'retro:live' "$tmp/chpasswd.log"
grep -qx 'autologin-user=retro' "$tmp/lightdm/99-retrolinux-live.conf"
grep -qx 'autologin-session=retrolinux' "$tmp/lightdm/99-retrolinux-live.conf"
! grep -q sudo "$tmp/usermod.log"
rm "$tmp/useradd.log" "$tmp/chpasswd.log"
sh "$tmp/login.sh"
test ! -e "$tmp/useradd.log"
test ! -e "$tmp/chpasswd.log"
printf 'root=/dev/sda1 quiet\n' > "$tmp/cmdline"
rm "$tmp/retro.exists"
if sh "$tmp/login.sh"; then echo 'Incorrectly accepted installed boot'; exit 1; fi
test ! -e "$tmp/useradd.log"
echo 'OK: fallback cria conta somente no Live; preserva conta existente.'
