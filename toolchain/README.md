# CuCo toolchain wrappers

These scripts are thin launchers for the host-side tools that live in the
CuKernel checkout.  They deliberately do not copy the implementations into
this repository.  `CUKERNEL_ROOT` selects the checkout and defaults to the
sibling `../CuKernel` (`..\CuKernel` on Windows).

## `cc` - freestanding CuEx compiler

`cc.cmd` and `cc.sh` invoke Clang++ with the CuEx userland profile used by the
kernel loader:

- `x86_64-unknown-none-elf`, `/LLVM`, large code model;
- no exceptions, RTTI, stack protector, PIC/PIE, or compiler builtins;
- no SSE/AVX/MMX/x87 registers;
- `CuKernel/sdk/include` added to the include path.

Compile a CuEx source file:

```sh
toolchain/cc.sh templates/cuex-app/main.cpp -c -o build/main.o
```

```bat
toolchain\cc.cmd templates\cuex-app\main.cpp -c -o build\main.o
```

Set `CXX` to an explicit Clang++ executable when it is not on `PATH`.  The
wrapper intentionally targets the AMD64 CuEx ABI currently accepted by the
kernel's user loader.

## `cu-link` - CuEx linker

`cu-link.cmd` and `cu-link.sh` run
`<CuKernel>/tools/linker/culinker.py`.  Use `--entry _start`, a non-PIE image
base of `0x10000000000`, and the large code model produced by `cc`:

```sh
toolchain/cu-link.sh build/main.o -o build/main.cuex \
    --entry _start --image-base 0x10000000000
```

The output is an MXA-wrapped CuEx accepted by the kernel's `run` command when
placed on a mounted FAT32 data disk.

## `binarycast` - foreign binary importer

`binarycast.cmd` and `binarycast.sh` locate and run the converter under
`<CuKernel>/tools/binarycast`.  When the directory is a Python package (the
normal 1.1.0 layout), the wrapper puts `<CuKernel>/tools` on `PYTHONPATH` and
runs `python -m binarycast`.  Older standalone layouts are also supported via
`binarycast.py` or `main.py`.  Set `BINARYCAST` to override the entry point.
If the checkout does not contain the converter, the wrapper exits with a clear
diagnostic instead of failing with a Python traceback.

## Relationship to the kernel tools

| Wrapper | CuKernel implementation |
|---------|-------------------------|
| `cc` | Clang++ and `sdk/include/cu/*.h` |
| `cu-link` | `tools/linker/culinker.py` |
| `binarycast` | `tools/binarycast/` |
| `../env/cuco` | `tools/cuco/` (`python -m cuco`) |

The `env` wrappers put `<CuKernel>/tools` on `PYTHONPATH`; these toolchain
wrappers are not Python packages and only add the paths needed by their
individual tools.
