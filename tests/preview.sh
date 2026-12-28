#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
bin=$(realpath "${1:-./retrolinux-menu}")
output=$(realpath -m "${2:-dist/preview}")
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/home" "$tmp/bin"
# Copy executable test fixtures outside the project; use symlinks so the
# backend locates the real source by resolving its own path.
chmod +x tests/preview-fixtures/retrolinux-native tests/preview-fixtures/xrandr
ln -s "$PWD/tests/preview-fixtures/retrolinux-native" "$tmp/bin/retrolinux-native"
ln -s "$PWD/tests/preview-fixtures/xrandr" "$tmp/bin/xrandr"
HOME="$tmp/home" python3 -B tests/preview-fixtures/ra-fixture.py
env HOME="$tmp/home" PATH="$tmp/bin:$PATH" SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy "$bin" --preview "$output"
for name in R13-envio-relatorios R13-editar-perfil R13-recuperacao R13-atualizacoes R13-downloads R13-storage R13-saves R13-controles R13-jogadores R13-retroachievements R13-conquistas-jogos R13-conquistas-detalhes R13-category-system R13-category-av R13-category-network R13-category-controls R13-category-games R13-retrolinux-personalizar R13-retrolinux-diagnostics R13-category-maintenance 08-energia 08b-confirmar-desligamento 08c-desligamento 08d-energia-instalado 06b-estatisticas 11b-emuladores-opcoes 12b-resolucao-opcoes 18-lista-opcoes 18b-n64-opcoes; do
  test -s "$output/$name.bmp"
done
echo 'OK: prévias com backend real e hardware simulado.'
# Regression: a one-row error response (or missing helper) must not index a
# nonexistent setting or call wait() on an invalid future.
mkdir "$tmp/unavailable" "$tmp/empty-home"
cat > "$tmp/unavailable/retrolinux-native" <<'FIXTURE'
#!/bin/sh
printf '\tServiço indisponível\t\tTeste\n'
FIXTURE
chmod +x "$tmp/unavailable/retrolinux-native"
rc=0
env HOME="$tmp/empty-home" PATH="$tmp/unavailable:$PATH" SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy "$bin" --preview "$tmp/incomplete" >"$tmp/unavailable.log" 2>&1 || rc=$?
if [[ "$rc" != 1 ]] || ! grep -q 'opção indisponível: N64' "$tmp/unavailable.log"; then
  cat "$tmp/unavailable.log"; echo "Falha na proteção contra backend indisponível (código $rc)." >&2; exit 1
fi
echo 'OK: backend indisponível gera erro controlado, sem acesso inválido.'
