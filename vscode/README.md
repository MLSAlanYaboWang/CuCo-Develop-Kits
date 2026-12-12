# CuCo Tools for Visual Studio Code

`cuco-tools` is the VS Code companion for CuKernel 1.1.0 and CooperOS.  It
builds the kernel and the standard modules, launches QEMU, scaffolds and
installs CuPk packages, and validates CuCm/CuSh files through the host
`python -m cuco` toolchain.

The extension has no runtime network access and no runtime npm dependencies.
All work is performed by the Python and native tools in the adjacent CuKernel
checkout.

## Requirements

- Visual Studio Code 1.85 or newer.
- Node.js 18 or newer (development host only).
- Python 3, Clang/LLVM, LLD, NASM and QEMU for the CuKernel commands.
- A CuKernel checkout.  Set `CUKERNEL_ROOT`, set the `cuco.kernelRoot` setting,
  or keep `CuKernel` next to `CuCo-Develop-Kits`.

## Run the extension from source (F5)

1. Open the `vscode` directory as a VS Code workspace.
2. In a terminal in that directory, install the TypeScript build dependencies:

   ```sh
   npm install
   npm run compile
   ```

3. Press **F5**.  The included `.vscode/launch.json` starts an Extension
   Development Host using this folder as `--extensionDevelopmentPath`.
4. In the Extension Development Host, open the Command Palette and run a
   command beginning with **CuCo:**.

`npm install` only fetches the TypeScript compiler and editor typings; the
extension itself makes no network requests.  To rebuild after editing, press
F5 again (the `npm: compile` pre-launch task runs automatically) or use
`npm run watch` in a terminal.

## Commands

| Command | What it does |
|---------|--------------|
| **CuCo: Build Kernel** | Runs `python build.py` in `CUKERNEL_ROOT`. |
| **CuCo: Build Modules** | Runs `tools/build.py` from `CuKernel-Standard-Modules` with the kernel SDK. |
| **CuCo: Run QEMU** | Opens a terminal and runs `python build.py --run` (adding `--arch aarch64` when configured). |
| **CuCo: New CuPk** | Creates a source-manifest `package.json` for a new CuPk package. |
| **CuCo: Validate CuCm/CuSh** | Runs `python -m cuco cush check` for scripts or `python -m cuco cucm inspect --json` for commands, with `tools/cuco` on `PYTHONPATH`. |
| **CuCo: Install CuPk** | Runs `python -m cuco cup install <file.cupk> --root <CooperOS root>` after you choose the target root. |

## Settings

| Setting | Default | Purpose |
|---------|---------|---------|
| `cuco.pythonPath` | `python` | Python 3 executable.  Use `python3` on systems where that is the name. |
| `cuco.kernelRoot` | empty | CuKernel checkout.  Empty falls back to `CUKERNEL_ROOT`, then a sibling checkout. |
| `cuco.modulesRoot` | empty | CuKernel-Standard-Modules checkout.  Empty selects the kernel's sibling directory. |
| `cuco.qemuArch` | `amd64` | Architecture for **Build Modules** and **Run QEMU**. |

The commands use a **CuCo Tools** output channel for build logs.  Long-running
QEMU sessions run in their own integrated terminal.

## CuSh and CuPk support

- `.cush` files use the CuSh TextMate grammar, snippets for common language
  forms, and a line-comment configuration.
- `.cupk` files use the CuPk source-manifest grammar.  A `.cupk` produced by
  the packaging tool is an MXA archive; the grammar is intended for editable
  package manifests such as `templates/cupk/package.json`.

The environment in `../env` provides the same `python -m cuco` entry point from
a normal terminal.  See `../README.md` for the full setup.
