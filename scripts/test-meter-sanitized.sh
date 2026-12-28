#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
flags=(-std=c11 -g -O1 -Wall -Wextra -Werror -fno-omit-frame-pointer -fsanitize=address,undefined)
cc "${flags[@]}" -fPIC -shared tests/fixtures/r13_core.c -o "$d/fixture.so"
cc "${flags[@]}" -fPIC -shared src/libretro_meter.c -ldl -o "$d/meter.so"
cc "${flags[@]}" tests/fixtures/r13_frontend.c -ldl -o "$d/frontend"
ASAN_OPTIONS="${ASAN_OPTIONS:-detect_leaks=1:halt_on_error=1}" UBSAN_OPTIONS="${UBSAN_OPTIONS:-halt_on_error=1}" "$d/frontend" "$d/meter.so" "$d/fixture.so" "$d/counters.bin"
