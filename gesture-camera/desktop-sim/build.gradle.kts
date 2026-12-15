plugins {
    alias(libs.plugins.kotlin.jvm)
    application
}

// Desktop gesture simulator: webcam (MediaPipe in the browser) → this server → gesture-core.
// Run: ./gradlew :desktop-sim:run   then open http://localhost:8765
java {
    sourceCompatibility = JavaVersion.VERSION_11
    targetCompatibility = JavaVersion.VERSION_11
}

kotlin {
    compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_11) }
}

dependencies {
    implementation(project(":gesture-core"))
    testImplementation(libs.junit)
}

application {
    mainClass.set("gesturecamera.sim.MainKt")
}

tasks.named<JavaExec>("run") {
    // Serve files and write outputs relative to this module.
    workingDir = projectDir
}
