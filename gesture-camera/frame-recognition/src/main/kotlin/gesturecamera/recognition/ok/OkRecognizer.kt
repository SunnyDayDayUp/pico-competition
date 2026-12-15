package gesturecamera.recognition.ok

import gesturecamera.recognition.FrameRecognizer
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.ViewBasis
import gesturecamera.recognition.hand.HandClearance
import gesturecamera.recognition.hand.HandClearanceConfig
import gesturecamera.recognition.hand.HandFeatures
import gesturecamera.recognition.hand.ImageGeometry
import gesturecamera.recognition.hand.ImageHand
import gesturecamera.recognition.hand.J
import gesturecamera.recognition.hand.P2
import kotlin.math.abs

/**
 * Every tunable number of the one-hand OK circle. [enter] / [exit] give hysteresis (3.3).
 */
data class OkRecognizerConfig(
    val enter: Thresholds = Thresholds.ENTER,
    val exit: Thresholds = Thresholds.EXIT,
    /** Hand model the circle must stay clear of (R-339). */
    val clearance: HandClearanceConfig = HandClearanceConfig.LOOP,
    /** Multiplies the clear radius; 1 = the frame is exactly the hole in the ring. */
    val radiusScale: Float = 1f,
) {
    data class Thresholds(
        /** Thumb tip ↔ index tip distance (3D, same hand) that counts as touching, meters. */
        val maxTouchGap: Float,
        /**
         * Of middle / ring / little, at least this many must be extended (curl and bend at most
         * the two values below). This separates OK from the system pinch, where the other fingers
         * are relaxed or folded (3.3, R-005).
         */
        val minExtendedOthers: Int,
        val extendedMaxCurlDeg: Float,
        val extendedMaxBendDeg: Float,
        /**
         * |thumb-side axis · view direction|: the ring must face the eye (hand turned with the
         * thumb side or little-finger side towards the viewer), otherwise it is seen edge-on.
         */
        val minRingFacing: Float,
        /** Circle fit RMS residual / radius over the ring joints (0 = perfect circle). */
        val maxFitError: Float,
        /** Frame radius after inset, meters. */
        val minRadius: Float,
        val maxRadius: Float,
        /** Eye → hand distance, meters. */
        val minDistance: Float,
        val maxDistance: Float,
    ) {
        companion object {
            val ENTER = Thresholds(0.025f, 3, 50f, 50f, 0.45f, 0.25f, 0.010f, 0.06f, 0.20f, 0.70f)
            val EXIT = Thresholds(0.035f, 2, 65f, 65f, 0.30f, 0.35f, 0.008f, 0.07f, 0.15f, 0.80f)
        }
    }

    companion object {
        val DEFAULT = OkRecognizerConfig()
    }
}

/**
 * One-hand OK → circle: the thumb tip touches the index tip and the ring they enclose is the frame.
 * A least-squares circle is fitted to the ring joints (thumb MCP, IP, tip; index tip, DIP, PIP,
 * MCP) in the viewer's image; the frame is the largest circle inside it that is clear of the hand
 * model (finger capsules, palm, R-339, [HandClearance.largestCircle]) — the hole inside the ring.
 * Placed at the hand's depth facing the viewer. The other three fingers must be extended (avoids the system pinch, R-005). With both
 * hands making an OK, the one nearer the previous frame (or the view centre) wins.
 */
class OkRecognizer(val config: OkRecognizerConfig = OkRecognizerConfig.DEFAULT) : FrameRecognizer {
    /** True when [h]'s hand shape (not yet its placement) is an OK under [t]. */
    fun isOk(h: HandJoints, t: OkRecognizerConfig.Thresholds, view: ViewBasis): Boolean {
        if (!HandFeatures.isComplete(h)) return false
        if (HandFeatures.thumbIndexGap(h) > t.maxTouchGap) return false
        val extended = HandFeatures.countExtended(h, HandFeatures.OTHER_THREE, t.extendedMaxCurlDeg, t.extendedMaxBendDeg)
        if (extended < t.minExtendedOthers) return false
        val radial = (h.indexProximal - h.littleProximal).normalized()
        return abs(radial dot view.forward) >= t.minRingFacing
    }

    override fun recognize(left: HandJoints?, right: HandJoints?, head: HeadPose, previous: ShapeFrame?): ShapeFrame? {
        val t = if (previous != null) config.exit else config.enter
        val view = ViewBasis.of(head) ?: return null
        val candidates = listOfNotNull(left, right).mapNotNull { h ->
            if (!isOk(h, t, view)) return@mapNotNull null
            val f = frameFor(view, h, t, listOfNotNull(left, right)) ?: return@mapNotNull null
            f to (view.project(f.center)?.let { P2(it.first, it.second) } ?: return@mapNotNull null)
        }
        return ImageGeometry.pickClosest(view, candidates, previous)
    }

    private fun frameFor(view: ViewBasis, h: HandJoints, t: OkRecognizerConfig.Thresholds, hands: List<HandJoints>): ShapeFrame? {
        val ih = ImageHand.of(view, h) ?: return null
        val ring = RING.map { ih[it] }
        val depth = RING.map { ih.depths[it] }.average().toFloat()
        if (depth < t.minDistance || depth > t.maxDistance) return null
        val circle = ImageGeometry.fitCircle(ring) ?: return null
        if (circle.rms > t.maxFitError * circle.radius) return null
        val hole = HandClearance.largestCircle(circle.center, circle.radius, HandClearance.obstacles(view, hands, config.clearance))
        val r = hole.radius * config.radiusScale
        if (r * depth < t.minRadius || r * depth > t.maxRadius) return null
        return ImageGeometry.frame(view, hole.center, depth, 2 * r, 2 * r, 0f, ShapeKind.CIRCLE)
    }

    companion object {
        /** The joints around the thumb/index ring, in order. */
        val RING = listOf(J.THUMB_MCP, J.THUMB_IP, J.THUMB_TIP, J.INDEX_TIP, J.INDEX_DIP, J.INDEX_PIP, J.INDEX_MCP)
    }
}
