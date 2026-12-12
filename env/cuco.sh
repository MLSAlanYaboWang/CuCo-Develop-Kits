#!/usr/bin/env sh
# Run the CuKernel host cuco package with tools/cuco on PYTHONPATH.
# The package is implemented in the CuKernel checkout; this wrapper only
# resolves the checkout and invokes python -m cuco.

set -u

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
KIT_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)

if [ -z "${CUKERNEL_ROOT:-}" ]; then
    CUKERNEL_ROOT="$KIT_ROOT/../CuKernel"
fi
if [ -d "$CUKERNEL_ROOT" ]; then
    CUKERNEL_ROOT=$(CDPATH= cd -- "$CUKERNEL_ROOT" && pwd)
fi
export CUKERNEL_ROOT

if [ ! -d "$CUKERNEL_ROOT/tools/cuco" ]; then
    printf 'CuCo: %s/tools/cuco was not found.\n' "$CUKERNEL_ROOT" >&2
    printf '%s\n' "Set CUKERNEL_ROOT to the CuKernel checkout and try again." >&2
    exit 2
fi

PYTHONPATH="$CUKERNEL_ROOT/tools${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONPATH

if [ -n "${PYTHON:-}" ]; then
    exec "$PYTHON" -m cuco "$@"
fi
if command -v python3 >/dev/null 2>&1; then
    exec python3 -m cuco "$@"
fi
if command -v python >/dev/null 2>&1; then
    exec python -m cuco "$@"
fi

printf '%s\n' "CuCo: Python 3 was not found on PATH." >&2
exit 127
