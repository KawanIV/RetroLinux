#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
command -v docker >/dev/null || { echo "Instale e inicie Docker Engine."; exit 1; }
[[ "$(docker info --format '{{.OSType}}')" == linux ]] || exit 1
private=0
if [[ ${1:-} == --private-test-roms ]]; then private=1; shift; fi
[[ $# == 0 ]] || { echo "Uso: bash GerarISO.sh [--private-test-roms]"; exit 2; }
if [[ "$private" == 0 && -t 0 && -z ${GITHUB_ACTIONS:-} ]] && find roms-test -type f \( -iname '*.nes' -o -iname '*.n64' -o -iname '*.z64' -o -iname '*.v64' \) -print -quit | grep -q .; then
  read -r -p "ROMs locais encontradas. Gerar ISO privada de teste (nao distribuir)? [s/N] " answer
  [[ "$answer" != [sS] ]] || private=1
fi
if [[ "$private" == 1 ]]; then
  [[ -z "${GITHUB_ACTIONS:-}" ]] || { echo "ROMs privadas nao sao permitidas no CI."; exit 1; }
  [[ -d roms-test ]] || { echo "Coloque suas ROMs em roms-test/NES ou roms-test/N64."; exit 1; }
  python3 scripts/private-test-roms.py roms-test --validate
fi
image=retrolinux-iso-builder:0.1-r13.3
stamp="$(date +%Y%m%d-%H%M%S)-$$"
name="retrolinux-build-$stamp"
out="$PWD/dist/$stamp"
mkdir -p "$out"
cleanup() { docker logs "$name" >"$out/console-linux.log" 2>&1 || true; docker rm -f "$name" >/dev/null 2>&1 || true; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
# Build context is trusted project code only. No host directory or Docker socket mounted in the privileged container.
docker build --platform linux/amd64 -t "$image" .
docker create --name "$name" --platform linux/amd64 --privileged --init -e "RETROLINUX_PACKAGE_VERSION=${RETROLINUX_PACKAGE_VERSION:-0.1.13.4}" -e "RETROLINUX_PRIVATE_TEST_ROMS=$private" -e "RETROLINUX_COMPRESSION=${RETROLINUX_COMPRESSION:-zstd}" "$image" >/dev/null
if [[ "$private" == 1 ]]; then docker cp roms-test "$name:/tmp/retrolinux-private-roms"; fi
if [[ -n ${RETROLINUX_MODERN_METADATA_DIR:-} ]]; then
  # Only public release JSON is copied; no GH_TOKEN, secrets or host mounts.
  for meta in pcsx2 rpcs3 xenia; do
    test -s "$RETROLINUX_MODERN_METADATA_DIR/$meta.release.json"
  done
  docker cp "$RETROLINUX_MODERN_METADATA_DIR" "$name:/tmp/retrolinux-modern"
fi
docker start --attach "$name"
docker cp "$name:/opt/retrolinux/dist/." "$out/"
iso=RetroLinux-0.1-R13.4-amd64.iso
[[ "$private" == 0 ]] || iso=RetroLinux-0.1-R13.4-PRIVATE-TEST-amd64.iso
(cd "$out"; sha256sum -c "$iso.sha256")
echo "ISO validada em $out"
