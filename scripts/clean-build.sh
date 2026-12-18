#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 0 ]] || { echo "Execute com sudo."; exit 1; }
project=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
work="$project/.build"
[[ -d "$work" && ! -L "$work" ]] || { echo "Nenhuma área de compilação."; exit 0; }
cd "$work"
lb clean --purge
cd "$project"
# Não apaga nada se ainda houver algum filesystem montado sob .build.
if findmnt -rn -o TARGET | grep -E "^$(printf '%s' "$work" | sed 's/[][\\.^$*+?{}|()]/\\&/g')(/|$)" >/dev/null; then echo "Ainda existem montagens ativas; abortando limpeza."; exit 1; fi
rm -rf -- "$work"
