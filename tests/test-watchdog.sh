#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/home"
cat > "$tmp/menu" <<'PY'
#!/usr/bin/python3
import os, pathlib, time
home=pathlib.Path.home()
fd=int(os.environ["RETROLINUX_DIAG_FD"])
os.write(fd,b"beat idle tela_0 -1\ntime boot_primeiro_quadro 2\n")
if os.getenv("RETROLINUX_FORCE_CLASSIC"):
    (home/"fallback").touch()
    time.sleep(1)
    raise SystemExit(0)
time.sleep(0.1)
raise SystemExit(7)
PY
chmod +x "$tmp/menu"
set +e
timeout 15s env HOME="$tmp/home" PYTHONDONTWRITEBYTECODE=1 config/includes.chroot/usr/local/bin/retrolinux-supervisor "$tmp/menu" > "$tmp/out" 2>&1
rc=$?
set -e
[[ "$rc" == 124 ]]
test -e "$tmp/home/fallback"
grep -q 'tema_classico_recuperacao' "$tmp/home/RetroLinux/Diagnosticos/falhas.log"
grep -q '"returncode":7' "$tmp/home/RetroLinux/Diagnosticos/falhas.log"
echo 'OK: supervisor real reinicia menu com falhas repetidas e seleciona tema clássico.'
