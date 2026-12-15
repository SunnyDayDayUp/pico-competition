package gesturecamera.recognition.hand

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.Vec3
import kotlin.math.acos

/** The four long fingers. */
enum class Finger { INDEX, MIDDLE, RING, LITTLE }

/**
 * Shared anatomical measurements on one hand (3D, world space). Pure functions, no thresholds:
 * every threshold lives in the recognizers' configs.
 *
 * Why 3D here and image space elsewhere: these measure the hand's own shape (bends, curls, a
 * finger touching the thumb of the **same** hand). Joint positions within one hand are
 * consistent on both the headset and the desktop simulator, while the hand's absolute depth is
 * only an estimate on the desktop (±20 cm). Anything that compares positions between hands or
 * defines a frame is done in the viewer's image plane instead (see [ImageHand], R-303).
 */
object HandFeatures {
    /** Knuckle (MCP), PIP, DIP and tip of [f]. */
    fun chain(h: HandJoints, f: Finger): List<Vec3> =
        when (f) {
            Finger.INDEX -> listOf(h.indexProximal, h.indexIntermediate, h.indexDistal, h.indexTip)
            Finger.MIDDLE -> listOf(h.middleProximal, h.middleIntermediate, h.middleDistal, h.middleTip)
            Finger.RING -> listOf(h.ringProximal, h.ringIntermediate, h.ringDistal, h.ringTip)
            Finger.LITTLE -> listOf(h.littleProximal, h.littleIntermediate, h.littleDistal, h.littleTip)
        }

    /** Thumb MCP, IP and tip (the metacarpal base sits inside the palm and is left out). */
    fun thumbChain(h: HandJoints): List<Vec3> = listOf(h.thumbProximal, h.thumbDistal, h.thumbTip)

    /**
     * True when the hand carries real data for every joint. Legacy 6-joint recordings fill the
     * extra joints with placeholders ([HandJoints] defaults); recognizers that need them must not
     * run on such hands.
     */
    fun isComplete(h: HandJoints): Boolean =
        h.wrist != h.thumbProximal &&
            h.middleTip != h.indexProximal &&
            h.ringTip != h.indexProximal &&
            h.littleTip != h.indexProximal

    /** Angle between two directions in degrees (0 when either is zero-length). */
    fun angleDeg(a: Vec3, b: Vec3): Float {
        val na = a.normalized()
        val nb = b.normalized()
        if (na == Vec3.ZERO || nb == Vec3.ZERO) return 0f
        return Math.toDegrees(acos((na dot nb).coerceIn(-1f, 1f)).toDouble()).toFloat()
    }

    /**
     * How curved [f] itself is, degrees: the angle between its proximal segment (knuckle → PIP)
     * and the chord PIP → fingertip. 0 = straight; ≈ (PIP + DIP flexion) × 0.7. Long baselines
     * keep it stable: summing the PIP and DIP joint angles of the short segments roughly triples
     * the effect of tracking noise (a straight finger with ±4 mm joint noise read up to 54°).
     * Ignores how far the whole finger is folded at the knuckle (see [curlDeg] for that).
     */
    fun fingerBendDeg(h: HandJoints, f: Finger): Float {
        val c = chain(h, f)
        return angleDeg(c[1] - c[0], c[3] - c[1])
    }

    /** Chord / path length of a chain (1 = perfectly straight). */
    fun straightness(chain: List<Vec3>): Float {
        var path = 0f
        for (i in 1 until chain.size) path += (chain[i] - chain[i - 1]).length()
        return if (path < 1e-6f) 0f else (chain.last() - chain.first()).length() / path
    }

    /**
     * How far [f] is folded relative to the palm, degrees: the angle between the palm direction
     * (wrist → knuckle) and knuckle → fingertip. ~0–30 for an extended finger, ≥ 90 for a finger
     * folded into a fist.
     */
    fun curlDeg(h: HandJoints, f: Finger): Float {
        val c = chain(h, f)
        return angleDeg(c[0] - h.wrist, c[3] - c[0])
    }

    /** Unit normal of the palm plane (sign depends on handedness; compare with absolute values). */
    fun palmNormal(h: HandJoints): Vec3 =
        ((h.indexProximal - h.wrist) cross (h.littleProximal - h.wrist)).normalized()

    /**
     * Cosine between the thumb's direction (MCP → tip) and the palm's thumb-side direction
     * (little knuckle → index knuckle). ≈ 1 when the thumb sticks out sideways (an L), negative
     * when it is tucked across the palm (pointing, fist).
     */
    fun thumbOutward(h: HandJoints): Float {
        val side = (h.indexProximal - h.littleProximal).normalized()
        val thumb = (h.thumbTip - h.thumbProximal).normalized()
        return side dot thumb
    }

    /** Distance between the thumb tip and the index tip, meters (3D, same hand). */
    fun thumbIndexGap(h: HandJoints): Float = (h.thumbTip - h.indexTip).length()

    /** Fingers among [fingers] that are extended: curl ≤ [maxCurlDeg] and [fingerBendDeg] ≤ [maxBendDeg]. */
    fun countExtended(h: HandJoints, fingers: List<Finger>, maxCurlDeg: Float, maxBendDeg: Float): Int =
        fingers.count { curlDeg(h, it) <= maxCurlDeg && fingerBendDeg(h, it) <= maxBendDeg }

    /** Fingers among [fingers] whose curl is at least [minCurlDeg]. */
    fun countCurled(h: HandJoints, fingers: List<Finger>, minCurlDeg: Float): Int =
        fingers.count { curlDeg(h, it) >= minCurlDeg }

    val OTHER_THREE = listOf(Finger.MIDDLE, Finger.RING, Finger.LITTLE)
    val ALL_FOUR = Finger.values().toList()
}
