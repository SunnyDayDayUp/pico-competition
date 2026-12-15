package com.example.gesturecamera.p9b56714c.camera

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.Path
import android.graphics.PorterDuff
import android.graphics.PorterDuffXfermode
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import androidx.core.content.ContextCompat
import com.example.gesturecamera.p9b56714c.photos.Photo
import com.example.gesturecamera.p9b56714c.photos.PhotoStore
import com.pico.spatial.ml.readback.readbackContentSuspend
import com.pico.spatial.ml.securemr.GlobalTensor
import com.pico.spatial.ml.securemr.Pipeline
import com.pico.spatial.ml.securemr.SpatialMLInstance
import com.pico.spatial.ml.securemr.SpatialMLSession
import com.pico.spatial.ml.securemr.Tensor
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withTimeoutOrNull

private const val TAG = "GestureCam"

/** Tuning for [PhotoCapturer]. Every value that may need device calibration lives here. */
data class PhotoCapturerConfig(
    /**
     * Requested rectified VST size (SpatialMLSession.InitInfo image size = tensor size, so the
     * service does not resize). 3248×2464 is the camera request of the SDK's MnistWild and
     * FaceLandmarker samples; the 6.3 docs call it only the "sample nominal size" and document no
     * larger size (matching sizes avoids a resize; it does not prove the provider's native
     * resolution). Whether a larger request gives more real detail must be tried on the headset
     * (the log prints K and the buffer size).
     */
    val imageWidth: Int = 3248,
    val imageHeight: Int = 2464,
    /** Left rectified camera relative to the head pose; offline-calibrated default, see [CameraExtrinsics]. */
    val extrinsics: CameraExtrinsics = CameraExtrinsics(),
    /** Assumed subject distance for parallax correction (see [CaptureGeometry]); null = literal outline. */
    val sceneDepthM: Float? = 3f,
    /** Photos whose frame lies less than this much inside the camera image are dropped. */
    val minInsideFraction: Float = 0.3f,
    /** Upper bound on output pixels (native resolution is used below it). */
    val maxOutputPixels: Int = 16_000_000,
    /** Keeping the crop clear of the hands as the camera sees them (R-339), see [CaptureClearance]. */
    val clearance: CaptureClearanceConfig = CaptureClearanceConfig(),
    /**
     * Save the full camera frame with the projected outline drawn on it, for alignment checks on
     * the device (files/capture-debug/, newest [debugKeep] kept). Turn off once calibrated.
     */
    val saveDebugFrames: Boolean = true,
    val debugKeep: Int = 10,
    /** How long a capture waits for a camera timestamp newer than the one before its submit. */
    val freshnessTimeoutMs: Long = 250,
    /** Minimum spacing of [PhotoCapturer.prewarm] submissions. */
    val prewarmIntervalMs: Long = 1000,
    val connectTimeoutMs: Long = 10_000,
)

/** Lifecycle of the camera path, for the control panel. */
enum class CapturerState { IDLE, CONNECTING, READY, NO_PERMISSION, FAILED }

/**
 * Real photos from the passthrough (VST) camera through SpatialML **Readback Mode**.
 *
 * Graph (built once in [start], submitted once per photo):
 * `rectifiedVSTAccess(left RGB local, timestamp global, K global) → convertColor(RGB_TO_RGBA) →
 * RGBA global`. A capture submits it, waits until the camera timestamp advances past the value
 * read just before the submit (fresh frame), reads K and the full RGBA frame back into app memory
 * (needs android.permission.CAMERA), then on a background thread projects the frame through the
 * camera pose ([CaptureGeometry]), warps the rotated / perspective rectangle upright at native
 * resolution, applies the shape mask and saves via [PhotoStore.save].
 *
 * Warm-up: connection, session and graph are created in [start] (the expensive, one-time part),
 * and one throw-away run is submitted right away. Nothing runs between photos; [prewarm] submits
 * one cheap run without readback (call it when a frame locks / the countdown starts) so the
 * camera path is active when the shutter fires. A continuous preview loop is deliberately not
 * kept: each run converts a full 8-MP frame (~32 MB) for nothing.
 *
 * Threading: all methods may be called from the main thread and return immediately; SpatialML
 * calls and image work run on [Dispatchers.IO] / [Dispatchers.Default]; captures are serialized.
 * `onDone` is delivered on the main thread (null = no photo; the reason is logged).
 *
 * Emulator: SpatialML has no camera there; [start] fails or captures return null (logged).
 */
class PhotoCapturer(context: Context, val config: PhotoCapturerConfig = PhotoCapturerConfig()) {
    private val appContext = context.applicationContext
    private val main = Handler(Looper.getMainLooper())
    private val lock = Mutex()
    private var scope: CoroutineScope? = null
    private var graph: Graph? = null
    private var lastPrewarm = 0L
    private var permissionHint: Boolean? = null

    private val _state = MutableStateFlow(CapturerState.IDLE)
    val state: StateFlow<CapturerState> = _state.asStateFlow()

    /**
     * Intrinsics of the latest camera readback (warm-up or photo); null before the first one.
     * The Stage uses it to show the hands-free crop ([CaptureGeometry.clearedFrame]) while aiming.
     */
    @Volatile var lastIntrinsics: CameraIntrinsics? = null
        private set

    private val _statusText = MutableStateFlow("")
    /** Chinese one-liner for the UI (empty while everything is fine). */
    val statusText: StateFlow<String> = _statusText.asStateFlow()

    private class Graph(
        val session: SpatialMLSession,
        val pipeline: Pipeline,
        val rgba: GlobalTensor,
        val timestamp: GlobalTensor,
        val cameraMatrix: GlobalTensor,
    ) {
        var lastTask: Pipeline.RunTask? = null
    }

    /** Connects to SpatialML and builds the graph (idempotent). Call when the Stage starts. */
    fun start() {
        if (scope != null) return
        PhotoStore.init(appContext)
        val s = CoroutineScope(SupervisorJob() + Dispatchers.IO)
        scope = s
        s.launch {
            setState(CapturerState.CONNECTING, "")
            try {
                val t0 = SystemClock.elapsedRealtime()
                val g = lock.withLock { connect() }
                Log.i(TAG, "PHOTO SpatialML ready in ${SystemClock.elapsedRealtime() - t0} ms " +
                    "(image ${config.imageWidth}x${config.imageHeight})")
                setState(if (hasCameraPermission()) CapturerState.READY else CapturerState.NO_PERMISSION,
                    if (hasCameraPermission()) "" else CameraPermission.DENIED_TEXT)
                warmUp(g)
            } catch (e: CancellationException) {
                throw e
            } catch (e: Throwable) {
                Log.e(TAG, "PHOTO SpatialML start failed", e)
                setState(CapturerState.FAILED, "相机不可用：${e.message ?: e.javaClass.simpleName}")
            }
        }
    }

    /** Stops all work. SDK handles are cleaner-managed (no public session close in 6.3.4). */
    fun close() {
        scope?.cancel()
        scope = null
        graph = null
        setState(CapturerState.IDLE, "")
    }

    /** Reports the outcome of the runtime CAMERA request (see [CameraPermission]). */
    fun onPermissionResult(granted: Boolean) {
        permissionHint = granted
        Log.i(TAG, "PHOTO camera permission granted=$granted")
        if (!granted) setState(CapturerState.NO_PERMISSION, CameraPermission.DENIED_TEXT)
        else if (graph != null) setState(CapturerState.READY, "")
    }

    /**
     * Submits one run without readback so the camera path is hot when the shutter fires. Cheap to
     * call repeatedly: rate-limited, skipped while a capture runs or before the graph exists.
     */
    fun prewarm() {
        val g = graph ?: return
        val s = scope ?: return
        val now = SystemClock.elapsedRealtime()
        if (now - lastPrewarm < config.prewarmIntervalMs || lock.isLocked) return
        lastPrewarm = now
        s.launch {
            if (!lock.tryLock()) return@launch
            try {
                g.lastTask = g.pipeline.submit(emptyMap(), null, g.lastTask)
            } catch (e: Throwable) {
                if (e is CancellationException) throw e
                Log.w(TAG, "PHOTO prewarm failed: ${e.message}")
            } finally {
                lock.unlock()
            }
        }
    }

    /**
     * Takes a photo of [frame] (world space, frozen at the shutter) as seen from [head] (pose at
     * the shutter; [HeadPose.eye] is the framing viewpoint, the camera's optical centre in gesture
     * mode), masked to [kind]. [hands]: hand joints the crop must stay clear of as the camera sees
     * them (gesture mode: the hands at the shutter, [CaptureGeometry.handsToClear]; empty = no
     * clearance, e.g. card mode). Non-blocking; [onDone] runs on the main thread.
     */
    fun capture(
        frame: ShapeFrame, head: HeadPose, kind: ShapeKind, hands: List<HandJoints> = emptyList(), onDone: (Photo?) -> Unit = {},
    ) {
        val takenAt = System.currentTimeMillis()
        val s = scope
        if (s == null) return finish(onDone, null, "capturer not started")
        if (!hasCameraPermission()) {
            setState(CapturerState.NO_PERMISSION, CameraPermission.DENIED_TEXT)
            return finish(onDone, null, "camera permission not granted")
        }
        s.launch {
            val photo =
                try {
                    shoot(frame, head, kind, hands, takenAt)
                } catch (e: CancellationException) {
                    throw e
                } catch (e: Throwable) {
                    Log.e(TAG, "PHOTO failed kind=$kind", e)
                    null
                }
            main.post { onDone(photo) }
        }
    }

    // --- internals ------------------------------------------------------------------------

    private suspend fun connect(): Graph {
        graph?.let { return it }
        val instance = SpatialMLInstance.create(appContext)
        val ready = withTimeoutOrNull(config.connectTimeoutMs) {
            while (!instance.ready) delay(50)
            true
        }
        check(ready == true) { "SpatialML connection timed out after ${config.connectTimeoutMs} ms" }
        val w = config.imageWidth
        val h = config.imageHeight
        // Disabled container: the app owns all rendering; image size is still the VST contract.
        val session = checkNotNull(
            instance.createSession(
                SpatialMLSession.InitInfo(w, h, 0, 0, 0, SpatialMLSession.ContainerType.DISABLED)
            )
        ) { "SpatialML disconnected before session creation" }
        val rgba = session.newGlobalTensor(
            Tensor.MultiDimensionalInitInfo(Tensor.DataType.Image.R8G8B8A8_U, intArrayOf(h, w))
        )
        val timestamp = session.newGlobalTensor(Tensor.TimeStampInitInfo())
        val cameraMatrix = session.newGlobalTensor(
            Tensor.MultiDimensionalInitInfo(Tensor.DataType.FLOAT32, intArrayOf(3, 3))
        )
        val pipeline = session.newPipeline().apply {
            val rgb = newLocalTensor(
                Tensor.MultiDimensionalInitInfo(Tensor.DataType.Image.R8G8B8_U, intArrayOf(h, w))
            )
            // Left image: the intrinsics returned here describe the left camera (uvTo3DInCameraSpace card).
            rectifiedVSTAccess(null, rgb, timestamp, cameraMatrix)
            // RGB_TO_RGBA writes opaque alpha, so the bytes can go straight into an ARGB_8888 Bitmap.
            convertColor(Pipeline.ColorConversion.RGB_TO_RGBA, rgb, rgba)
        }
        return Graph(session, pipeline, rgba, timestamp, cameraMatrix).also { graph = it }
    }

    /** One throw-away run after start; with permission it also logs K and the first-frame latency. */
    private suspend fun warmUp(g: Graph) {
        lock.withLock {
            val t0 = SystemClock.elapsedRealtime()
            g.lastTask = g.pipeline.submit(emptyMap(), null, g.lastTask)
            if (!hasCameraPermission()) return
            val ts = readTimestamp(g)
            val k = readIntrinsics(g)
            if (k != null) lastIntrinsics = k
            Log.i(TAG, "PHOTO warm-up frame in ${SystemClock.elapsedRealtime() - t0} ms ts=${ts?.contentToString()} K=$k")
        }
    }

    private suspend fun shoot(frame: ShapeFrame, head: HeadPose, kind: ShapeKind, hands: List<HandJoints>, takenAt: Long): Photo? {
        val g = graph ?: run {
            Log.w(TAG, "PHOTO skipped: SpatialML not ready (state=${_state.value})")
            return null
        }
        val t0 = SystemClock.elapsedRealtime()
        var stale = false
        val (k, full) = lock.withLock {
            val before = readTimestamp(g)
            g.lastTask = g.pipeline.submit(emptyMap(), null, g.lastTask)
            // Readback waits for running writers, but the run may not have started yet: wait until
            // the exposure timestamp moves past the one from before the submit.
            if (before != null) {
                val fresh = withTimeoutOrNull(config.freshnessTimeoutMs) {
                    while (readTimestamp(g)?.contentEquals(before) != false) delay(5)
                    true
                }
                stale = fresh != true
            }
            val k = readIntrinsics(g)
            val full = readImage(g)
            k to full
        }
        val tRead = SystemClock.elapsedRealtime()
        if (k == null || full == null) {
            full?.recycle()
            Log.w(TAG, "PHOTO skipped: readback failed (K=$k image=${full != null})")
            return null
        }
        if (stale) Log.w(TAG, "PHOTO camera timestamp did not advance within ${config.freshnessTimeoutMs} ms (same or stale frame)")
        lastIntrinsics = k

        val plan = CaptureGeometry.plan(
            frame, kind, head, k, config.extrinsics, config.sceneDepthM, config.maxOutputPixels, hands, config.clearance,
        )
        if (config.saveDebugFrames) saveDebugFrame(full, plan, takenAt, kind, frame, head, k, hands)
        if (plan == null || plan.insideFraction < config.minInsideFraction) {
            full.recycle()
            Log.w(TAG, "PHOTO skipped: frame outside the camera image (inside=${plan?.insideFraction}) K=$k")
            return null
        }
        val out = warp(full, plan)
        full.recycle()
        val tWarp = SystemClock.elapsedRealtime()
        val photo = PhotoStore.save(out, kind.name, takenAt)
        out.recycle()
        Log.i(
            TAG,
            "PHOTO saved=${photo?.file?.name} kind=$kind out=${plan.outWidth}x${plan.outHeight} " +
                "inside=%.2f depthScale=%.2f read=%dms warp=%dms save=%dms total=%dms quad=%s K=%s".format(
                    plan.insideFraction, plan.depthScale, tRead - t0, tWarp - tRead,
                    SystemClock.elapsedRealtime() - tWarp, SystemClock.elapsedRealtime() - t0,
                    plan.quad.joinToString(" ") { "(%.0f,%.0f)".format(it.first, it.second) }, k,
                ),
        )
        // Separate line so the PHOTO saved line above keeps its format.
        Log.i(TAG, "PHOTO clearance ${photo?.file?.name} kind=$kind ${plan.clearance.describe()}")
        if (plan.clearance.clamped) {
            Log.w(TAG, "PHOTO clearance clamped: hands reach into the crop even at scale ${config.clearance.minScale} (photo kept)")
        }
        return photo
    }

    private suspend fun readTimestamp(g: Graph): IntArray? =
        try {
            g.timestamp.readbackContentSuspend().use { c ->
                val b = c.buffer.duplicate().order(ByteOrder.nativeOrder())
                b.rewind()
                IntArray(b.remaining() / 4) { b.int }
            }
        } catch (e: Throwable) {
            if (e is CancellationException) throw e
            Log.w(TAG, "PHOTO timestamp readback failed: ${e.message}")
            null
        }

    private suspend fun readIntrinsics(g: Graph): CameraIntrinsics? =
        try {
            val m = g.cameraMatrix.readbackContentSuspend().use { c ->
                val b = c.buffer.duplicate().order(ByteOrder.nativeOrder())
                b.rewind()
                require(b.remaining() == 9 * 4) { "K has ${b.remaining()} bytes" }
                FloatArray(9) { b.float }
            }
            CameraIntrinsics.fromMatrix(m, config.imageWidth, config.imageHeight).also {
                if (it == null) Log.w(TAG, "PHOTO implausible K=${m.contentToString()}")
            }
        } catch (e: Throwable) {
            if (e is CancellationException) throw e
            Log.w(TAG, "PHOTO K readback failed: ${e.message}")
            null
        }

    /** Copies the RGBA frame into a Bitmap while the snapshot is open (handles row padding). */
    private suspend fun readImage(g: Graph): Bitmap? {
        val w = config.imageWidth
        val h = config.imageHeight
        return try {
            g.rgba.readbackContentSuspend().use { c ->
                val src = c.buffer.duplicate()
                src.rewind()
                val bytes = src.remaining()
                val bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
                when {
                    bytes == w * h * 4 -> bmp.copyPixelsFromBuffer(src)
                    bytes % h == 0 && bytes / h > w * 4 -> {
                        // Padded rows: repack into a dense buffer.
                        val stride = bytes / h
                        val dense = ByteBuffer.allocateDirect(w * h * 4)
                        val row = ByteArray(w * 4)
                        for (y in 0 until h) {
                            src.position(y * stride)
                            src.get(row)
                            dense.put(row)
                        }
                        dense.rewind()
                        bmp.copyPixelsFromBuffer(dense)
                    }
                    else -> {
                        bmp.recycle()
                        Log.w(TAG, "PHOTO unexpected image size $bytes bytes for ${w}x$h RGBA")
                        return@use null
                    }
                }
                bmp
            }
        } catch (e: Throwable) {
            if (e is CancellationException) throw e
            Log.w(TAG, "PHOTO image readback failed: ${e.message}")
            null
        }
    }

    /**
     * Perspective-warps the frame rectangle upright and applies the shape mask. One resampling
     * pass, bilinear (FILTER_BITMAP_FLAG; Canvas offers nothing better), straight from the camera
     * frame at its native sampling density (no downscale before or after).
     */
    private fun warp(full: Bitmap, plan: CropPlan): Bitmap {
        val out = Bitmap.createBitmap(plan.outWidth, plan.outHeight, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(out)
        val w = plan.outWidth.toFloat()
        val h = plan.outHeight.toFloat()
        val src = plan.quad.flatMap { listOf(it.first, it.second) }.toFloatArray()
        val dst = floatArrayOf(0f, 0f, w, 0f, w, h, 0f, h)
        val m = Matrix()
        check(m.setPolyToPoly(src, 0, dst, 0, 4)) { "degenerate crop quad" }
        canvas.drawBitmap(full, m, Paint(Paint.FILTER_BITMAP_FLAG or Paint.ANTI_ALIAS_FLAG))
        plan.mask?.let { pts ->
            // Like desktop-sim's "destination-in": keep only the inside of the outline.
            val mask = Bitmap.createBitmap(plan.outWidth, plan.outHeight, Bitmap.Config.ALPHA_8)
            Canvas(mask).drawPath(pathOf(pts), Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.BLACK })
            canvas.drawBitmap(mask, 0f, 0f, Paint().apply { xfermode = PorterDuffXfermode(PorterDuff.Mode.DST_IN) })
            mask.recycle()
        }
        return out
    }

    private fun pathOf(pts: List<Pair<Float, Float>>) =
        Path().apply {
            pts.forEachIndexed { i, (x, y) -> if (i == 0) moveTo(x, y) else lineTo(x, y) }
            close()
        }

    /**
     * Full frame (downscaled 2×) as JPEG with: the crop quad (amber) and shape (white), the
     * unshrunk frame before hand clearance (grey), and the hand model as the camera sees it
     * (cyan capsules / palms, with the current extrinsics). The hand overlay is how the camera
     * extrinsics are checked: it must lie on the real hands (`desktop-sim captures` draws the same).
     */
    private fun saveDebugFrame(
        full: Bitmap, plan: CropPlan?, takenAt: Long, kind: ShapeKind,
        frame: ShapeFrame, head: HeadPose, k: CameraIntrinsics, hands: List<HandJoints>,
    ) {
        try {
            val dir = File(appContext.getExternalFilesDir(null), "capture-debug").apply { mkdirs() }
            val small = Bitmap.createScaledBitmap(full, full.width / 2, full.height / 2, true)
            val c = Canvas(small)
            c.scale(0.5f, 0.5f)
            if (hands.isNotEmpty()) {
                CaptureGeometry.handModelPixels(hands, head, k, config.extrinsics)?.let { model ->
                    val fill = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                        style = Paint.Style.STROKE
                        strokeCap = Paint.Cap.ROUND
                        strokeJoin = Paint.Join.ROUND
                        color = Color.argb(90, 0, 220, 255)
                    }
                    for ((a, b, r) in model.capsules) {
                        fill.strokeWidth = 2f * r
                        c.drawLine(a.first, a.second, b.first, b.second, fill)
                    }
                    for ((poly, r) in model.palms) {
                        fill.strokeWidth = 2f * r
                        fill.style = Paint.Style.FILL_AND_STROKE
                        c.drawPath(pathOf(poly), fill)
                        fill.style = Paint.Style.STROKE
                    }
                }
                CaptureGeometry.projectedOutline(frame, head, k, config.extrinsics, config.sceneDepthM)?.let { pts ->
                    c.drawPath(pathOf(pts), Paint(Paint.ANTI_ALIAS_FLAG).apply {
                        style = Paint.Style.STROKE
                        strokeWidth = 4f
                        color = Color.LTGRAY
                    })
                }
            }
            if (plan != null) {
                val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                    style = Paint.Style.STROKE
                    strokeWidth = 6f
                    color = Color.rgb(255, 176, 32)
                }
                c.drawPath(pathOf(plan.quad), paint)
                plan.mask?.let { pts ->
                    // Mask points are in output pixels: map them into the image for the overlay.
                    val m = Matrix()
                    val w = plan.outWidth.toFloat()
                    val h = plan.outHeight.toFloat()
                    m.setPolyToPoly(floatArrayOf(0f, 0f, w, 0f, w, h, 0f, h), 0,
                        plan.quad.flatMap { listOf(it.first, it.second) }.toFloatArray(), 0, 4)
                    val p = pathOf(pts).apply { transform(m) }
                    c.drawPath(p, paint.apply { color = Color.WHITE; strokeWidth = 4f })
                }
            }
            val stamp = SimpleDateFormat("yyyyMMdd-HHmmss-SSS", Locale.US).format(Date(takenAt))
            File(dir, "frame-$stamp-${kind.name}.jpg").outputStream().use {
                small.compress(Bitmap.CompressFormat.JPEG, 85, it)
            }
            small.recycle()
            dir.listFiles { f -> f.name.startsWith("frame-") }
                ?.sortedByDescending { it.name }
                ?.drop(config.debugKeep)
                ?.forEach { it.delete() }
        } catch (e: Throwable) {
            Log.w(TAG, "PHOTO debug frame not saved: ${e.message}")
        }
    }

    private fun hasCameraPermission(): Boolean =
        ContextCompat.checkSelfPermission(appContext, Manifest.permission.CAMERA) ==
            PackageManager.PERMISSION_GRANTED

    private fun finish(onDone: (Photo?) -> Unit, photo: Photo?, reason: String) {
        Log.w(TAG, "PHOTO skipped: $reason")
        main.post { onDone(photo) }
    }

    private fun setState(s: CapturerState, text: String) {
        _state.value = s
        _statusText.value = text
    }

    companion object {
        @Volatile private var shared: PhotoCapturer? = null

        /** Process-wide instance (the capture hook is a top-level function without a context). */
        fun shared(context: Context): PhotoCapturer =
            shared ?: synchronized(this) { shared ?: PhotoCapturer(context).also { shared = it } }

        /** The shared instance if [shared] has been called, else null. */
        fun sharedOrNull(): PhotoCapturer? = shared
    }
}
