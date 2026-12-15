package com.example.gesturecamera.p9b56714c.camera

import android.Manifest
import android.content.pm.PackageManager
import android.util.Log
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.ContextCompat

/**
 * Runtime request for android.permission.CAMERA, required before camera-derived SpatialML
 * readback (spatial-ml_core-concepts_secure-mode-and-readback-mode.md). Asked at most once per
 * process: on denial the app keeps working (framing, shutter) and simply saves no photos, with no
 * retry loop.
 */
object CameraPermission {
    /** Why the app needs the camera; show it next to / before the system dialog. */
    const val RATIONALE_TEXT =
        "拍照需要相机权限：快门触发时，应用从头显的透视相机取一帧画面，只裁出取景框里的部分保存为照片。" +
            "照片只存在本机，不会上传。"

    /** Status line after a denial. */
    const val DENIED_TEXT = "未授予相机权限：可以照常取景，但不会生成照片。可在系统设置里为本应用打开相机权限。"

    @Volatile private var asked = false

    /**
     * Requests the permission once when [enabled] (place it after the hand-tracking request has
     * finished: Android shows one permission dialog at a time) and reports the result to
     * [capturer]. Already granted → reports true without a dialog.
     */
    @Composable
    fun Request(capturer: PhotoCapturer, enabled: Boolean = true) {
        val context = LocalContext.current
        val launcher =
            rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
                capturer.onPermissionResult(granted)
            }
        LaunchedEffect(enabled) {
            if (!enabled) return@LaunchedEffect
            val granted =
                ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) ==
                    PackageManager.PERMISSION_GRANTED
            when {
                granted -> capturer.onPermissionResult(true)
                !asked -> {
                    asked = true
                    Log.i("GestureCam", "PHOTO requesting camera permission: $RATIONALE_TEXT")
                    launcher.launch(Manifest.permission.CAMERA)
                }
                else -> capturer.onPermissionResult(false)
            }
        }
    }
}
