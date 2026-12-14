#!/bin/sh
set -eu
cd "$(dirname "$0")"
"${ZIG:-zig}" cc -target wasm32-freestanding -O3 -msimd128 -nostdlib -Wl,--no-entry \
  -Wl,--export=linear -Wl,--export=bipolar -Wl,--export=best -Wl,--export=__heap_base \
  -Wl,--export-memory -Wl,--strip-all kernels.c -o kernels.wasm
