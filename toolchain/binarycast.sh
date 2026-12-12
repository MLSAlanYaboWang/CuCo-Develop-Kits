#!/usr/bin/env sh
# Run CuKernel's tools/binarycast converter.

set -u

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
KIT_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)

if [ -z "${CUKERNEL_ROOT:-}" ]; then
    CUKERNEL_ROOT="$KIT_ROOT/../CuKernel"
fi
if [ -d "$CUKERNEL_ROOT" ]; then
    CUKERNEL_ROOT=$(CDPATH= cd -- "$CUKERNEL_ROOT" && pwd)
fi

run_script() {
    entry=$1
    shift
    if [ -n "${PYTHON:-}" ]; then
        exec "$PYTHON" "$entry" "$@"
    fi
    if command -v python3 >/dev/null 2>&1; then
        exec python3 "$entry" "$@"
    fi
    if command -v python >/dev/null 2>&1; then
        exec python "$entry" "$@"
    fi
    printf '%s\n' "CuCo binarycast: Python 3 was not found on PATH." >&2
    exit 127
}

if [ -n "${BINARYCAST:-}" ]; then
    if [ ! -f "$BINARYCAST" ]; then
        printf 'CuCo binarycast: %s was not found.\n' "$BINARYCAST" >&2
        exit 2
    fi
    run_script "$BINARYCAST" "$@"
fi

if [ -f "$CUKERNEL_ROOT/tools/binarycast/__init__.py" ]; then
    PYTHONPATH="$CUKERNEL_ROOT/tools${PYTHONPATH:+:$PYTHONPATH}"
    export PYTHONPATH
    if [ -n "${PYTHON:-}" ]; then
        exec "$PYTHON" -m binarycast "$@"
    fi
    if command -v python3 >/dev/null 2>&1; then
        exec python3 -m binarycast "$@"
    fi
    if command -v python >/dev/null 2>&1; then
        exec python -m binarycast "$@"
    fi
    printf '%s\n' "CuCo binarycast: Python 3 was not found on PATH." >&2
    exit 127
fi

for candidate in \
    "$CUKERNEL_ROOT/tools/binarycast/binarycast.py" \
    "$CUKERNEL_ROOT/tools/binarycast/main.py"
do
    if [ -f "$candidate" ]; then
        run_script "$candidate" "$@"
    fi
done

printf 'CuCo binarycast: the converter was not found under %s.\n' \
    "$CUKERNEL_ROOT/tools/binarycast" >&2
printf '%s\n' "Set CUKERNEL_ROOT or set BINARYCAST to its Python entry point." >&2
exit 2
