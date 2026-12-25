plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.chaquo.python")
}

// One version for both lines: the phone reads the number out of the Python
// package it carries, so the APK and the Windows setup can never disagree.
val assistantInit = rootProject.file("../assistant/__init__.py")
val appVersion: String = Regex("__version__ = \"([^\"]+)\"")
    .find(assistantInit.readText())?.groupValues?.get(1)
    ?: throw GradleException("The version could not be read from assistant/__init__.py")
// A version with fewer than three parts is padded, so 7.1 gets 70100 and
// still sorts above 6.6.24 (60624): a short number must not break the build.
val versionParts = appVersion.split(".").map { it.toIntOrNull() ?: 0 } + listOf(0, 0)
val appVersionCode = versionParts[0] * 10000 + versionParts[1] * 100 + versionParts[2]

// The Python the build machine runs pip with. The CI sets BUILD_PYTHON.
val buildPythonPath: String = System.getenv("BUILD_PYTHON") ?: "/usr/bin/python3"

android {
    namespace = "org.blindteck.allinone"
    compileSdk = 35

    defaultConfig {
        applicationId = "org.blindteck.allinone"
        minSdk = 26
        targetSdk = 35
        versionCode = appVersionCode
        versionName = appVersion
        // Every phone and tablet shape, on the three architectures Android
        // phones actually have.
        ndk {
            abiFilters += listOf("arm64-v8a", "armeabi-v7a", "x86_64")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
    }

    lint {
        // Accessibility findings are warnings in lint; the app's own tests fail
        // the build on a control with no words, so lint only has to be clean.
        abortOnError = true
        checkReleaseBuilds = false
    }

    packaging {
        resources.excludes += setOf("META-INF/*.kotlin_module")
    }
}

chaquopy {
    defaultConfig {
        version = "3.10"
        buildPython(buildPythonPath)
        pip {}
    }
    sourceSets {
        getByName("main") {
            srcDir("src/main/python")
        }
    }
}

// The assistant package is copied in from the one place it lives, so the phone
// always carries the same code as the desktop rather than a copy that drifts.
val syncAssistant = tasks.register<Sync>("syncAssistant") {
    from(rootProject.file("../assistant"))
    into(layout.projectDirectory.dir("src/main/python/assistant"))
    exclude("__pycache__/**")
}

// The MIT licence of the code the app carries travels inside the app, because
// the licence says the notice goes with every copy of the software.
val copyLicences = tasks.register<Copy>("copyLicences") {
    from(rootProject.file("../third_party/freefall/LICENSE")) {
        rename { "freefall-LICENSE.txt" }
    }
    from(rootProject.file("../THIRD-PARTY-NOTICES.md"))
    into(layout.projectDirectory.dir("src/main/assets"))
}

tasks.named("preBuild") {
    dependsOn(syncAssistant, copyLicences)
}

// Chaquopy's own tasks read that folder, so they must wait for the copy.
tasks.matching { it.name.contains("Python") }.configureEach {
    dependsOn(syncAssistant)
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2024.12.01"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.core:core-ktx:1.13.1")
}
