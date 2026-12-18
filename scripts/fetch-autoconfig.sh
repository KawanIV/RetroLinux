#!/usr/bin/env bash
set -euo pipefail
dest=${1:?Diretório de destino obrigatório}
cache=${RETROLINUX_CORE_CACHE:-"$HOME/.cache/retrolinux/cores"}
mkdir -p "$dest/udev" "$cache"
archive="$cache/retroarch-joypad-autoconfig.zip"
if [[ ! -s "$archive" ]]; then
  curl --fail --location --proto '=https' --retry 3 --connect-timeout 20 https://codeload.github.com/libretro/retroarch-joypad-autoconfig/zip/refs/heads/master -o "$archive.part"
  mv "$archive.part" "$archive"
fi
# Extract only udev profiles, not any executable.
python3 - "$archive" "$dest/udev" <<'PY'
import pathlib,sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    count=0
    for f in z.infolist():
        p=pathlib.PurePosixPath(f.filename)
        if len(p.parts)==3 and p.parts[1]=='udev' and p.suffix=='.cfg':
            (pathlib.Path(sys.argv[2])/p.name).write_bytes(z.read(f))
            count+=1
    if not count:
        raise SystemExit('Nenhum perfil udev encontrado.')
    print(f'{count} perfis de controle importados')
PY
