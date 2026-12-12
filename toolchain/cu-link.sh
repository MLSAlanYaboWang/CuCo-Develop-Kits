#!/usr/bin/env sh
# Link CuEx objects through CuKernel's tools/linker/culinker.py.

set -u

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
KIT_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)

if [ -z "${CUKERNEL_ROOT:-}" ]; then
    CUKERNEL_ROOT="$KIT_ROOT/../CuKernel"
fi
if [ -d "$CUKERNEL_ROOT" ]; then
    CUKERNEL_ROOT=$(CDPATH= cd -- "$CUKERNEL_ROOT" && pwd)
fi

LINKER="$CUKERNEL_ROOT/tools/linker/culinker.py"
if [ ! -f "$LINKER" ]; then
    printf 'CuCo cu-link: %s was not found.\n' "$LINKER" >&2
    printf '%s\n' "Set CUKERNEL_ROOT to the CuKernel checkout and try again." >&2
    exit 2
fi

PYTHONPATH="$CUKERNEL_ROOT/tools${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONPATH

if [ -n "${PYTHON:-}" ]; then
    exec "$PYTHON" "$LINKER" "$@"
fi
if command -v python3 >/dev/null 2>&1; then
    exec python3 "$LINKER" "$@"
fi
if command -v python >/dev/null 2>&1; then
    exec python "$LINKER" "$@"
fi

printf '%s\n' "CuCo cu-link: Python 3 was not found on PATH." >&2
exit 127
