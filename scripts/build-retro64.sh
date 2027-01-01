#!/usr/bin/env bash
# Build the exact Retro64 0.5.1 framebuffer candidate, never the profiler
# or historical 0.5.0/0.8.0 variants. Source and manifest travel with releases.
set -euo pipefail
project=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
dest=$(realpath -m "${1:?Core destination}")
sources=$(realpath -m "${2:?Source-artifact destination}")
vendor="$project/scripts/vendor/retro64-0.5.1.zip"
expected=a247d5202a48e69f0040d8b50abeebd4ccd264b3eda5b555e46a110e45ca6a08
commit=8623e490a8773fcb6c10f424cebbdb0ac44e88ea
printf '%s  %s\n' "$expected" "$vendor" | sha256sum -c -
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
unzip -q "$vendor" -d "$tmp"
tree="$tmp/Retro64"
# Bound memory use on shared/low-RAM builders, allow explicit override.
jobs=${RETROLINUX_RETRO64_JOBS:-2}
python3 "$tree/scripts/build.py" --target candidate-fbconv --jobs "$jobs"
binary="$tree/dist/retro64_fbconv_libretro.so"
manifest="$tree/dist/build-manifest.json"
python3 - "$binary" "$manifest" "$commit" <<'PY'
import hashlib,json,sys
from pathlib import Path
binary,manifest=map(Path,sys.argv[1:3])
r=json.loads(manifest.read_text())['candidate-fbconv']
if r['variant']!='candidate-fbconv' or r['retro64_version']!='0.5.1-candidate': raise SystemExit('Versão Retro64 incorreta')
if r['commit']!=sys.argv[3] or r['binary']!=binary.name: raise SystemExit('Commit ou binário incorreto')
if not r['fbconv051_patch_sha256'] or r['sha256']!=hashlib.sha256(binary.read_bytes()).hexdigest(): raise SystemExit('Manifesto ou binário incorreto')
print("Retro64: variante, commit, patch e SHA-256 verificados.")
PY
mkdir -p "$dest" "$sources" "$dest/retro64-source"
install -m 644 "$binary" "$dest/retro64_fbconv_libretro.so"
install -m 644 "$manifest" "$dest/retro64-source/build-manifest.json"
install -m 644 "$tree/COPYING" "$tree/LICENSE-NOTICE.md" "$tree/sources.lock.json" "$dest/retro64-source/"
# Full corresponding source: exact upstream git tree, unmodified vendored
# patch/build sources, licence/credit files and build recipe. No ROMs.
git -C "$tree/upstream/next" archive --format=tar --prefix=upstream/ "$commit" > "$tmp/upstream.tar"
mkdir -p "$tmp/release-source"
tar -xf "$tmp/upstream.tar" -C "$tmp/release-source"
cp "$vendor" "$tmp/release-source/retro64-0.5.1.zip"
cp "$manifest" "$tmp/release-source/build-manifest.json"
cp "$project/scripts/build-retro64.sh" "$tmp/release-source/"
cp "$project/scripts/rebuild-retro64-source.sh" "$tmp/release-source/"
cp "$project/scripts/install-build-deps.sh" "$tmp/release-source/"
cp "$tree/LICENSE-NOTICE.md" "$tmp/release-source/"
artifact=retro64-0.5.1-source-8623e49.tar.gz
tar -czf "$sources/$artifact.tmp" -C "$tmp/release-source" .
mv "$sources/$artifact.tmp" "$sources/$artifact"
(cd "$sources" && sha256sum "$artifact" > "$artifact.sha256")
