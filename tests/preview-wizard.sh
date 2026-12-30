#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
bin=$(realpath "${1:-./retrolinux-menu}")
out=$(realpath -m "${2:-dist/wizard-preview}")
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/home/.config/retrolinux/profiles/default" "$tmp/bin" "$out"
touch "$tmp/home/.config/retrolinux/preview-sandbox"
# Native backend is the actual production implementation, with a clean HOME.
export PYTHONPATH="$PWD/config/includes.chroot/usr/local/bin${PYTHONPATH:+:$PYTHONPATH}"
export PATH="$PWD/config/includes.chroot/usr/local/bin:$PATH"
env HOME="$tmp/home" RETROLINUX_WIZARD_PREVIEW=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy "$bin" --preview-wizard "$out"
for n in $(seq -w 1 14); do test -s "$out/etapa-$n.bmp"; done
test -s "$out/07-teclado-virtual.bmp"
test -s "$out/08-galeria-emblemas.bmp"
test -s "$out/09-entrar-na-conta.bmp"
