#!/usr/bin/env python3
"""Validate the CuCo-Develop-Kits repository.

The validator is deliberately offline and dependency-free.  It checks the
files that make up the kit, parses every JSON document, verifies the editor
and environment integration at a structural level, and then runs the unittest
suite in ``tests/``.

Examples::

    python build.py --check
    python build.py --check --json
    python build.py --check --no-tests --verbose
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
KIT_NAME = "CuCo-Develop-Kits"
KIT_VERSION = "1.1.0"

REQUIRED_FILES = [
    "README.md",
    "LICENSE",
    ".gitignore",
    "build.py",
    "vscode/package.json",
    "vscode/tsconfig.json",
    "vscode/src/extension.ts",
    "vscode/syntaxes/cush.tmLanguage.json",
    "vscode/syntaxes/cupk.tmLanguage.json",
    "vscode/language-configuration.json",
    "vscode/snippets/cush.json",
    "vscode/README.md",
    "jetbrains/build.gradle.kts",
    "jetbrains/settings.gradle.kts",
    "jetbrains/gradle.properties",
    "jetbrains/src/main/resources/META-INF/plugin.xml",
    "jetbrains/src/main/kotlin/org/cooper/cuco/actions/BuildAction.kt",
    "jetbrains/src/main/kotlin/org/cooper/cuco/actions/ValidateAction.kt",
    "jetbrains/src/main/kotlin/org/cooper/cuco/services/CucoService.kt",
    "jetbrains/src/main/resources/fileTemplates/CuSh.cush.ft",
    "jetbrains/README.md",
    "env/setup.ps1",
    "env/setup.sh",
    "env/cuco.cmd",
    "env/cuco.sh",
    "env/activate.ps1",
    "env/activate.sh",
    "toolchain/cc.cmd",
    "toolchain/cc.sh",
    "toolchain/cu-link.cmd",
    "toolchain/cu-link.sh",
    "toolchain/binarycast.cmd",
    "toolchain/binarycast.sh",
    "toolchain/README.md",
    "templates/cuex-app/main.cpp",
    "templates/cuex-app/build.cmd",
    "templates/cupk/package.json",
    "templates/cucm/command.cpp",
    "tests/test_layout.py",
]

VSCODE_COMMANDS = [
    "cuco.buildKernel",
    "cuco.buildModules",
    "cuco.runQemu",
    "cuco.newCuPk",
    "cuco.validate",
    "cuco.installCuPk",
]

SKIP_JSON_DIRS = {
    ".git",
    ".gradle",
    ".idea",
    "build",
    "dist",
    "node_modules",
    "out",
    "__pycache__",
}


class Report:
    def __init__(self) -> None:
        self.checks: list[dict[str, Any]] = []
        self.errors: list[str] = []

    def check(self, check_id: str, ok: bool, detail: str = "") -> bool:
        self.checks.append({"id": check_id, "ok": bool(ok), "detail": detail})
        if not ok:
            self.errors.append(f"{check_id}: {detail}" if detail else check_id)
        return bool(ok)

    @property
    def ok(self) -> bool:
        return not self.errors


def iter_json_files() -> list[Path]:
    files: list[Path] = []
    for path in sorted(ROOT.rglob("*.json")):
        if any(part in SKIP_JSON_DIRS for part in path.relative_to(ROOT).parts):
            continue
        files.append(path)
    return files


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def check_required_files(report: Report) -> None:
    missing: list[str] = []
    empty: list[str] = []
    for relative in REQUIRED_FILES:
        path = ROOT / relative
        if not path.is_file():
            missing.append(relative)
        elif path.stat().st_size == 0:
            empty.append(relative)
    report.check(
        "files.required",
        not missing and not empty,
        "missing: " + ", ".join(missing) if missing else
        ("empty: " + ", ".join(empty) if empty else
         f"{len(REQUIRED_FILES)} required files present"),
    )

    executables = [
        "env/setup.sh",
        "env/cuco.sh",
        "env/activate.sh",
        "toolchain/cc.sh",
        "toolchain/cu-link.sh",
        "toolchain/binarycast.sh",
    ]
    absent = [name for name in executables if not (ROOT / name).exists()]
    report.check(
        "files.shell-scripts",
        not absent,
        "missing: " + ", ".join(absent) if absent else
        f"{len(executables)} POSIX scripts present",
    )


def check_license(report: Report) -> None:
    text = (ROOT / "LICENSE").read_text(encoding="utf-8", errors="replace")
    ok = "Apache License" in text and "Version 2.0" in text and "END OF TERMS" in text
    report.check("license.apache-2.0", ok, "Apache-2.0 license text present" if ok else "license text is not Apache-2.0")


def check_json(report: Report) -> dict[Path, Any]:
    documents: dict[Path, Any] = {}
    failed: list[str] = []
    for path in iter_json_files():
        try:
            documents[path] = load_json(path)
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            failed.append(f"{path.relative_to(ROOT)}: {error}")
    report.check(
        "json.parse",
        not failed,
        "; ".join(failed) if failed else f"{len(documents)} JSON documents parsed",
    )
    return documents


def check_vscode(report: Report, documents: dict[Path, Any]) -> None:
    manifest_path = ROOT / "vscode" / "package.json"
    manifest = documents.get(manifest_path)
    if not isinstance(manifest, dict):
        report.check("vscode.manifest", False, "package.json is missing or not an object")
        return

    problems: list[str] = []
    if manifest.get("name") != "cuco-tools":
        problems.append("name must be cuco-tools")
    if not manifest.get("publisher"):
        problems.append("publisher is required")
    if not manifest.get("version"):
        problems.append("version is required")
    if manifest.get("main") != "./out/extension.js":
        problems.append("main must be ./out/extension.js")
    if not isinstance(manifest.get("engines"), dict) or "vscode" not in manifest["engines"]:
        problems.append("engines.vscode is required")
    if not manifest.get("activationEvents"):
        problems.append("activationEvents must be explicit")

    contributes = manifest.get("contributes")
    if not isinstance(contributes, dict):
        contributes = {}
        problems.append("contributes is required")
    commands = contributes.get("commands", [])
    command_ids = {item.get("command") for item in commands if isinstance(item, dict)}
    absent = [command_id for command_id in VSCODE_COMMANDS if command_id not in command_ids]
    if absent:
        problems.append("missing commands: " + ", ".join(absent))
    for item in commands:
        if not isinstance(item, dict) or not item.get("title"):
            problems.append("every contributed command needs a title")
            break

    grammars = contributes.get("grammars", [])
    grammar_paths = []
    for grammar in grammars if isinstance(grammars, list) else []:
        if not isinstance(grammar, dict):
            problems.append("grammar entries must be objects")
            break
        grammar_paths.append(grammar.get("path"))
        if not grammar.get("scopeName"):
            problems.append("grammar is missing scopeName")
        path = ROOT / "vscode" / str(grammar.get("path", ""))
        if not path.is_file():
            problems.append(f"grammar file missing: {grammar.get('path')}")
    if len(grammar_paths) < 2:
        problems.append("both CuSh and CuPk grammars must be contributed")

    languages = contributes.get("languages", [])
    language_ids = {item.get("id") for item in languages if isinstance(item, dict)}
    for language_id in ("cush", "cupk"):
        if language_id not in language_ids:
            problems.append(f"language missing: {language_id}")

    report.check("vscode.manifest", not problems, "; ".join(problems) if problems else
                 "extension manifest, commands, languages and grammars are valid")

    tsconfig_path = ROOT / "vscode" / "tsconfig.json"
    tsconfig = documents.get(tsconfig_path)
    ts_ok = isinstance(tsconfig, dict) and isinstance(tsconfig.get("compilerOptions"), dict)
    if ts_ok:
        options = tsconfig["compilerOptions"]
        ts_ok = options.get("outDir") == "out" and options.get("rootDir") == "src"
    report.check(
        "vscode.tsconfig",
        ts_ok,
        "tsconfig emits src/ to out/" if ts_ok else "tsconfig must use rootDir src and outDir out",
    )

    extension_path = ROOT / "vscode" / "src" / "extension.ts"
    extension = extension_path.read_text(encoding="utf-8", errors="replace")
    absent = [command_id for command_id in VSCODE_COMMANDS if command_id not in extension]
    uses_vscode = "from 'vscode'" in extension or 'from "vscode"' in extension
    report.check(
        "vscode.extension-source",
        not absent and uses_vscode,
        "missing handlers: " + ", ".join(absent) if absent else
        ("extension does not import vscode" if not uses_vscode else
         "all commands are registered in extension.ts"),
    )

    snippet_path = ROOT / "vscode" / "snippets" / "cush.json"
    snippets = documents.get(snippet_path)
    snippet_ok = isinstance(snippets, dict) and bool(snippets)
    if snippet_ok:
        for value in snippets.values():
            if not isinstance(value, dict) or "prefix" not in value or "body" not in value:
                snippet_ok = False
                break
    report.check(
        "vscode.snippets",
        snippet_ok,
        "CuSh snippets are well formed" if snippet_ok else
        "snippet entries need prefix and body",
    )


def check_grammars(report: Report, documents: dict[Path, Any]) -> None:
    problems: list[str] = []
    for name in ("cush.tmLanguage.json", "cupk.tmLanguage.json"):
        path = ROOT / "vscode" / "syntaxes" / name
        document = documents.get(path)
        if not isinstance(document, dict):
            problems.append(f"{name} is not a JSON object")
            continue
        if not document.get("scopeName"):
            problems.append(f"{name} has no scopeName")
        if not isinstance(document.get("patterns"), list) or not document["patterns"]:
            problems.append(f"{name} has no patterns")
    report.check("vscode.grammars", not problems, "; ".join(problems) if problems else
                 "TextMate grammars have scope names and patterns")


def check_environment(report: Report) -> None:
    checks = {
        "env/setup.ps1": ("python", "clang", "lld", "nasm", "qemu", "CUKERNEL_ROOT"),
        "env/setup.sh": ("python", "clang", "lld", "nasm", "qemu", "CUKERNEL_ROOT"),
    }
    problems: list[str] = []
    for name, tokens in checks.items():
        text = (ROOT / name).read_text(encoding="utf-8", errors="replace")
        for token in tokens:
            if token not in text:
                problems.append(f"{name} does not mention {token}")
    report.check("env.tool-checks", not problems, "; ".join(problems) if problems else
                 "setup scripts check python, clang, lld, nasm and qemu")

    ps1 = (ROOT / "env" / "setup.ps1").read_text(encoding="utf-8", errors="replace")
    sh = (ROOT / "env" / "setup.sh").read_text(encoding="utf-8", errors="replace")
    defaults_ok = "..\\CuKernel" in ps1 and "../CuKernel" in sh
    report.check(
        "env.default-root",
        defaults_ok,
        "sibling CuKernel default is present on both platforms" if defaults_ok else
        "setup scripts must default CUKERNEL_ROOT to the sibling CuKernel checkout",
    )

    wrapper_checks: list[tuple[str, tuple[str, ...]]] = [
        ("env/cuco.cmd", ("-m cuco", "PYTHONPATH", "tools\\cuco")),
        ("env/cuco.sh", ("-m cuco", "PYTHONPATH", "tools/cuco")),
        ("env/activate.ps1", ("CUKERNEL_ROOT", "PYTHONPATH")),
        ("env/activate.sh", ("CUKERNEL_ROOT", "PYTHONPATH")),
    ]
    problems = []
    for name, tokens in wrapper_checks:
        text = (ROOT / name).read_text(encoding="utf-8", errors="replace")
        for token in tokens:
            if token not in text:
                problems.append(f"{name} does not contain {token}")
    report.check("env.wrappers", not problems, "; ".join(problems) if problems else
                 "cuco and activate wrappers wire CUKERNEL_ROOT and PYTHONPATH")

    tool_checks: list[tuple[str, tuple[str, ...]]] = [
        ("toolchain/cc.cmd", ("clang++", "sdk\\include", "--target=x86_64-unknown-none-elf")),
        ("toolchain/cc.sh", ("clang++", "sdk/include", "--target=x86_64-unknown-none-elf")),
        ("toolchain/cu-link.cmd", ("culinker.py", "CUKERNEL_ROOT")),
        ("toolchain/cu-link.sh", ("culinker.py", "CUKERNEL_ROOT")),
        ("toolchain/binarycast.cmd", ("binarycast", "CUKERNEL_ROOT")),
        ("toolchain/binarycast.sh", ("binarycast", "CUKERNEL_ROOT")),
    ]
    problems = []
    for name, tokens in tool_checks:
        text = (ROOT / name).read_text(encoding="utf-8", errors="replace")
        for token in tokens:
            if token not in text:
                problems.append(f"{name} does not contain {token}")
    report.check("toolchain.wrappers", not problems, "; ".join(problems) if problems else
                 "compiler, linker and binarycast wrappers target the kernel checkout")


def check_jetbrains(report: Report) -> None:
    gradle = (ROOT / "jetbrains" / "build.gradle.kts").read_text(
        encoding="utf-8", errors="replace"
    )
    plugin_version = "1.17" in gradle and "org.jetbrains.intellij" in gradle
    kotlin_dsl = "plugins {" in gradle and "intellij {" in gradle
    report.check(
        "jetbrains.gradle",
        plugin_version and kotlin_dsl,
        "Kotlin DSL uses the IntelliJ Platform plugin 1.17.x" if plugin_version and kotlin_dsl
        else "build.gradle.kts must be Kotlin DSL with org.jetbrains.intellij 1.17.x",
    )

    xml_path = ROOT / "jetbrains" / "src" / "main" / "resources" / "META-INF" / "plugin.xml"
    try:
        root = ET.parse(xml_path).getroot()
    except (ET.ParseError, OSError) as error:
        report.check("jetbrains.plugin-xml", False, str(error))
        return
    problems: list[str] = []
    if root.tag not in ("idea-plugin",):
        problems.append("root element must be idea-plugin")
    if root.findtext("id") != "org.cooper.cuco":
        problems.append("plugin id must be org.cooper.cuco")
    actions = root.findall("./actions/action")
    if not actions:
        problems.append("at least one action is required")
    services = root.findall(".//applicationService")
    if not services:
        problems.append("an applicationService is required")
    class_attributes = [action.get("class", "") for action in actions]
    for expected in ("BuildAction", "ValidateAction"):
        if not any(expected in value for value in class_attributes):
            problems.append(f"{expected} is not registered")
    service = services[0].get("serviceImplementation", "") if services else ""
    if "CucoService" not in service:
        problems.append("CucoService is not registered")
    report.check("jetbrains.plugin-xml", not problems, "; ".join(problems) if problems else
                 "plugin.xml registers both actions and the CuCo service")


def check_templates(report: Report) -> None:
    main_text = (ROOT / "templates" / "cuex-app" / "main.cpp").read_text(
        encoding="utf-8", errors="replace"
    )
    markers = ("CU_SYS_WRITE", "CU_SYS_EXIT", "int $0x80", "_start", "<cu/syscall.h>")
    absent = [marker for marker in markers if marker not in main_text]
    report.check(
        "templates.cuex",
        not absent,
        "CuEx template uses the syscall ABI header and int 0x80" if not absent else
        "missing: " + ", ".join(absent),
    )

    build_cmd = (ROOT / "templates" / "cuex-app" / "build.cmd").read_text(
        encoding="utf-8", errors="replace"
    )
    build_ok = "cc.cmd" in build_cmd and "cu-link.cmd" in build_cmd
    report.check(
        "templates.cuex-build",
        build_ok,
        "CuEx build script uses the kit compiler and linker wrappers" if build_ok else
        "build.cmd must call toolchain/cc.cmd and toolchain/cu-link.cmd",
    )

    command_text = (ROOT / "templates" / "cucm" / "command.cpp").read_text(
        encoding="utf-8", errors="replace"
    )
    command_ok = "<cu/syscall.h>" in command_text and "CU_SYS_EXIT" in command_text
    report.check(
        "templates.cucm",
        command_ok,
        "CuCm command payload uses the native syscall ABI" if command_ok else
        "command.cpp must include cu/syscall.h and use the native ABI",
    )

    try:
        package = load_json(ROOT / "templates" / "cupk" / "package.json")
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        package = None
        report.check("templates.cupk", False, str(error))
    else:
        required = ("name", "version", "belonging", "arch", "description", "programs")
        missing = [key for key in required if key not in package] if isinstance(package, dict) else required
        programs = package.get("programs") if isinstance(package, dict) else None
        report.check(
            "templates.cupk",
            not missing and isinstance(programs, list) and bool(programs),
            "missing: " + ", ".join(missing) if missing else
            ("programs must be a non-empty list" if not isinstance(programs, list) or not programs
             else "CuPk source manifest is complete"),
        )


def collect_static_checks() -> Report:
    report = Report()
    check_required_files(report)
    check_license(report)
    documents = check_json(report)
    check_vscode(report, documents)
    check_grammars(report, documents)
    check_environment(report)
    check_jetbrains(report)
    check_templates(report)
    return report


def run_tests(report: Report, verbose: bool) -> dict[str, Any]:
    command = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]
    try:
        completed = subprocess.run(
            command,
            cwd=str(ROOT),
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=180,
        )
        output = (completed.stdout or "") + (completed.stderr or "")
        ok = completed.returncode == 0
        detail = "unittest discovery passed" if ok else f"unittest discovery exited {completed.returncode}"
    except (OSError, subprocess.SubprocessError) as error:
        completed = None
        output = str(error)
        ok = False
        detail = f"could not run tests: {error}"
    report.check("tests.unittest", ok, detail)
    if verbose and output:
        print(output, file=sys.stderr, end="" if output.endswith("\n") else "\n")
    return {
        "command": command,
        "returncode": completed.returncode if completed is not None else None,
        "output": output,
        "ok": ok,
    }


def build_report(static_report: Report, tests: dict[str, Any] | None, ran_tests: bool) -> dict[str, Any]:
    errors = list(static_report.errors)
    if tests is not None and not tests["ok"]:
        errors.append(
            f"tests.unittest: exited {tests.get('returncode')} - see tests.output"
        )
    return {
        "kit": KIT_NAME,
        "version": KIT_VERSION,
        "root": str(ROOT),
        "ok": static_report.ok and (tests is None or tests["ok"]),
        "checks": static_report.checks,
        "tests": {
            "ran": ran_tests,
            **(tests or {}),
        },
        "errors": errors,
    }


def print_human(report: dict[str, Any], verbose: bool) -> None:
    print(f"{KIT_NAME} {KIT_VERSION} validation")
    print(f"root: {report['root']}")
    for check in report["checks"]:
        if check["ok"]:
            print(f"  [ok]   {check['id']} - {check['detail']}")
        else:
            print(f"  [FAIL] {check['id']} - {check['detail']}")
    tests = report["tests"]
    if tests.get("ran"):
        status = "ok" if tests.get("ok") else "FAIL"
        print(f"  [{status}] tests - exit {tests.get('returncode')}")
        if verbose and not tests.get("ok"):
            print(tests.get("output", ""))
    print("Result:", "PASS" if report["ok"] else "FAIL")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate the CuCo-Develop-Kits repository without using the network."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="run all static checks and the unittest suite (the default)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print a machine-readable validation report",
    )
    parser.add_argument(
        "--no-tests",
        action="store_true",
        help="skip unittest discovery (static checks only)",
    )
    parser.add_argument("--verbose", action="store_true", help="show unittest output")
    args = parser.parse_args(argv)

    static_report = collect_static_checks()
    tests = None
    ran_tests = not args.no_tests
    if ran_tests:
        tests = run_tests(static_report, args.verbose)

    report = build_report(static_report, tests, ran_tests)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_human(report, args.verbose)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
