#!/usr/bin/env sh
# Source this file to activate the CuCo environment:
#     . ./env/activate.sh
#
# It exports CUKERNEL_ROOT, prepends env/ and toolchain/ to PATH, and puts
# the CuKernel tools directory on PYTHONPATH so python -m cuco can run.

set -u

if [ -n "${BASH_SOURCE:-}" ]; then
    SCRIPT_PATH=$BASH_SOURCE
elif [ -f "$PWD/env/activate.sh" ]; then
    SCRIPT_PATH="$PWD/env/activate.sh"
else
    SCRIPT_PATH=$0
fi

if [ -n "${CUKO_KIT_ROOT:-}" ]; then
    KIT_ROOT=$CUKO_KIT_ROOT
else
    SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$SCRIPT_PATH")" && pwd)
    KIT_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
fi
SCRIPT_DIR="$KIT_ROOT/env"

if [ -z "${CUKERNEL_ROOT:-}" ]; then
    CUKERNEL_ROOT="$KIT_ROOT/../CuKernel"
fi
if [ -d "$CUKERNEL_ROOT" ]; then
    CUKERNEL_ROOT=$(CDPATH= cd -- "$CUKERNEL_ROOT" && pwd)
fi
export CUKERNEL_ROOT

case ":$PATH:" in
    *":$SCRIPT_DIR:"*) ;;
    *) PATH="$SCRIPT_DIR:$PATH" ;;
esac
case ":$PATH:" in
    *":$KIT_ROOT/toolchain:"*) ;;
    *) PATH="$KIT_ROOT/toolchain:$PATH" ;;
esac
export PATH

TOOLS_PATH="$CUKERNEL_ROOT/tools"
if [ -z "${PYTHONPATH:-}" ]; then
    PYTHONPATH="$TOOLS_PATH"
else
    PYTHONPATH="$TOOLS_PATH:$PYTHONPATH"
fi
export PYTHONPATH

printf '%s\n' "CuCo environment active."
printf '  CUKERNEL_ROOT=%s\n' "$CUKERNEL_ROOT"
printf '%s\n' "  PATH includes env and toolchain"
printf '  PYTHONPATH includes %s\n' "$TOOLS_PATH"
