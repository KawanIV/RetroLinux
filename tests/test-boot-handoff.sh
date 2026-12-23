#!/usr/bin/env bash
# The actual launcher, with SDL's headless driver, must present its first
# frame before releasing the loader and wait for the acknowledgement.
set -euo pipefail
bin=$(realpath "${1:-./retrolinux-menu}")
tmp=$(mktemp -d)
pid=""
cleanup(){ if [[ -n "$pid" ]]; then kill -KILL "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi; rm -rf "$tmp"; }
trap cleanup EXIT
mkdir "$tmp/home"
HOME="$tmp/home" SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy RETROLINUX_LOADING_READY="$tmp/ready" "$bin" >"$tmp/out" 2>&1 &
pid=$!
for ((i=0;i<120;i++)); do
  [[ -f "$tmp/ready" ]] && break
  kill -0 "$pid" 2>/dev/null || { cat "$tmp/out"; exit 1; }
  sleep .05
done
test -f "$tmp/ready"
grep -q 'primeiro quadro desenhado' "$tmp/out"
! grep -q 'Menu desenhado:' "$tmp/out"
touch "$tmp/released"
for ((i=0;i<60;i++)); do
  grep -q 'Menu desenhado:' "$tmp/out" && break
  sleep .05
done
grep -q 'Menu desenhado:' "$tmp/out"
echo 'OK: primeiro quadro -> confirmação do loading -> animação/menu.'
