package gesturecamera.core.card

import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.Vec3
import kotlin.math.acos
import kotlin.math.atan
import kotlin.math.tan

/**
 * Full-frame equivalent focal length ↔ card size (项目构想.md 3.1). Focal lengths in mm,
 * distances in meters, angles in radians.
 */
object CardOptics {
    /** Full-frame sensor width; the focal length is always defined by the card's width. */
    const val SENSOR_WIDTH_MM = 36f

    /** Horizontal field of view of a full-frame lens: θ = 2·atan(36 / 2f). */
    fun horizontalFov(focalMm: Float): Float = 2f * atan(SENSOR_WIDTH_MM / (2f * focalMm))

    /** Equivalent focal for a horizontal view angle: f = 36 / (2·tan(θ/2)). */
    fun focalForAngle(thetaRad: Float): Float = SENSOR_WIDTH_MM / (2f * tan(thetaRad / 2f))

    /** Width of a card facing the eye at [depth] that spans the FOV of [focalMm]: 36·d / f. */
    fun widthAt(depth: Float, focalMm: Float): Float = depth * SENSOR_WIDTH_MM / focalMm

    /** Inverse of [widthAt]: focal of a card [width] wide facing the eye at [depth]. */
    fun focalForWidth(depth: Float, width: Float): Float = SENSOR_WIDTH_MM * depth / width

    /**
     * Equivalent focal of a placed card seen from [eye]: θ is the angle between the rays to the
     * midpoints of its left and right edges (the angle its width subtends at the eye).
     */
    fun subtendedFocal(frame: ShapeFrame, eye: Vec3): Float {
        val half = frame.right * (frame.width / 2f)
        val a = (frame.center - half - eye).normalized()
        val b = (frame.center + half - eye).normalized()
        val theta = acos((a dot b).coerceIn(-1f, 1f))
        return if (theta < 1e-6f) Float.POSITIVE_INFINITY else focalForAngle(theta)
    }
}
