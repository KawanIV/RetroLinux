#!/usr/bin/env bash
set -euo pipefail
bin=$(realpath ${1:-./retrolinux-menu})
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{NES,MegaDrive,SNES,PS1,MasterSystem,N64,Saturn,PS2,PS3,Xbox360}
touch "$tmp/NES/A.NES" "$tmp/NES/ignore.txt" "$tmp/MegaDrive/B.md" "$tmp/SNES/C.sfc" "$tmp/PS1/D.cue" "$tmp/PS1/D.bin" "$tmp/MasterSystem/E.sms" "$tmp/N64/F.z64" "$tmp/Saturn/G.chd" "$tmp/Saturn/G.bin" "$tmp/PS2/H.iso" "$tmp/PS3/EBOOT.BIN" "$tmp/PS3/other.bin" "$tmp/Xbox360/I.xex"
actual=$("$bin" --scan "$tmp")
expected=$(printf 'NES\tA.NES\nMegaDrive\tB.md\nSNES\tC.sfc\nPS1\tD.cue\nMasterSystem\tE.sms\nN64\tF.z64\nSaturn\tG.chd\nPS2\tH.iso\nPS3\tEBOOT.BIN\nXbox360\tI.xex')
[[ "$actual" == "$expected" ]] || { printf 'Unexpected: %s\n' "$actual"; exit 1; }
SDL_VIDEODRIVER=dummy "$bin" --smoke-test
echo 'OK: scan de dez sistemas + renderização da interface em modo headless'
