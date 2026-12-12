# CuCo Tools for JetBrains IDEs

This plugin brings the CuKernel 1.1.0 workflow into IntelliJ IDEA 2023.3 and
newer.  It is built with the Gradle Kotlin DSL and the IntelliJ Platform
Gradle plugin 1.17.4.

## Features

- **Tools > Build CuKernel** runs `python build.py` in the configured kernel
  checkout.
- **Tools > Validate CuCm/CuSh** chooses a `.cucm` or `.cush` file and runs
  `python -m cuco cush check <file>` or
  `python -m cuco cucm inspect <file> --json` with `tools/cuco` on
  `PYTHONPATH`.
- A **CuSh Script** file template creates a CuSh script with standard header
  variables.  Use **File > New > Edit File Templates** to insert it.
- The application service `org.cooper.cuco.services.CucoService` resolves the
  CuKernel checkout and owns all Python process execution.

No command uses a shell or opens a network connection.

## Requirements

- JDK 17.
- Gradle 8.5 or newer to generate the wrapper.
- Python 3 with CuKernel's `tools/cuco` package installed in the sibling
  CuKernel checkout.
- A CuKernel checkout.  Set `CUKERNEL_ROOT` or keep `CuKernel` next to this
  repository.  The IDE project base path is also checked.

## Build the plugin

```sh
cd jetbrains
gradle wrapper --gradle-version 8.7
./gradlew buildPlugin
```

The first Gradle invocation downloads the Kotlin/IntelliJ build dependencies
and the IDEA Community artifacts; subsequent builds use the Gradle cache.
The installable ZIP is written to:

```text
build/distributions/cuco-tools-1.1.0.zip
```

To launch a sandboxed IDE with the plugin installed:

```sh
./gradlew runIde
```

On Windows use `gradlew.bat buildPlugin`.

## Install in an IDE

1. Open **Settings > Plugins**.
2. Choose the gear menu and **Install Plugin from Disk...**.
3. Select `build/distributions/cuco-tools-1.1.0.zip`.
4. Restart the IDE when prompted.

The plugin targets IntelliJ IDEA Community 2023.3 and patches its supported
range to builds 231 through 241.

## Environment

The plugin uses:

- `CUKERNEL_ROOT` when set; otherwise a sibling `CuKernel` directory relative
  to the project.
- `CUKO_PYTHON` to override the Python executable.  The default is `python`
  on Windows and `python3` elsewhere.
- `PYTHONPATH=<CuKernel>/tools` while running `python -m cuco`.

Build output and validation messages are shown in dialogs and the IDE log.
