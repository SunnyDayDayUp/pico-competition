package gesturecamera.core

import gesturecamera.recognition.FrameRecognizer
import gesturecamera.recognition.FrameRecognizers
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.Vec3
import gesturecamera.recognition.ViewBasis

/** Viewfinder states shared by both modes (see 项目构想.md 3.3 and 3.4). */
enum class FrameState {
    /** Nothing recognised. */
    IDLE,

    /** Gesture recognised; outline shown and the aim progress fills while the frame is held steady. */
    PREVIEW,

    /** Aim progress reached 1; outline turns to the accent colour. */
    LOCKED,
}

/**
 * Tuning for [FrameTracker]. Times are milliseconds.
 *
 * Aim progress (0..1) replaces the old hidden 300 ms centre-only hold (real-headset test
 * 2026-12-14: the frame locked while the user was still resizing it). It fills only while the
 * whole frame — centre, width, height, tilt and kind — is steady ([steadiness]), and the user
 * sees it fill along the outline, so they can adjust for as long as they like.
 */
data class FrameTrackerConfig(
    /** EMA weight of the newest sample (centre/size/axes), so the outline does not jitter. */
    val smoothing: Float = 0.35f,
    /** Tracking dropouts shorter than this keep the current frame (and pause the aim progress). */
    val graceMillis: Long = 120L,
    /** Continuous steadiness needed to fill the aim progress from 0 to 1 (then LOCKED). */
    val aimMillis: Long = 800L,
    /**
     * While the frame is briefly unsteady (rates above the exit thresholds) but has not drifted
     * beyond the drift tolerance, the progress drains at a rate that would empty a full bar in
     * this time. A one- or two-sample tracking glitch then costs only a little progress instead
     * of everything; any real adjustment exceeds the drift tolerance within a fraction of a
     * second and restarts the aim from 0 (see [SteadinessConfig]).
     */
    val aimDrainMillis: Long = 400L,
    /** Longest gap between samples that still counts as fill/drain time (guards against stalls). */
    val maxStepMillis: Long = 150L,
    val steadiness: SteadinessConfig = SteadinessConfig(),
)

/**
 * Smooths the raw per-frame shape and runs the IDLE → PREVIEW → LOCKED state machine.
 *
 * - Smoothing: exponential moving average on centre/size/axes.
 * - Aim: [aimProgress] fills while the whole frame is steady and LOCKED is reached at 1.
 *   Small glitches drain it; drifting beyond tolerance (an adjustment) or changing the shape
 *   kind restarts it from 0. See [FrameTrackerConfig] and [SteadinessConfig].
 * - Dropouts: brief tracking gaps shorter than `graceMillis` keep the current frame.
 */
class FrameTracker(
    private val recognizer: FrameRecognizer = FrameRecognizers.default(),
    private val config: FrameTrackerConfig = FrameTrackerConfig(),
) {
    var state: FrameState = FrameState.IDLE
        private set

    /** Smoothed frame to render, or null when [state] is IDLE. */
    var frame: ShapeFrame? = null
        private set

    /** 0..1; 1 exactly when [state] is LOCKED. */
    var aimProgress: Float = 0f
        private set

    /** Whether the frame passed the steadiness gate on the last recognised sample (for debugging/UI). */
    var steady: Boolean = false
        private set

    /** Time of the last sample in which the gesture was recognised. */
    var lastSeenMillis = 0L
        private set

    private val history = ArrayDeque<Pair<Long, ShapeFrame>>()
    private var anchor: ShapeFrame? = null
    private var lastUpdateMillis: Long? = null

    /** Feeds one tracking sample. Returns true when [state] changed. */
    fun update(
        left: HandJoints?,
        right: HandJoints?,
        head: HeadPose,
        nowMillis: Long,
    ): Boolean {
        val before = state
        val dtMillis = lastUpdateMillis?.let { (nowMillis - it).coerceIn(0L, config.maxStepMillis) } ?: 0L
        lastUpdateMillis = nowMillis
        val raw = recognizer.recognize(left, right, head, previous = frame)

        if (raw == null) {
            // Within the grace period the frame and the progress are simply held.
            if (state != FrameState.IDLE && nowMillis - lastSeenMillis > config.graceMillis) reset()
            return state != before
        }

        lastSeenMillis = nowMillis
        // A different shape is a different gesture: no blending, and the aim restarts.
        val prev = frame
        val sameKind = prev != null && prev.kind == raw.kind
        if (!sameKind) restartAim()
        val smoothed = if (sameKind) blend(prev!!, raw) else raw
        frame = smoothed

        history.addLast(nowMillis to smoothed)
        while (history.isNotEmpty() && nowMillis - history.first().first > config.steadiness.windowMillis) {
            history.removeFirst()
        }

        val basis = ViewBasis.of(head)
        val recent = basis?.let { measure(it, nowMillis) }
        steady = recent != null && recent.passes(if (steady) Gate.EXIT else Gate.ENTER)

        val a = anchor
        val drifted = a != null && basis != null && recent != null && drifted(a, recent.newerMean, basis)
        when {
            drifted -> {
                // Real adjustment: restart, re-anchoring right away if the new pose is already steady.
                aimProgress = 0f
                anchor = if (steady) smoothed else null
            }
            steady -> {
                if (anchor == null) anchor = smoothed
                aimProgress = (aimProgress + dtMillis.toFloat() / config.aimMillis).coerceAtMost(1f)
            }
            else -> {
                aimProgress = (aimProgress - dtMillis.toFloat() / config.aimDrainMillis).coerceAtLeast(0f)
                if (aimProgress == 0f) anchor = null
            }
        }
        state = if (aimProgress >= 1f) FrameState.LOCKED else FrameState.PREVIEW
        return state != before
    }

    /** Restarts the aim (progress 0, no history) while keeping the current frame. */
    fun restartAim() {
        aimProgress = 0f
        anchor = null
        steady = false
        history.clear()
        if (state == FrameState.LOCKED) state = FrameState.PREVIEW
    }

    fun reset() {
        restartAim()
        state = FrameState.IDLE
        frame = null
    }

    private enum class Gate { ENTER, EXIT }

    private inner class Measurement(
        val centerRateDeg: Float,
        val sizeRate: Float,
        val tiltRateDeg: Float,
        val newerMean: ViewPose,
    ) {
        fun passes(gate: Gate): Boolean {
            val s = config.steadiness
            return if (gate == Gate.ENTER) {
                centerRateDeg <= s.centerRateEnterDeg && sizeRate <= s.sizeRateEnter && tiltRateDeg <= s.tiltRateEnterDeg
            } else {
                centerRateDeg <= s.centerRateExitDeg && sizeRate <= s.sizeRateExit && tiltRateDeg <= s.tiltRateExitDeg
            }
        }
    }

    /** Rates from the older-half mean to the newer-half mean of the window; null when too little data. */
    private fun measure(basis: ViewBasis, nowMillis: Long): Measurement? {
        val s = config.steadiness
        if (history.size < s.minSamples) return null
        val first = history.first().first
        if (nowMillis - first < s.windowMillis / 2) return null
        val mid = (first + nowMillis) / 2
        val older = ArrayList<ViewPose>()
        val newer = ArrayList<ViewPose>()
        var tOlder = 0.0
        var tNewer = 0.0
        for ((t, f) in history) {
            val p = ViewPose.of(f, basis, s.sizeFloor) ?: return null
            if (t < mid) {
                older += p
                tOlder += t
            } else {
                newer += p
                tNewer += t
            }
        }
        if (older.isEmpty() || newer.isEmpty()) return null
        val dtSec = ((tNewer / newer.size - tOlder / older.size) / 1000.0).toFloat()
        if (dtSec <= 1e-3f) return null
        val o = ViewPose.mean(older)
        val n = ViewPose.mean(newer)
        val centerRad = Math.toDegrees(kotlin.math.atan(n.centerDistance(o).toDouble())).toFloat()
        return Measurement(
            centerRateDeg = centerRad / dtSec,
            sizeRate = n.sizeDistance(o) / dtSec,
            tiltRateDeg = n.tiltDistance(o) / dtSec,
            newerMean = n,
        )
    }

    private fun drifted(anchor: ShapeFrame, recent: ViewPose, basis: ViewBasis): Boolean {
        val s = config.steadiness
        val a = ViewPose.of(anchor, basis, s.sizeFloor) ?: return true
        return recent.centerDistance(a) > degToImage(s.centerDriftDeg) ||
            recent.sizeDistance(a) > s.sizeDrift ||
            recent.tiltDistance(a) > s.tiltDriftDeg
    }

    private fun blend(prev: ShapeFrame, next: ShapeFrame): ShapeFrame {
        val a = config.smoothing
        val normal = Vec3.lerp(prev.normal, next.normal, a).normalized()
        val up = Vec3.lerp(prev.up, next.up, a).projectOnPlane(normal).normalized()
        return ShapeFrame(
            center = Vec3.lerp(prev.center, next.center, a),
            right = (up cross normal).normalized(),
            up = up,
            normal = normal,
            width = prev.width + (next.width - prev.width) * a,
            height = prev.height + (next.height - prev.height) * a,
            tiltDeg = next.tiltDeg,
            kind = next.kind,
        )
    }
}
