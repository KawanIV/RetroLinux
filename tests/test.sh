#!/usr/bin/env bash
set -euo pipefail
bin=$(realpath ${1:-./retrolinux-menu})
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{NES,MegaDrive,SNES,PS1}
touch "$tmp/NES/A.NES" "$tmp/NES/ignore.txt" "$tmp/MegaDrive/B.md" "$tmp/SNES/C.sfc" "$tmp/PS1/D.cue" "$tmp/PS1/D.bin"
actual=$("$bin" --scan "$tmp")
expected=$(printf 'NES\tA.NES\nMegaDrive\tB.md\nSNES\tC.sfc\nPS1\tD.cue')
[[ "$actual" == "$expected" ]] || { printf 'Unexpected: %s\n' "$actual"; exit 1; }
SDL_VIDEODRIVER=dummy "$bin" --smoke-test
echo 'OK: scan de quatro sistemas + renderização da interface em modo headless'
