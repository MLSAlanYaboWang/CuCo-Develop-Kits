#!/usr/bin/env sh
# Freestanding Clang++ wrapper for CuEx user programs.

set -u

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
KIT_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)

if [ -z "${CUKERNEL_ROOT:-}" ]; then
    CUKERNEL_ROOT="$KIT_ROOT/../CuKernel"
fi
if [ -d "$CUKERNEL_ROOT" ]; then
    CUKERNEL_ROOT=$(CDPATH= cd -- "$CUKERNEL_ROOT" && pwd)
fi

if [ ! -f "$CUKERNEL_ROOT/sdk/include/cu/syscall.h" ]; then
    printf 'CuCo cc: CuKernel SDK headers were not found under %s.\n' "$CUKERNEL_ROOT" >&2
    printf '%s\n' "Set CUKERNEL_ROOT to the CuKernel checkout and try again." >&2
    exit 2
fi

if [ -n "${CXX:-}" ]; then
    CLANG=$CXX
elif command -v clang++ >/dev/null 2>&1; then
    CLANG=clang++
else
    printf '%s\n' "CuCo cc: clang++ was not found on PATH." >&2
    printf '%s\n' "Install LLVM or set CXX to the clang++ executable." >&2
    exit 127
fi

exec "$CLANG" \
    --target=x86_64-unknown-none-elf \
    -std=c++20 \
    -O2 \
    -ffreestanding \
    -nostdinc++ \
    -fno-exceptions \
    -fno-rtti \
    -fno-threadsafe-statics \
    -fno-use-cxa-atexit \
    -fno-stack-protector \
    -fno-pic \
    -fno-pie \
    -fno-builtin \
    -fno-asynchronous-unwind-tables \
    -fno-unwind-tables \
    -mcmodel=large \
    -mgeneral-regs-only \
    -mno-mmx \
    -mno-sse \
    -mno-sse2 \
    -mno-avx \
    -mno-avx2 \
    -mno-80387 \
    -Wall \
    -Wextra \
    -Wpedantic \
    -D__CUEX__=1 \
    "-I$CUKERNEL_ROOT/sdk/include" \
    "$@"
