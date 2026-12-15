package gesturecamera.core.card

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.Vec3
import gesturecamera.recognition.ViewBasis
import kotlin.math.hypot
import kotlin.math.sqrt

/**
 * One hand's pinch (thumb tip ↔ index tip) with hysteresis, see [PinchConfig].
 * The pinch point is the midpoint of the two tips.
 */
class PinchDetector(private val config: PinchConfig = PinchConfig()) {
    var pinched = false
        private set

    /** Pinch point (world) of the current hand, or of the last one within the grace period. */
    var point: Vec3? = null
        private set

    /** Thumb tip (world) of the current hand, null when the hand is not tracked. */
    var thumbTip: Vec3? = null
        private set

    /** True only on the sample where the pinch started / ended. */
    var justPinched = false
        private set
    var justReleased = false
        private set

    /** Last measured pinch distance (meters), for diagnostics. */
    var distance = Float.NaN
        private set

    private var lastSeen = Long.MIN_VALUE

    fun update(hand: HandJoints?, basis: ViewBasis?, nowMillis: Long) {
        val was = pinched
        if (hand == null) {
            thumbTip = null
            if (lastSeen == Long.MIN_VALUE || nowMillis - lastSeen > config.graceMillis) {
                pinched = false
                point = null
            }
        } else {
            lastSeen = nowMillis
            thumbTip = hand.thumbTip
            point = (hand.thumbTip + hand.indexTip) / 2f
            val d = pinchDistance(hand.thumbTip, hand.indexTip, basis)
            distance = d
            pinched = if (pinched) d <= config.exitDistance else d < config.enterDistance
        }
        justPinched = pinched && !was
        justReleased = !pinched && was
    }

    fun reset() {
        pinched = false
        point = null
        thumbTip = null
        justPinched = false
        justReleased = false
        lastSeen = Long.MIN_VALUE
    }

    private fun pinchDistance(a: Vec3, b: Vec3, basis: ViewBasis?): Float {
        val pa = basis?.project(a)
        val pb = basis?.project(b)
        if (pa == null || pb == null) return (a - b).length()
        val depth = (pa.third + pb.third) / 2f
        val lateral = hypot(pa.first - pb.first, pa.second - pb.second) * depth
        val dz = (pa.third - pb.third) * config.depthWeight
        return sqrt(lateral * lateral + dz * dz)
    }
}
