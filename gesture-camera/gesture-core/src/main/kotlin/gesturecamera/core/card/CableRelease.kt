package gesturecamera.core.card

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.Vec3
import kotlin.math.acos

/**
 * Thumb press of a hand that holds the cable-release button (项目构想.md 3.2: 老式相机的快门线 —
 * the button sits in the hand and the thumb presses it). The press is the thumb tip moving onto
 * the radial side of the index finger (proximal or middle phalanx), measured by
 * [thumbSideDistance]. Distances are metres between tracked joint centres.
 *
 * Rule: the detector is *armed* while the thumb is up (side distance ≥ [upDistance], or the thumb
 * is at / beyond the index tip, e.g. still pinching right after the grab). Armed and the side
 * distance ≤ [downDistance] for [holdMillis] → fires once; it re-arms only after the thumb is up
 * again, and at most once per [cooldownMillis]. Between the two distances nothing changes
 * (hysteresis), so a thumb resting lightly against the finger neither fires nor re-arms.
 *
 * Calibration (device-out/recordings/session-20261215-000704.txt, PICO hand tracking, 161 s of
 * card mode; replayed through CardController, which reproduced all 14 logged `CARD press
 * source=thumb` within 3 ms): during the 11 deliberate thumb presses on the hanging button the
 * user's thumb dropped from 3–7 cm to 0.8–1.6 cm against the middle phalanx (projection 0.4–0.6
 * along it); a resting hand lies at 1.7–1.9 cm, a pinch at ≥ 2 cm with the nearest point at the
 * DIP end. With 1.6 / 2.3 cm and 80 ms, run over the whole right-hand stream as if the button were
 * always held, the detector fires in all 11 press episodes and nowhere else (the right hand was
 * pinching / dragging half the time). 1.5 cm missed 2 of 11, 1.4 cm missed 5.
 */
data class ThumbPressConfig(
    /** Thumb counts as pressed when its tip is this close to the index side (metres). */
    val downDistance: Float = 0.016f,
    /** Thumb counts as lifted (re-arms) at this distance or more (metres). */
    val upDistance: Float = 0.023f,
    /** Pressed this long → fires (≈ 7–9 samples at the ~90–110 Hz tracking rate). */
    val holdMillis: Long = 80L,
    /**
     * Along the middle phalanx (0 = PIP, 1 = DIP), a nearest point beyond this means the thumb is
     * at the fingertip (a pinch), not on the side: counts as lifted.
     */
    val maxMiddleParam: Float = 0.85f,
    /** Minimum time between two shots. */
    val cooldownMillis: Long = 600L,
)

/**
 * Grabbing and dropping the cable-release button. Distances in metres.
 *
 * Grab: a pinch that *starts* with its pinch point within [grabRadius] of the hanging button in
 * the view (measured in the button's plane) and between [grabDepthFront] in front of and
 * [grabDepthBehind] behind it. The window reaches far towards the eye because in the recording
 * users pinched 11–14 cm in front of the button, lined up with it in their view (eye-hand style).
 * Drop: the holding hand opens (index and middle fingers straight, thumb away from the index tip)
 * for [openMillis], or is lost for [lostMillis].
 *
 * Open-hand basis (same recording): index / middle PIP angles during pinches are ≤ 158° / 137°
 * (p99), the relaxed hand 80–130°; frames with both ≥ 150° and thumb–index tip ≥ 5 cm never occur
 * while pinching and form 3 episodes of 0.7–2.8 s when the user spread the hand.
 */
data class CableHoldConfig(
    val grabRadius: Float = 0.045f,
    val grabDepthFront: Float = 0.18f,
    val grabDepthBehind: Float = 0.06f,
    /** Index and middle fingers count as straight at this PIP angle or more (180° = straight). */
    val openFingerDeg: Float = 150f,
    /** … and the thumb tip is at least this far from the index tip. */
    val openThumbIndexTip: Float = 0.05f,
    val openMillis: Long = 200L,
    val lostMillis: Long = 700L,
    /** The held button sits this far from the index middle-phalanx axis, towards the thumb side. */
    val gripOffset: Float = 0.016f,
)

/** Where the held button is drawn: [center] and the face direction [normal] (world). */
data class GripPose(val center: Vec3, val normal: Vec3)

/** Hand measurements used by the cable release (pure geometry, PICO joint names). */
object CableHand {
    /**
     * Distance from the thumb tip to the radial side of the index finger: the nearest point on
     * INDEX_PROXIMAL → INDEX_INTERMEDIATE → INDEX_DISTAL (proximal and middle phalanges). Null
     * when that nearest point lies at the fingertip end of the middle phalanx (param >
     * [maxMiddleParam], i.e. the thumb is at the index tip, a pinch).
     */
    fun thumbSideDistance(h: HandJoints, maxMiddleParam: Float): Float? {
        val (dProx, _) = segment(h.thumbTip, h.indexProximal, h.indexIntermediate)
        val (dMid, tMid) = segment(h.thumbTip, h.indexIntermediate, h.indexDistal)
        if (dProx <= dMid) return dProx
        return if (tMid > maxMiddleParam) null else dMid
    }

    /** Angle at [b] between b→a and b→c, degrees (180 = straight). */
    fun angleDeg(a: Vec3, b: Vec3, c: Vec3): Float {
        val u = (a - b).normalized()
        val w = (c - b).normalized()
        return Math.toDegrees(acos((u dot w).coerceIn(-1f, 1f).toDouble())).toFloat()
    }

    fun isOpen(h: HandJoints, c: CableHoldConfig): Boolean =
        angleDeg(h.indexProximal, h.indexIntermediate, h.indexDistal) >= c.openFingerDeg &&
            angleDeg(h.middleProximal, h.middleIntermediate, h.middleDistal) >= c.openFingerDeg &&
            (h.thumbTip - h.indexTip).length() >= c.openThumbIndexTip

    /**
     * The held button: beside the middle of the index middle phalanx, offset towards the thumb
     * side of the hand (little knuckle → index knuckle), facing that way — where the thumb lands.
     */
    fun grip(h: HandJoints, c: CableHoldConfig): GripPose {
        val mid = (h.indexIntermediate + h.indexDistal) / 2f
        val axis = (h.indexDistal - h.indexIntermediate).normalized()
        var radial = (h.indexProximal - h.littleProximal).projectOnPlane(axis)
        if (radial.length() < 1e-4f) radial = (h.thumbTip - mid).projectOnPlane(axis)
        radial = radial.normalized()
        if (radial == Vec3.ZERO) radial = Vec3.UP
        return GripPose(mid + radial * c.gripOffset, radial)
    }

    /** Distance from [p] to segment a–b and the nearest point's parameter (0 = a, 1 = b). */
    private fun segment(p: Vec3, a: Vec3, b: Vec3): Pair<Float, Float> {
        val ab = b - a
        val len2 = ab dot ab
        if (len2 < 1e-12f) return (p - a).length() to 0f
        val t = ((p - a) dot ab / len2).coerceIn(0f, 1f)
        return (p - (a + ab * t)).length() to t
    }
}

/** State machine of [ThumbPressConfig]; feed it the holding hand every sample. */
class ThumbPress(private val config: ThumbPressConfig = ThumbPressConfig()) {
    data class Result(
        /** Thumb–index side distance (metres), null at the fingertip or without a hand. */
        val sideDistance: Float?,
        /** Button drawn pressed (thumb down, or still down after firing). */
        val pressed: Boolean,
        /** 0..1 plunger travel following the thumb (0 at [ThumbPressConfig.upDistance]). */
        val sink: Float,
        val fired: Boolean,
    )

    private var armed = false
    private var downSince = Long.MIN_VALUE
    private var firedAt = Long.MIN_VALUE

    fun update(hand: HandJoints?, nowMillis: Long): Result {
        if (hand == null) {
            downSince = Long.MIN_VALUE
            return Result(null, pressed = false, sink = 0f, fired = false)
        }
        val d = CableHand.thumbSideDistance(hand, config.maxMiddleParam)
        val side = d ?: Float.POSITIVE_INFINITY
        if (side >= config.upDistance) {
            armed = true
            downSince = Long.MIN_VALUE
        }
        var fired = false
        if (side <= config.downDistance && armed &&
            (firedAt == Long.MIN_VALUE || nowMillis - firedAt >= config.cooldownMillis)
        ) {
            if (downSince == Long.MIN_VALUE) downSince = nowMillis
            if (nowMillis - downSince >= config.holdMillis) {
                fired = true
                armed = false
                firedAt = nowMillis
                downSince = Long.MIN_VALUE
            }
        } else if (side > config.downDistance) {
            downSince = Long.MIN_VALUE
        }
        val sink = ((config.upDistance - side) / (config.upDistance - config.downDistance)).coerceIn(0f, 1f)
        val pressed = fired || downSince != Long.MIN_VALUE || (!armed && side < config.upDistance)
        return Result(d, pressed, if (pressed) 1f else sink, fired)
    }

    fun reset() {
        armed = false
        downSince = Long.MIN_VALUE
        firedAt = Long.MIN_VALUE
    }
}
