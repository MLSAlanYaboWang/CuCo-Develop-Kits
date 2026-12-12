# CuCo-Develop-Kits

Developer kits for **CuKernel / CooperOS 1.1.0**.  This repository provides:

- a VS Code extension for building the kernel and working with CuSh, CuCm and
  CuPk files;
- a JetBrains plugin built with the Gradle Kotlin DSL;
- portable environment activation scripts and compiler/tool wrappers;
- CuEx user-program and CuPk package templates;
- an offline validator (`build.py`) and a Python unittest suite.

The kit does not contain a copy of CuKernel.  It resolves the kernel checkout
through `CUKERNEL_ROOT`, which defaults to the sibling directory
`..\CuKernel` on Windows and `../CuKernel` on POSIX systems.

## Requirements

| Tool | Purpose |
|------|---------|
| Python 3.10+ | build driver, host `cuco` tools, linker, validator |
| Clang/Clang++ and LLD | freestanding CuEx and CuKM compilation |
| NASM | boot assembly in a normal CuKernel build |
| QEMU | run the built kernel |
| Node.js 18+ | building the VS Code extension |
| JDK 17 and Gradle 8.5+ | building the JetBrains plugin |

Windows, Linux and macOS hosts are supported by the shell and PowerShell
wrappers.  The current CuEx userland compiler profile is AMD64; the kernel
itself and the package formats cover x86_64 and aarch64.

## Quick start

Clone the repositories next to each other:

```text
J:\
  CuKernel\
  CuKernel-Standard-Modules\
  CuCo-Develop-Kits\
```

Activate the environment in the current shell:

```powershell
# Windows PowerShell
. .\env\activate.ps1
```

```sh
# POSIX shell
. ./env/activate.sh
```

To check every required native tool and print a clear list of what is missing:

```powershell
.\env\setup.ps1
```

```sh
. ./env/setup.sh
```

Use `activate.ps1` / `activate.sh` as a non-failing, shell-only activation
step.  If the kernel checkout is elsewhere, set `CUKERNEL_ROOT` before
activation or pass `-KernelRoot` to the PowerShell scripts.  The POSIX scripts
honor the existing `CUKERNEL_ROOT`; it can also be overridden inline:

```sh
CUKERNEL_ROOT=/opt/CuKernel . ./env/activate.sh
```

## Wrappers

The `env` directory mirrors the installed tools without copying their Python
implementations:

| Wrapper | Use |
|---------|-----|
| `env/cuco.cmd`, `env/cuco.sh` | Runs `python -m cuco` with `<CuKernel>/tools` on `PYTHONPATH`; resolves `tools/cuco` from `CUKERNEL_ROOT`. |
| `env/activate.ps1`, `env/activate.sh` | Exports `CUKERNEL_ROOT`, adds `env/` and `toolchain/` to `PATH`, and adds `<CuKernel>/tools` to `PYTHONPATH`. |
| `env/setup.ps1`, `env/setup.sh` | Checks Python, Clang, LLD, NASM and QEMU, prints missing tools, and sets `CUKERNEL_ROOT`. |

Example:

```sh
./env/cuco.sh --help
python -m cuco pack --help          # after activation
```

The `toolchain` directory contains the compiler-side wrappers:

| Wrapper | Use |
|---------|-----|
| `toolchain/cc.cmd`, `cc.sh` | Freestanding Clang++ for CuEx userland. |
| `toolchain/cu-link.cmd`, `cu-link.sh` | Runs CuKernel's `tools/linker/culinker.py`. |
| `toolchain/binarycast.cmd`, `binarycast.sh` | Runs CuKernel's `tools/binarycast` importer. |

`CXX` overrides the Clang++ executable; `PYTHON` overrides the Python
interpreter; `BINARYCAST` overrides the converter entry point.  See
[`toolchain/README.md`](toolchain/README.md) for flags and examples.

## VS Code extension

The extension source lives in [`vscode/`](vscode).  Its commands are:

- **CuCo: Build Kernel**
- **CuCo: Build Modules**
- **CuCo: Run QEMU**
- **CuCo: New CuPk**
- **CuCo: Validate CuCm/CuSh**
- **CuCo: Install CuPk**

It also registers CuSh and CuPk grammars, CuSh snippets and a shared language
configuration.

### Install and debug with F5

1. Open the `vscode` directory in VS Code (File > Open Folder).
2. In a terminal there, install the build-only dev dependencies and compile:

   ```sh
   npm install
   npm run compile
   ```

3. Press **F5**.  `.vscode/launch.json` launches an Extension Development Host
   with this directory as the extension under development.  The pre-launch
   task runs `npm: compile` again.
4. In the new window, open the Command Palette and run a **CuCo:** command.

For a packaged install, build a VSIX with the VS Code `vsce` tool, or use the
Extension Development Host directly.  The extension has no runtime npm
dependencies and performs no network access; commands invoke the local Python
and CuKernel toolchain.  Configure `cuco.kernelRoot`, `cuco.modulesRoot`,
`cuco.pythonPath` and `cuco.qemuArch` in VS Code settings when the defaults do
not match the checkout layout.

See [`vscode/README.md`](vscode/README.md) for the complete command and
settings reference.

## JetBrains plugin

The Kotlin plugin source lives in [`jetbrains/`](jetbrains).  It uses the
Gradle Kotlin DSL and IntelliJ Platform Gradle plugin 1.17.4, and registers
**Build CuKernel** and **Validate CuCm/CuSh** actions plus the application
service `CucoService`.

Build it with the Gradle wrapper:

```sh
cd jetbrains
gradle wrapper --gradle-version 8.7   # one-time wrapper generation
./gradlew buildPlugin
```

On Windows:

```bat
cd jetbrains
gradle wrapper --gradle-version 8.7
gradlew.bat buildPlugin
```

The installable archive is
`jetbrains/build/distributions/cuco-tools-1.1.0.zip`.  Install it through
**Settings > Plugins > Install Plugin from Disk**.  `./gradlew runIde` starts a
sandbox IDE with the plugin loaded.  The Gradle build downloads its own build
dependencies on first use; the plugin itself performs no network access.

See [`jetbrains/README.md`](jetbrains/README.md) for requirements and details.

## Templates

### CuEx application

`templates/cuex-app/main.cpp` is a freestanding `_start` that includes
`<cu/syscall.h>`, writes a message with syscall 1, and exits with syscall 0.
On Windows:

```bat
cd templates\cuex-app
build.cmd
```

This calls `toolchain\cc.cmd` and `toolchain\cu-link.cmd` and produces
`build\main.cuex`.  On POSIX, invoke the two wrappers directly:

```sh
toolchain/cc.sh templates/cuex-app/main.cpp -c -o templates/cuex-app/build/main.o
toolchain/cu-link.sh templates/cuex-app/build/main.o \
  -o templates/cuex-app/build/main.cuex \
  --entry _start --image-base 0x10000000000
```

### CuPk source package

`templates/cupk/package.json` is the editable source manifest consumed by the
Cooper-Software build.  It follows the CuPk fields (`name`, `version`,
`belonging`, `arch`, `description`, `rely`) and adds the build inputs:

```json
{
  "build": {
    "directory": "../cuex-app",
    "command": "build.cmd"
  },
  "programs": [
    {
      "source": "../cuex-app/build/main.cuex",
      "member": "prog/Hello.cuex",
      "arch": "x86_64"
    }
  ]
}
```

The build driver runs the declared command, copies each `programs[].source`
into the CuPk member named by `programs[].member`, and then packages the result
as an MXA `.cupk`.  A `.cupk` archive itself is binary; this `package.json` is
the source form.

### CuCm command payload

`templates/cucm/command.cpp` is the AMD64 CuEx payload for a multi-architecture
CuCm.  Build it with `toolchain/cc` and `toolchain/cu-link`; package the linked
image as `x86_64/<name>.bin` together with the aarch64 payload and a
`description` member, as specified in CuKernel's `docs/formats/CUCM.md`.

## Validation

Everything in this kit can be checked offline:

```sh
python build.py --check
python build.py --check --json
python -m unittest discover -s tests -v
```

`build.py` checks the repository layout, parses every JSON document, verifies
the VS Code and JetBrains metadata, checks the setup scripts and wrappers, and
runs the unittest suite.  `--json` prints a machine-readable report and
`--no-tests` limits the run to static checks.  It uses only the Python standard
library and never contacts the network.

## Repository layout

```text
CuCo-Develop-Kits/
  README.md  LICENSE  .gitignore  build.py
  vscode/       extension manifest, TypeScript source, grammars, snippets
  jetbrains/    Gradle Kotlin DSL project, plugin.xml, actions, service
  env/          setup, activation and python -m cuco wrappers
  toolchain/    compiler, CuLinker and binarycast wrappers
  templates/    CuEx app, CuPk source manifest, CuCm payload
  tests/        unittest layout and integration checks
```

## License

Apache License 2.0.  The license text is copied from the CuKernel repository.
