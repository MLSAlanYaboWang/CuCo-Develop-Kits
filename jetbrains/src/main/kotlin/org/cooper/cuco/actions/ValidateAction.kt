package org.cooper.cuco.actions

import com.intellij.openapi.actionSystem.ActionUpdateThread
import com.intellij.openapi.actionSystem.AnAction
import com.intellij.openapi.actionSystem.AnActionEvent
import com.intellij.openapi.application.ApplicationManager
import com.intellij.openapi.fileChooser.FileChooser
import com.intellij.openapi.fileChooser.FileChooserDescriptor
import com.intellij.openapi.progress.ProgressIndicator
import com.intellij.openapi.progress.Task
import com.intellij.openapi.project.DumbAware
import com.intellij.openapi.ui.Messages
import org.cooper.cuco.services.CucoService
import java.nio.file.Path

class ValidateAction : AnAction(), DumbAware {
    override fun getActionUpdateThread(): ActionUpdateThread = ActionUpdateThread.BGT

    override fun update(event: AnActionEvent) {
        event.presentation.isEnabled = event.project != null
    }

    override fun actionPerformed(event: AnActionEvent) {
        val project = event.project ?: return
        val descriptor = FileChooserDescriptor(true, false, false, false, false, false)
            .withTitle("Validate CuCm/CuSh")
            .withDescription("Select a CuCm command or CuSh script to validate.")
            .withFileFilter { file ->
                val extension = file.extension
                extension != null &&
                    (extension.equals("cucm", ignoreCase = true) ||
                        extension.equals("cush", ignoreCase = true))
            }
        val selected = FileChooser.chooseFile(descriptor, project, null) ?: return
        val file = Path.of(selected.path)
        val service = ApplicationManager.getApplication().getService(CucoService::class.java)

        object : Task.Backgroundable(project, "Validating ${selected.name}", true) {
            private var exitCode = -1
            private val output = StringBuilder()

            override fun run(indicator: ProgressIndicator) {
                indicator.isIndeterminate = true
                exitCode = service.validateFile(project, file) { line ->
                    output.appendLine(line)
                    indicator.text = line.take(120)
                }
            }

            override fun onSuccess() {
                ApplicationManager.getApplication().invokeLater {
                    if (exitCode == 0) {
                        Messages.showInfoMessage(
                            project,
                            "${selected.name} is valid.",
                            "CuCo Tools"
                        )
                    } else {
                        Messages.showErrorDialog(
                            project,
                            tail(output.toString()),
                            "Validation failed (exit $exitCode)"
                        )
                    }
                }
            }

            override fun onThrowable(error: Throwable) {
                ApplicationManager.getApplication().invokeLater {
                    Messages.showErrorDialog(
                        project,
                        error.message ?: error.toString(),
                        "Validation failed"
                    )
                }
            }
        }.queue()
    }

    private fun tail(text: String): String {
        val lines = text.lines()
        return if (lines.size <= 40) text else lines.takeLast(40).joinToString("\n")
    }
}
