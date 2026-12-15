plugins {
    alias(libs.plugins.kotlin.jvm)
}

// Frame recognition: hand joints → standard frame shapes (rectangle now; circle, heart… later).
// Pure Kotlin/JVM, no Android/PICO types, so the same algorithms run in the desktop simulator and
// on the headset. Tune on device through each recognizer's Config (see AGENTS.md).
java {
    sourceCompatibility = JavaVersion.VERSION_11
    targetCompatibility = JavaVersion.VERSION_11
}

kotlin {
    compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_11) }
}

dependencies {
    testImplementation(libs.junit)
}
