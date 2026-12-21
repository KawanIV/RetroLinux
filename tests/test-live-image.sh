#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin"
printf 'mock squashfs' > "$tmp/image"
cat > "$tmp/bin/unsquashfs" <<'MOCK'
#!/bin/sh
[ "$1" = "-l" ] || exit 1
shift 2
for p in "$@"; do
    [ "$p" = "${RL_MISSING:-}" ] || printf 'squashfs-root/%s\n' "$p"
done
MOCK
chmod +x "$tmp/bin/unsquashfs"
PATH="$tmp/bin:$PATH" bash scripts/verify-live-image.sh "$tmp/image"
if RL_MISSING=usr/bin/unsquashfs PATH="$tmp/bin:$PATH" bash scripts/verify-live-image.sh "$tmp/image" >"$tmp/log" 2>&1; then
    echo "ERRO: aceitou imagem sem unsquashfs"; exit 1
fi
grep -q 'ausente na imagem Live: usr/bin/unsquashfs' "$tmp/log"
echo 'OK: verificador rejeita imagem sem o descompactador do instalador (mock).'
if RL_MISSING=usr/share/libretro/info/fceumm_libretro.info PATH="$tmp/bin:$PATH" bash scripts/verify-live-image.sh "$tmp/image" >"$tmp/log" 2>&1; then
    echo "ERRO: aceitou imagem sem descrição do FCEUmm"; exit 1
fi
grep -q 'ausente na imagem Live: usr/share/libretro/info/fceumm_libretro.info' "$tmp/log"
echo 'OK: verificador rejeita imagem sem metadados do FCEUmm.'
