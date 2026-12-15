package com.example.gesturecamera.p9b56714c.camera

/*
 * The photo geometry (camera pose / intrinsics, crop planning, camera-view hand clearance) is pure
 * Kotlin and lives in gesture-core (`gesturecamera.core.capture`), so the desktop simulator and
 * offline analysis tools use the same math as the headset. These aliases keep the app's
 * `camera.*` names working.
 */

typealias CameraIntrinsics = gesturecamera.core.capture.CameraIntrinsics
typealias CameraExtrinsics = gesturecamera.core.capture.CameraExtrinsics
typealias CameraPose = gesturecamera.core.capture.CameraPose
typealias CropPlan = gesturecamera.core.capture.CropPlan
typealias CaptureClearance = gesturecamera.core.capture.CaptureClearance
typealias CaptureClearanceConfig = gesturecamera.core.capture.CaptureClearanceConfig
typealias CaptureGeometry = gesturecamera.core.capture.CaptureGeometry
