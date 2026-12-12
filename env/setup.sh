#!/usr/bin/env sh
# Check the CuKernel 1.1.0 host tools and export CUKERNEL_ROOT.
#
# Run with "." to keep CUKERNEL_ROOT in the current shell:
#     . ./env/setup.sh

set -u

# A top-level "return" is valid only when this file is sourced.  Detect that
# case so a missing tool never closes the caller's interactive shell.
if [ "${0##*/}" = "setup.sh" ]; then
    SETUP_SOURCED=0
    SCRIPT_PATH=$0
else
    SETUP_SOURCED=1
    if [ -n "${BASH_SOURCE:-}" ]; then
        SCRIPT_PATH=$BASH_SOURCE
    elif [ -f "$PWD/env/setup.sh" ]; then
        SCRIPT_PATH="$PWD/env/setup.sh"
    else
        SCRIPT_PATH=$0
    fi
fi

if [ -n "${CUKO_KIT_ROOT:-}" ]; then
    KIT_ROOT=$CUKO_KIT_ROOT
else
    SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$SCRIPT_PATH")" && pwd)
    KIT_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
fi

if [ -z "${CUKERNEL_ROOT:-}" ]; then
    CUKERNEL_ROOT="$KIT_ROOT/../CuKernel"
fi
if [ -d "$CUKERNEL_ROOT" ]; then
    CUKERNEL_ROOT=$(CDPATH= cd -- "$CUKERNEL_ROOT" && pwd)
fi
export CUKERNEL_ROOT

printf '%s\n' "CuCo development environment"
printf '  kit root:      %s\n' "$KIT_ROOT"
printf '  CUKERNEL_ROOT: %s\n' "$CUKERNEL_ROOT"

if [ ! -f "$CUKERNEL_ROOT/build.py" ]; then
    printf '%s\n' "  warning: CuKernel build.py was not found under CUKERNEL_ROOT." >&2
fi

missing=""

check_tool() {
    tool_name=$1
    shift
    for candidate in "$@"; do
        case "$candidate" in
            */*)
                if [ -x "$candidate" ] && [ ! -d "$candidate" ]; then
                    printf '  found    %s: %s\n' "$tool_name" "$candidate"
                    return 0
                fi
                ;;
            *)
                if command -v "$candidate" >/dev/null 2>&1; then
                    printf '  found    %s: %s\n' "$tool_name" "$candidate"
                    return 0
                fi
                ;;
        esac
    done
    printf '  MISSING  %s (looked for: %s)\n' "$tool_name" "$*" >&2
    missing="$missing $tool_name"
    return 1
}

check_tool python python3 python
check_tool clang clang clang++
check_tool lld ld.lld lld
check_tool nasm nasm \
    "$CUKERNEL_ROOT/tools/vendor/NASM/nasm" \
    "$CUKERNEL_ROOT/tools/vendor/NASM/nasm.exe"
check_tool qemu qemu-system-x86_64 qemu-system-aarch64 \
    "$CUKERNEL_ROOT/tools/vendor/QEMU/qemu-system-x86_64" \
    "$CUKERNEL_ROOT/tools/vendor/QEMU/qemu-system-x86_64.exe" \
    "$CUKERNEL_ROOT/tools/vendor/QEMU/qemu-aarch64/qemu-system-aarch64" \
    "$CUKERNEL_ROOT/tools/vendor/QEMU/qemu-aarch64/qemu-system-aarch64.exe" \
    "$CUKERNEL_ROOT/tools/vendor/QEMU/qemu-system-aarch64" \
    "$CUKERNEL_ROOT/tools/vendor/QEMU/qemu-system-aarch64.exe"

if [ -n "$missing" ]; then
    printf '\nMissing tools:%s\n' "$missing" >&2
    printf '%s\n' "Install them or add their directories to PATH, then run setup again." >&2
    if [ "$SETUP_SOURCED" -eq 1 ]; then
        return 1
    fi
    exit 1
fi

printf '\n%s\n' "Environment ready. CUKERNEL_ROOT=$CUKERNEL_ROOT"
if [ "$SETUP_SOURCED" -eq 1 ]; then
    return 0
fi
exit 0
