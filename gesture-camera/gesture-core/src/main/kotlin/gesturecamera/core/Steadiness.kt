package gesturecamera.core

import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ViewBasis
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.ln
import kotlin.math.max
import kotlin.math.tan

/**
 * When the whole frame counts as "held steady" (aiming), see [FrameTracker].
 *
 * All quantities are measured **as the eye sees the frame**: the centre as a direction from the
 * eye (degrees) and the size as angular size (frame size / depth, relative change). Two reasons:
 * - It is what decides the photo: moving the hands closer to the eye changes the picture even if
 *   the frame keeps its size in meters, and that shows up as an angular size change.
 * - Recognizers define frames in the image plane, so depth estimation noise (±20 cm in the
 *   desktop simulator, docs R-310) cancels out of angular size; it would dominate a size in meters.
 *
 * Every sample in the window is re-projected with the *current* head pose, so a world-fixed
 * frame stays steady when the head turns a little.
 *
 * Rates use the difference between the mean of the older and the newer half of a short window
 * ([windowMillis]); averaging makes them robust to per-sample tracking jitter. Rates have
 * enter/exit hysteresis. On top of the rates, the accumulated drift since aiming started is
 * bounded ([centerDriftDeg], [sizeDrift], [tiltDriftDeg]) so that a slow continuous adjustment
 * (e.g. slowly widening the hands) never locks: it keeps restarting the aim.
 *
 * Reference: at arm's length (≈0.4 m) 1° ≈ 7 mm.
 */
data class SteadinessConfig(
    /**
     * Length of the rate window. The frame must have been seen for at least half of it (and
     * [minSamples] samples) before it can be steady. Long enough for the desktop simulator's
     * 9–15 Hz; PICO hand tracking runs much faster.
     */
    val windowMillis: Long = 300L,
    /** Minimum samples in the window for a rate estimate. */
    val minSamples: Int = 3,
    /** Becomes steady when the centre moves slower than this (°/s; ≈2.8 cm/s at 0.4 m)… */
    val centerRateEnterDeg: Float = 4f,
    /** …and stops being steady above this (°/s). */
    val centerRateExitDeg: Float = 8f,
    /** Becomes steady when width and height change slower than this (relative change per second)… */
    val sizeRateEnter: Float = 0.10f,
    /** …and stops being steady above this. */
    val sizeRateExit: Float = 0.20f,
    /** Becomes steady when the tilt changes slower than this (°/s)… */
    val tiltRateEnterDeg: Float = 6f,
    /** …and stops being steady above this (°/s). */
    val tiltRateExitDeg: Float = 12f,
    /**
     * Angular sizes below this (image-plane units ≈ radians; 0.08 ≈ 3 cm at 0.4 m) are treated as
     * this size when computing relative change, so a tiny frame's few-millimetre jitter does not
     * count as a large relative change.
     */
    val sizeFloor: Float = 0.08f,
    /** Max centre drift since aiming started (°) before the aim restarts. */
    val centerDriftDeg: Float = 2f,
    /** Max relative width/height drift since aiming started before the aim restarts. */
    val sizeDrift: Float = 0.05f,
    /** Max tilt drift since aiming started (°) before the aim restarts. */
    val tiltDriftDeg: Float = 3f,
)

/** A frame as seen by the eye: image-plane centre (u, v), log angular size, tilt. */
internal class ViewPose(val u: Float, val v: Float, val lnW: Float, val lnH: Float, val tilt: Float) {
    /** Centre distance in image-plane units (≈ radians near the view centre). */
    fun centerDistance(o: ViewPose) = hypot(u - o.u, v - o.v)

    /** Largest relative size difference (log ratio) of width or height. */
    fun sizeDistance(o: ViewPose) = max(abs(lnW - o.lnW), abs(lnH - o.lnH))

    fun tiltDistance(o: ViewPose) = abs(tilt - o.tilt)

    companion object {
        fun of(f: ShapeFrame, basis: ViewBasis, sizeFloor: Float): ViewPose? {
            val (u, v, z) = basis.project(f.center) ?: return null
            return ViewPose(
                u, v,
                ln(max(f.width / z, sizeFloor)),
                ln(max(f.height / z, sizeFloor)),
                f.tiltDeg,
            )
        }

        fun mean(poses: List<ViewPose>): ViewPose {
            val n = poses.size.toFloat()
            return ViewPose(
                poses.sumOf { it.u.toDouble() }.toFloat() / n,
                poses.sumOf { it.v.toDouble() }.toFloat() / n,
                poses.sumOf { it.lnW.toDouble() }.toFloat() / n,
                poses.sumOf { it.lnH.toDouble() }.toFloat() / n,
                poses.sumOf { it.tilt.toDouble() }.toFloat() / n,
            )
        }
    }
}

/** Degrees → image-plane units (tangent), for comparing with [ViewPose.centerDistance]. */
internal fun degToImage(deg: Float): Float = tan(Math.toRadians(deg.toDouble())).toFloat()
