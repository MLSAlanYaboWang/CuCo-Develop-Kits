plugins {
    id("java")
    id("org.jetbrains.kotlin.jvm") version "1.9.24"
    id("org.jetbrains.intellij") version "1.17.4"
}

group = "org.cooper.cuco"
version = "1.1.0"

repositories {
    mavenCentral()
}

kotlin {
    jvmToolchain(17)
}

java {
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
}

intellij {
    version.set("2023.3.6")
    type.set("IC")
    plugins.set(listOf("com.intellij.java"))
    updateSinceUntilBuild.set(true)
}

tasks {
    patchPluginXml {
        sinceBuild.set("231")
        untilBuild.set("241.*")
        pluginDescription.set(
            """
            CuCo Tools for CuKernel 1.1.0 and CooperOS. Build the kernel,
            validate CuCm and CuSh files, and launch the host-side cuco tools
            from the IDE.
            """.trimIndent()
        )
    }

    buildSearchableOptions {
        enabled = false
    }

    buildPlugin {
        archiveBaseName.set("cuco-tools")
        archiveVersion.set(project.version.toString())
    }
}
