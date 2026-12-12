"""Structural tests for the CuCo-Develop-Kits repository.

These tests intentionally use only the Python standard library.  They do not
contact the network, invoke an editor, or require a CuKernel checkout next to
this repository.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VSCODE = ROOT / "vscode"
JETBRAINS = ROOT / "jetbrains"
SKIP_JSON_DIRS = {"__pycache__", ".git", "node_modules", "out", "build", "dist"}


class LayoutTests(unittest.TestCase):
    def test_root_documents_exist(self) -> None:
        for name in ("README.md", "LICENSE", ".gitignore", "build.py"):
            path = ROOT / name
            self.assertTrue(path.is_file(), name)
            self.assertGreater(path.stat().st_size, 0, name)
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("Apache License", license_text)
        self.assertIn("Version 2.0", license_text)

    def test_all_json_documents_parse(self) -> None:
        documents = 0
        for path in sorted(ROOT.rglob("*.json")):
            if any(part in SKIP_JSON_DIRS for part in path.relative_to(ROOT).parts):
                continue
            with self.subTest(path=str(path.relative_to(ROOT))):
                json.loads(path.read_text(encoding="utf-8"))
                documents += 1
        self.assertGreaterEqual(documents, 5)

    def test_vscode_extension_manifest(self) -> None:
        manifest = json.loads((VSCODE / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "cuco-tools")
        self.assertEqual(manifest["main"], "./out/extension.js")
        self.assertIn("vscode", manifest["engines"])
        self.assertTrue(manifest["activationEvents"])

        contributes = manifest["contributes"]
        commands = {entry["command"] for entry in contributes["commands"]}
        expected = {
            "cuco.buildKernel",
            "cuco.buildModules",
            "cuco.runQemu",
            "cuco.newCuPk",
            "cuco.validate",
            "cuco.installCuPk",
        }
        self.assertTrue(expected.issubset(commands), sorted(expected - commands))
        for command in contributes["commands"]:
            self.assertIn("title", command)

        language_ids = {entry["id"] for entry in contributes["languages"]}
        self.assertIn("cush", language_ids)
        self.assertIn("cupk", language_ids)

        grammars = contributes["grammars"]
        self.assertEqual(len(grammars), 2)
        for grammar in grammars:
            self.assertTrue(grammar["scopeName"])
            grammar_path = VSCODE / grammar["path"]
            self.assertTrue(grammar_path.is_file(), grammar_path)
            document = json.loads(grammar_path.read_text(encoding="utf-8"))
            self.assertTrue(document["patterns"])

        extension_source = (VSCODE / "src" / "extension.ts").read_text(encoding="utf-8")
        for command in expected:
            self.assertIn(command, extension_source)

    def test_vscode_snippets(self) -> None:
        snippets = json.loads((VSCODE / "snippets" / "cush.json").read_text(encoding="utf-8"))
        self.assertTrue(snippets)
        for name, snippet in snippets.items():
            with self.subTest(snippet=name):
                self.assertIn("prefix", snippet)
                self.assertIn("body", snippet)
                self.assertIn("description", snippet)

    def test_setup_scripts_check_required_tools(self) -> None:
        powershell = (ROOT / "env" / "setup.ps1").read_text(encoding="utf-8")
        shell = (ROOT / "env" / "setup.sh").read_text(encoding="utf-8")
        for token in ("python", "clang", "lld", "nasm", "qemu", "CUKERNEL_ROOT"):
            self.assertIn(token, powershell)
            self.assertIn(token, shell)
        self.assertIn("..\\CuKernel", powershell)
        self.assertIn("../CuKernel", shell)

    def test_wrappers_wire_the_kernel_checkout(self) -> None:
        cuco_cmd = (ROOT / "env" / "cuco.cmd").read_text(encoding="utf-8")
        cuco_sh = (ROOT / "env" / "cuco.sh").read_text(encoding="utf-8")
        for text in (cuco_cmd, cuco_sh):
            self.assertIn("-m cuco", text)
            self.assertIn("PYTHONPATH", text)
            self.assertIn("tools", text)
            self.assertIn("cuco", text)
        self.assertIn("tools\\cuco", cuco_cmd)
        self.assertIn("tools/cuco", cuco_sh)

        cc_cmd = (ROOT / "toolchain" / "cc.cmd").read_text(encoding="utf-8")
        cc_sh = (ROOT / "toolchain" / "cc.sh").read_text(encoding="utf-8")
        for text in (cc_cmd, cc_sh):
            self.assertIn("clang++", text)
            self.assertIn("--target=x86_64-unknown-none-elf", text)
            self.assertIn("sdk", text)
            self.assertIn("include", text)

        for name in ("cu-link.cmd", "cu-link.sh"):
            text = (ROOT / "toolchain" / name).read_text(encoding="utf-8")
            self.assertIn("culinker.py", text)

    def test_shell_scripts_have_valid_syntax(self) -> None:
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash is not available")
        scripts = sorted(ROOT.rglob("*.sh"))
        self.assertGreaterEqual(len(scripts), 5)
        for script in scripts:
            with self.subTest(script=str(script.relative_to(ROOT))):
                completed = subprocess.run(
                    [bash, "-n", str(script)],
                    text=True,
                    capture_output=True,
                    timeout=20,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_cuex_template_uses_native_syscalls(self) -> None:
        source = (ROOT / "templates" / "cuex-app" / "main.cpp").read_text(encoding="utf-8")
        self.assertIn("<cu/syscall.h>", source)
        self.assertIn("CU_SYS_WRITE", source)
        self.assertIn("CU_SYS_EXIT", source)
        self.assertIn("int $0x80", source)
        self.assertIn("_start", source)

        build_cmd = (ROOT / "templates" / "cuex-app" / "build.cmd").read_text(encoding="utf-8")
        self.assertIn("cc.cmd", build_cmd)
        self.assertIn("cu-link.cmd", build_cmd)
        self.assertIn("--entry _start", build_cmd)

    def test_cupk_template_is_a_source_manifest(self) -> None:
        manifest = json.loads(
            (ROOT / "templates" / "cupk" / "package.json").read_text(encoding="utf-8")
        )
        for key in ("name", "version", "belonging", "arch", "description", "programs"):
            self.assertIn(key, manifest)
        self.assertTrue(manifest["programs"])
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")

    def test_cucm_template(self) -> None:
        source = (ROOT / "templates" / "cucm" / "command.cpp").read_text(encoding="utf-8")
        self.assertIn("<cu/syscall.h>", source)
        self.assertIn("CU_SYS_WRITE", source)
        self.assertIn("CU_SYS_EXIT", source)
        self.assertIn("int $0x80", source)

    def test_editors_use_the_real_cuco_cli(self) -> None:
        extension = (VSCODE / "src" / "extension.ts").read_text(encoding="utf-8")
        service = (
            JETBRAINS
            / "src"
            / "main"
            / "kotlin"
            / "org"
            / "cooper"
            / "cuco"
            / "services"
            / "CucoService.kt"
        ).read_text(encoding="utf-8")
        for source, quote in ((extension, "'"), (service, '"')):
            for token in ("cush", "check", "cucm", "inspect"):
                self.assertIn(f"{quote}{token}{quote}", source)
        self.assertIn("'cup'", extension)
        self.assertIn("'install'", extension)
        self.assertIn("'--root'", extension)

    def test_jetbrains_plugin_structure(self) -> None:
        gradle = (JETBRAINS / "build.gradle.kts").read_text(encoding="utf-8")
        self.assertIn("org.jetbrains.intellij", gradle)
        self.assertRegex(gradle, r'id\("org\.jetbrains\.intellij"\) version "1\.17\.\d+"')
        self.assertIn("intellij {", gradle)
        self.assertIn("buildPlugin", (JETBRAINS / "README.md").read_text(encoding="utf-8"))

        xml_path = JETBRAINS / "src" / "main" / "resources" / "META-INF" / "plugin.xml"
        root = ET.parse(xml_path).getroot()
        self.assertEqual(root.tag, "idea-plugin")
        self.assertEqual(root.findtext("id"), "org.cooper.cuco")
        actions = root.findall("./actions/action")
        self.assertGreaterEqual(len(actions), 1)
        classes = " ".join(action.get("class", "") for action in actions)
        self.assertIn("BuildAction", classes)
        self.assertIn("ValidateAction", classes)
        services = root.findall(".//applicationService")
        self.assertTrue(services)
        self.assertIn("CucoService", services[0].get("serviceImplementation", ""))

        for relative in (
            "actions/BuildAction.kt",
            "actions/ValidateAction.kt",
            "services/CucoService.kt",
        ):
            path = JETBRAINS / "src" / "main" / "kotlin" / "org" / "cooper" / "cuco" / relative
            self.assertTrue(path.is_file(), path)
            self.assertGreater(path.stat().st_size, 0, path)
        self.assertTrue((JETBRAINS / "src" / "main" / "resources" / "fileTemplates" / "CuSh.cush.ft").is_file())

    def test_required_integration_files_exist(self) -> None:
        expected = [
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
            "vscode/README.md",
            "jetbrains/README.md",
        ]
        for relative in expected:
            with self.subTest(file=relative):
                path = ROOT / relative
                self.assertTrue(path.is_file(), relative)
                self.assertGreater(path.stat().st_size, 0, relative)


if __name__ == "__main__":
    unittest.main()
