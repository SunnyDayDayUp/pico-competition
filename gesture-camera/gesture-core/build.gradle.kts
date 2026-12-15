plugins {
    alias(libs.plugins.kotlin.jvm)
    `java-library`
}

// Gesture flow shared by the app and the desktop simulator: smoothing / state machine
// (FrameTracker) and the automatic shutter (GestureShutter). Shape algorithms live in
// :frame-recognition. Pure Kotlin/JVM, no Android/PICO types.
java {
    sourceCompatibility = JavaVersion.VERSION_11
    targetCompatibility = JavaVersion.VERSION_11
}

kotlin {
    compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_11) }
}

dependencies {
    api(project(":frame-recognition"))
    testImplementation(libs.junit)
}
