package com.example.gesturecamera.p9b56714c.content

import com.example.gesturecamera.p9b56714c.pro.ProCapture

import android.util.Log
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind

/**
 * The single capture entry point: called once per auto-shutter photo with the frozen [frame]
 * (world meters), the [head] pose at that moment and the shape [kind]. [hands]: the hand joints
 * the photo must not contain (gesture mode passes the hands at the shutter,
 * `CaptureGeometry.handsToClear`; the crop shrinks until they are clear as the camera sees them,
 * R-339). In gesture mode [head] frames from the camera (`CameraPose.framingHead`). The Stage logs the
 * `CAPTURE #n kind=… by=… t=…` line itself right before calling this, so the log format does not
 * depend on the implementation here.
 *
 * Called on the main thread from the Stage's per-sample update: it must return quickly and do
 * any image work off the main thread ([PhotoCapturer] does).
 */
fun onCapture(frame: ShapeFrame, head: HeadPose, kind: ShapeKind, hands: List<HandJoints> = emptyList()) {
    // Pro mode (self-timer, burst, bracketing, EV/WB) schedules the actual camera captures.
    if (!ProCapture.shoot(frame, head, kind, by = "gesture", hands = hands)) {
        Log.i("GestureCam", "Capture hook: pro sequence still running, shutter ignored")
    }
}
