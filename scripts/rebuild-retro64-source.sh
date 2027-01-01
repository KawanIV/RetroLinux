#!/usr/bin/env bash
# Run inside an extracted Retro64 corresponding-source archive. The exact
# upstream tree is provided; no network or Git checkout is needed.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
test -d upstream
jobs=${RETROLINUX_RETRO64_JOBS:-2}
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
unzip -q retro64-0.5.1.zip -d "$tmp"
cp -a upstream "$tmp/core"
python3 - "$tmp/Retro64" "$tmp/core" "$jobs" <<'PY'
import pathlib,sys,json,subprocess
sources,tree=map(pathlib.Path,sys.argv[1:3])
sys.path.insert(0,str(sources/'scripts'))
import build
r=json.loads(pathlib.Path('build-manifest.json').read_text())['candidate-fbconv']
commit=r['commit']
assert commit=='8623e490a8773fcb6c10f424cebbdb0ac44e88ea'
patches=[build.OPTIMIZATION_MANIFEST]+[build.NEW_MANIFESTS[k] for k in build.NEW_GROUPS['candidate-fbconv']]
build.apply_many(tree,commit,patches)
args=build.variant_args('candidate-fbconv',commit)
assert args==r['make_args']
subprocess.run(['make', '-j'+sys.argv[3], *args],cwd=tree,check=True)
binary=tree/build.SOURCES['next']['binary']
build.check_core(binary)
import shutil
shutil.copy2(binary,'retro64_fbconv_libretro.so')
PY
