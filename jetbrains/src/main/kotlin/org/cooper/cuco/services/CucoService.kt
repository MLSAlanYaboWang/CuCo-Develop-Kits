package org.cooper.cuco.services

import com.intellij.openapi.project.Project
import java.io.File
import java.nio.charset.StandardCharsets
import java.nio.file.Files
import java.nio.file.Path

/**
 * Application-level bridge between the IDE actions and the host CuKernel
 * tools.  The service never uses a shell, so paths containing spaces are
 * passed safely to Python and the kernel build driver.
 */
class CucoService {
    fun kernelRoot(project: Project?): Path {
        val candidates = linkedSetOf<Path>()

        System.getenv("CUKERNEL_ROOT")
            ?.takeIf { it.isNotBlank() }
            ?.let { candidates.add(Path.of(it).toAbsolutePath().normalize()) }

        project?.basePath?.let { basePath ->
            val base = Path.of(basePath)
            candidates.add(base.resolve("CuKernel"))
            candidates.add(base.resolve("../CuKernel").normalize())
            candidates.add(base.resolve("../../CuKernel").normalize())
        }

        candidates.add(Path.of("..", "CuKernel").toAbsolutePath().normalize())

        return candidates.firstOrNull(::isKernelRoot)
            ?: throw IllegalStateException(
                "CuKernel checkout not found. Set CUKERNEL_ROOT or keep CuKernel " +
                    "next to the CuCo-Develop-Kits checkout."
            )
    }

    fun pythonExecutable(): String =
        System.getenv("CUKO_PYTHON")
            ?.takeIf { it.isNotBlank() }
            ?: if (System.getProperty("os.name").lowercase().contains("win")) {
                "python"
            } else {
                "python3"
            }

    fun buildKernel(project: Project, onLine: (String) -> Unit): Int {
        val root = kernelRoot(project)
        return runCommand(
            command = listOf(pythonExecutable(), "build.py"),
            workingDirectory = root,
            environment = cucoEnvironment(root),
            onLine = onLine
        )
    }

    fun validateFile(project: Project, file: Path, onLine: (String) -> Unit): Int {
        val extension = file.fileName.toString().substringAfterLast('.', "").lowercase()
        val root = kernelRoot(project)
        val command = when (extension) {
            "cush" -> listOf(
                pythonExecutable(),
                "-m",
                "cuco",
                "cush",
                "check",
                file.toAbsolutePath().normalize().toString()
            )
            "cucm" -> listOf(
                pythonExecutable(),
                "-m",
                "cuco",
                "cucm",
                "inspect",
                file.toAbsolutePath().normalize().toString(),
                "--json"
            )
            else -> throw IllegalArgumentException("Select a .cucm or .cush file.")
        }
        return runCommand(
            command = command,
            workingDirectory = root,
            environment = cucoEnvironment(root),
            onLine = onLine
        )
    }

    private fun isKernelRoot(path: Path): Boolean =
        Files.isRegularFile(path.resolve("build.py")) &&
            Files.isRegularFile(path.resolve("sdk/include/cu/syscall.h"))

    private fun cucoEnvironment(root: Path): Map<String, String> {
        val tools = root.resolve("tools").toString()
        val existing = System.getenv("PYTHONPATH").orEmpty()
        val pythonPath = if (existing.isBlank()) {
            tools
        } else {
            tools + File.pathSeparator + existing
        }
        return mapOf(
            "CUKERNEL_ROOT" to root.toString(),
            "PYTHONPATH" to pythonPath
        )
    }

    private fun runCommand(
        command: List<String>,
        workingDirectory: Path,
        environment: Map<String, String>,
        onLine: (String) -> Unit
    ): Int {
        val builder = ProcessBuilder(command)
            .directory(workingDirectory.toFile())
            .redirectErrorStream(true)
        builder.environment().putAll(environment)

        val process = try {
            builder.start()
        } catch (error: Exception) {
            throw IllegalStateException(
                "Could not start ${command.firstOrNull() ?: "the tool"}: ${error.message}",
                error
            )
        }

        try {
            process.inputStream.bufferedReader(StandardCharsets.UTF_8).useLines { lines ->
                lines.forEach(onLine)
            }
            return process.waitFor()
        } catch (error: InterruptedException) {
            process.destroyForcibly()
            Thread.currentThread().interrupt()
            throw IllegalStateException("The CuCo command was interrupted.", error)
        }
    }
}
