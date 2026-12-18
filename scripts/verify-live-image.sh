#!/usr/bin/env bash
# Read-only verification of the filesystem packed into the final Live ISO.
set -euo pipefail
image=${1:?Caminho de filesystem.squashfs obrigatório}
[[ -s "$image" ]]
files=(usr/bin/unsquashfs usr/bin/7z usr/lib/7zip/Codecs/Rar.so usr/bin/blueman-manager)
listing=$(unsquashfs -l "$image" "${files[@]}")
printf '%s\n' "$listing"
for file in "${files[@]}"; do
    grep -Fxq "squashfs-root/$file" <<< "$listing" || {
        echo "ERRO: arquivo obrigatório ausente na imagem Live: $file" >&2
        exit 1
    }
done
echo 'OK: ferramentas do instalador, arquivos compactados e Bluetooth na imagem Live.'
