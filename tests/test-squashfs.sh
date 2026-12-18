#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
checker="$PWD/config/includes.chroot/usr/local/libexec/retrolinux-check-squashfs"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin"
cat > "$tmp/bin/mksquashfs" <<'MOCK'
#!/bin/sh
cp "$1/probe.txt" "$2"
MOCK
cat > "$tmp/bin/unsquashfs" <<'MOCK'
#!/bin/sh
if [ "$1" = "-version" ]; then echo 'unsquashfs version 4.6.1'; exit 1; fi
[ "$1" = "-processors" ] && [ "$3" = "-cat" ] && [ "$5" = "probe.txt" ] || exit 2
if [ "${RL_BAD:-}" = 1 ]; then printf 'conteudo incorreto\n'; else cat "$4"; fi
MOCK
chmod +x "$tmp/bin/"*
PATH="$tmp/bin:$PATH" sh "$checker"
if RL_BAD=1 PATH="$tmp/bin:$PATH" sh "$checker" >"$tmp/error" 2>&1; then
    echo "ERRO: teste aceitou dados corrompidos"; exit 1
fi
echo "OK: regressao de retorno da versao e de extracao incorreta."
if command -v mksquashfs >/dev/null && command -v unsquashfs >/dev/null; then
    sh "$checker"
else
    echo "AVISO: ferramentas reais indisponiveis; teste real obrigatorio no build Docker."
fi
