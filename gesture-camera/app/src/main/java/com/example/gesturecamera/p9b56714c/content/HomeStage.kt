package com.example.gesturecamera.p9b56714c.content

import com.example.gesturecamera.p9b56714c.CaptureMode

import android.content.pm.PackageManager
import android.util.Log
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.example.gesturecamera.p9b56714c.AppState
import com.example.gesturecamera.p9b56714c.dock.DockLayer
import com.example.gesturecamera.p9b56714c.record.SessionRecorder
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.tracking.hand.HandJoint
import com.pico.spatial.tracking.hand.HandPose
import com.pico.spatial.tracking.hand.HandTrackingProvider
import com.pico.spatial.tracking.hmd.HMDTrackingProvider
import com.pico.spatial.ui.foundation.content.SpatialView
import com.example.gesturecamera.p9b56714c.camera.CameraPermission
import com.example.gesturecamera.p9b56714c.camera.PhotoCapturer
import com.example.gesturecamera.p9b56714c.dock.UiDrag
import com.example.gesturecamera.p9b56714c.pro.FrameOverlay
import com.example.gesturecamera.p9b56714c.pro.ProCapture
import com.example.gesturecamera.p9b56714c.RectAspect
import gesturecamera.core.capture.CameraIntrinsics
import gesturecamera.core.capture.CameraPose
import gesturecamera.core.capture.CaptureGeometry
import gesturecamera.recognition.ShapeFrame
import gesturecamera.core.FrameState
import gesturecamera.core.FrameTracker
import gesturecamera.core.GestureShutter
import gesturecamera.core.ShutterOutput
import gesturecamera.core.ShutterPhase
import gesturecamera.recognition.FrameRecognizers
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.Vec3
import java.io.File

private const val TAG = "GestureCam"
private const val HAND_TRACKING_PERMISSION = "com.picovr.permission.HAND_TRACKING"

/**
 * Gesture mode: every registered gesture → standard outline → auto shutter. The 2D controls live
 * in Planar windows opened from the dock ([DockLayer], which also opens the control window on
 * start and closes all windows with the Stage). Shared state goes through [AppState]; each
 * capture goes to [onCapture].
 *
 * State changes and tracking availability are logged under the "GestureCam" tag so agents can
 * verify behaviour from logcat (the emulator UI is only visible to the user).
 */
@Composable
fun HomeStage() {
    val context = LocalContext.current
    // Always-present dock (缩略栏) that opens the windows; also owns the window lifecycle.
    DockLayer()
    var permissionGranted by remember {
        mutableStateOf(
            ContextCompat.checkSelfPermission(context, HAND_TRACKING_PERMISSION) ==
                PackageManager.PERMISSION_GRANTED
        )
    }
    val launcher =
        rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
            Log.i(TAG, "Hand tracking permission granted=$granted")
            permissionGranted = granted
        }
    LaunchedEffect(Unit) { if (!permissionGranted) launcher.launch(HAND_TRACKING_PERMISSION) }

    if (permissionGranted) {
        // One scene at a time: gesture mode (hands make the frame) or card mode (placed frame).
        when (AppState.mode) {
            CaptureMode.GESTURE -> GestureFrameScene()
            CaptureMode.CARD -> CardScene()
        }
    }
}

/** Mutable bits the per-frame update loop keeps between samples. */
private class SceneState {
    /** Recognizer settings the current shutter was built with (lock level, L aspect). */
    var settingsApplied: Pair<Boolean, RectAspect>? = null
    /** Hands-free crop shown during the countdown / cooldown, computed once per lock. */
    var clearedFor: ShapeFrame? = null
    var clearedFrame: ShapeFrame? = null
    var lastRecordedHands: Any? = null
    /** Captures fired this session (the `#n` in the CAPTURE log line). */
    var captureCount = 0
}

@Composable
private fun GestureFrameScene() {
    val context = LocalContext.current
    val handProvider = remember { HandTrackingProvider() }
    val hmdProvider = remember { HMDTrackingProvider() }
    DisposableEffect(handProvider, hmdProvider) {
        Log.i(TAG, "Hand tracking start: ${handProvider.start()}, HMD start: ${hmdProvider.start()}")
        onDispose {
            handProvider.stop()
            hmdProvider.stop()
        }
    }

    // Real photos: SpatialML VST readback (camera/PhotoCapturer). Started once per scene; the
    // camera permission is asked after hand tracking (Android shows one dialog at a time).
    val capturer = remember { PhotoCapturer.shared(context) }
    DisposableEffect(capturer) {
        capturer.start()
        onDispose {
            ProCapture.cancel("gesture scene closed")
            capturer.close()
        }
    }
    CameraPermission.Request(capturer, enabled = true)
    // Pro composition aids (grid / level) drawn inside the live frame.
    val overlay = remember { FrameOverlay() }
    DisposableEffect(overlay) { onDispose { overlay.release() } }

    // Every hand / head sample is recorded for offline tuning (desktop-sim replay / probe).
    val recorder = remember {
        SessionRecorder(File(context.getExternalFilesDir(null), "recordings")).also {
            Log.i(TAG, "RECORDING file=${it.file.absolutePath}")
        }
    }
    DisposableEffect(recorder) { onDispose { recorder.close() } }
    val lifecycleOwner = LocalLifecycleOwner.current
    DisposableEffect(lifecycleOwner, recorder) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_PAUSE || event == Lifecycle.Event.ON_STOP) recorder.flush()
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }

    // SpatialView.update runs on recomposition, not on a frame clock: collecting the tracking
    // flows as Compose state is what re-runs it for every new hand / head sample (SDK sample
    // pattern, spatial-sdk_tracking_hmd-tracking.md). Reading latestData alone ran update once.
    val handData by handProvider.dataFlow.collectAsState(initial = handProvider.latestData)
    val hmdData by hmdProvider.dataFlow.collectAsState(initial = hmdProvider.latestData)
    val root = remember { Entity() }
    val outline = remember { FrameOutline() }
    val scene = remember { SceneState() }
    DisposableEffect(outline) { onDispose { outline.release() } }
    var shutter by remember { mutableStateOf(newShutter(lockLevel = false, aspect = RectAspect.R3_2)) }
    var lastSupport by remember { mutableStateOf("") }
    var lastHands by remember { mutableStateOf("") }
    var lastKey by remember { mutableStateOf("") }

    SpatialView(
        update = { _, _ ->
            val support = "${handProvider.state}/${handProvider.supportState}"
            if (support != lastSupport) {
                Log.i(TAG, "Hand tracking state: $support")
                lastSupport = support
            }

            val hands = handData
            val hmd = hmdData.hmdPose
            // Frames are defined as the photo camera sees the hands (its optical centre is the
            // framing eye): the region inside the hands is then exactly what the camera can shoot
            // without them, instead of being shrunk for the eye ↔ camera parallax.
            val head =
                CameraPose.framingHead(
                    HeadPose(
                        position = hmd.position.toVec3(),
                        forward = hmd.rotation.rotateVector(Vector3(0f, 0f, -1f)).toVec3(),
                        up = hmd.rotation.rotateVector(Vector3.UP).toVec3(),
                    ),
                    capturer.config.extrinsics,
                )
            val now = recorder.sessionMillis()
            ProCapture.onHeadPose(head) // delayed (timer / burst) shots use the pose at firing time

            // The recognizers are rebuilt (and the shutter reset) when a setting they use changes.
            val settings = AppState.lockLevel to AppState.rectAspect
            if (scene.settingsApplied != settings) {
                shutter = newShutter(settings.first, settings.second)
                scene.settingsApplied = settings
                Log.i(TAG, "SETTINGS recognizers lockLevel=${settings.first} rectAspect=${settings.second.label}")
            }

            // While a panel disc is dragged (and briefly after), the pinch must not be read as a frame gesture.
            val uiBusy = UiDrag.blocking()
            val leftJoints = if (uiBusy) null else hands.left?.toHandJoints()
            val rightJoints = if (uiBusy) null else hands.right?.toHandJoints()
            if (hands !== scene.lastRecordedHands) {
                recorder.record(now, leftJoints, rightJoints, head)
                scene.lastRecordedHands = hands
            }
            val handsSummary =
                "left=${if (leftJoints != null) "seen" else "none"} right=${if (rightJoints != null) "seen" else "none"}"
            if (handsSummary != lastHands) {
                Log.i(TAG, "Hands $handsSummary")
                lastHands = handsSummary
            }

            val out = shutter.update(left = leftJoints, right = rightJoints, head = head, nowMillis = now)
            val f = out.frame
            val key = "${out.phase}/${out.state}/${f?.kind}"
            if (key != lastKey) {
                Log.i(
                    TAG,
                    "Frame phase=${out.phase} state=${out.state}" +
                        (f?.let { " kind=${it.kind} size=%.3fx%.3fm tilt=%.1f".format(it.width, it.height, it.tiltDeg) } ?: "") +
                        " by=${shutter.recognizers.lastMatch ?: "-"} t=$now",
                )
                if (out.phase == ShutterPhase.COUNTDOWN && !lastKey.startsWith("COUNTDOWN")) capturer.prewarm()
                lastKey = key
            }
            out.capture?.let { capture ->
                scene.captureCount++
                Log.i(
                    TAG,
                    "CAPTURE #${scene.captureCount} kind=${capture.kind} by=${shutter.recognizers.lastMatch ?: "-"} t=$now",
                )
                // The photo is cut from the camera image at the shutter: keep clear of the hands
                // there (a hand not tracked now falls back to its pose at lock).
                val clearOf = CaptureGeometry.handsToClear(out.lockHands, leftJoints, rightJoints)
                onCapture(frame = capture, head = head, kind = capture.kind, hands = clearOf)
            }
            // Snapshot state ignores equal writes, so this only invalidates the window on change.
            AppState.status = statusText(out, leftJoints != null, rightJoints != null)
            outline.show(out.copy(frame = displayFrame(out, scene, capturer)), root)
            overlay.show(
                out.frame?.takeIf { out.state != FrameState.IDLE },
                AppState.pro.grid,
                AppState.pro.levelIndicator,
                head.worldUp,
                root,
            )
        },
    ) { content, _ ->
        root.addChild(outline.root)
        root.addChild(overlay.root)
        content.addEntity(root)
    }
}

/** Shutter plus the recognizer set inside it (kept for `lastMatch` in the logs). */
private class Shutter(val recognizers: FrameRecognizers) {
    private val shutter = GestureShutter(FrameTracker(recognizers))

    fun update(left: HandJoints?, right: HandJoints?, head: HeadPose, nowMillis: Long): ShutterOutput =
        shutter.update(left = left, right = right, head = head, nowMillis = nowMillis)
}

private fun newShutter(lockLevel: Boolean, aspect: RectAspect) =
    Shutter(FrameRecognizers.default(allowTilt = !lockLevel, rectAspect = aspect.ratio))

/**
 * The frame to draw. Once locked (countdown, cooldown) it is the photo's actual crop: the locked
 * frame shrunk until the hands at lock are clear as the camera sees them
 * ([CaptureGeometry.clearedFrame], same math as the photo), so the user sees what will be in the
 * picture. Computed once per lock with the latest camera K (or the headset's known K).
 */
private fun displayFrame(out: ShutterOutput, scene: SceneState, capturer: PhotoCapturer): ShapeFrame? {
    val f = out.frame ?: return null
    val lock = out.lockHands ?: return f
    if (scene.clearedFor !== f) {
        scene.clearedFor = f
        val k = capturer.lastIntrinsics ?: CameraIntrinsics.HEADSET_3248
        val cfg = capturer.config
        val cleared = CaptureGeometry.clearedFrame(f, lock.head, k, cfg.extrinsics, cfg.sceneDepthM, lock.hands, cfg.clearance)
        scene.clearedFrame = cleared?.first
        cleared?.second?.let { c ->
            if (c.hands > 0) Log.i(TAG, "Frame cleared for camera kind=${f.kind} ${c.describe()}")
        }
    }
    return scene.clearedFrame ?: f
}

private fun statusText(out: ShutterOutput, left: Boolean, right: Boolean): String {
    val name = out.frame?.kind?.let { SHAPE_NAMES[it] } ?: ""
    return when (out.phase) {
        ShutterPhase.COUNTDOWN -> "$name 已锁定 · 即将拍摄"
        ShutterPhase.COOLDOWN -> "已拍摄"
        ShutterPhase.REARM -> "已拍摄 · 放下手后可以再拍"
        ShutterPhase.TRACKING ->
            when (out.state) {
                FrameState.LOCKED -> "$name 已锁定"
                FrameState.PREVIEW -> "识别到 $name · 稳住，进度走满就锁定"
                FrameState.IDLE ->
                    if (!left && !right) "请把双手举到眼前" else "请比出一个取景手势"
            }
    }
}

internal fun HandPose.toHandJoints(): HandJoints {
    fun p(index: HandJoint.Index): Vec3 = this[index].position.toVec3()
    return HandJoints(
        thumbProximal = p(HandJoint.Index.THUMB_PROXIMAL),
        thumbDistal = p(HandJoint.Index.THUMB_DISTAL),
        thumbTip = p(HandJoint.Index.THUMB_TIP),
        indexProximal = p(HandJoint.Index.INDEX_PROXIMAL),
        indexIntermediate = p(HandJoint.Index.INDEX_INTERMEDIATE),
        indexTip = p(HandJoint.Index.INDEX_TIP),
        wrist = p(HandJoint.Index.WRIST),
        thumbMetacarpal = p(HandJoint.Index.THUMB_METACARPAL),
        indexDistal = p(HandJoint.Index.INDEX_DISTAL),
        middleProximal = p(HandJoint.Index.MIDDLE_PROXIMAL),
        middleIntermediate = p(HandJoint.Index.MIDDLE_INTERMEDIATE),
        middleDistal = p(HandJoint.Index.MIDDLE_DISTAL),
        middleTip = p(HandJoint.Index.MIDDLE_TIP),
        ringProximal = p(HandJoint.Index.RING_PROXIMAL),
        ringIntermediate = p(HandJoint.Index.RING_INTERMEDIATE),
        ringDistal = p(HandJoint.Index.RING_DISTAL),
        ringTip = p(HandJoint.Index.RING_TIP),
        littleProximal = p(HandJoint.Index.LITTLE_PROXIMAL),
        littleIntermediate = p(HandJoint.Index.LITTLE_INTERMEDIATE),
        littleDistal = p(HandJoint.Index.LITTLE_DISTAL),
        littleTip = p(HandJoint.Index.LITTLE_TIP),
    )
}
