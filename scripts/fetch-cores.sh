#!/usr/bin/env bash
set -euo pipefail
dest=${1:?Diretório de destino obrigatório}
mkdir -p "$dest"
cache=${RETROLINUX_CORE_CACHE:-"$HOME/.cache/retrolinux/cores"}
mkdir -p "$cache"
base=https://buildbot.libretro.com/nightly/linux/x86_64/latest
project=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
core_list=$(python3 -B "$project/config/includes.chroot/usr/local/bin/retrolinux-emulators" --list-cores)
mapfile -t cores <<< "$core_list"
for core in "${cores[@]}"; do
  if [[ "$core" == retro64_fbconv ]]; then
    bash "$project/scripts/build-retro64.sh" "$dest" "${RETROLINUX_RETRO64_SOURCES_DIR:?Diretório de fontes obrigatório}"
    continue
  fi
  name="${core}_libretro.so"
  archive="$cache/$name.zip"
  if [[ ! -s "$archive" ]]; then
    echo "Baixando $name"
    curl --fail --location --proto '=https' --retry 3 --connect-timeout 20 "$base/$name.zip" -o "$archive.part"
    mv "$archive.part" "$archive"
  fi
  unzip -tq "$archive"
  unzip -p "$archive" "$name" > "$dest/$name.tmp"
  # Confere assinatura ELF e arquitetura AMD64 (e_machine = 62).
  python3 - "$dest/$name.tmp" <<'PY'
import sys
with open(sys.argv[1], "rb") as f:
    h = f.read(20)
if len(h) != 20 or h[:6] != b"\x7fELF\x02\x01" or int.from_bytes(h[18:20], "little") != 62:
    raise SystemExit("O arquivo não é um núcleo ELF x86-64 válido.")
PY
  mv "$dest/$name.tmp" "$dest/$name"
  chmod 644 "$dest/$name"
done
(cd "$dest" && sha256sum *_libretro.so > SHA256SUMS)
