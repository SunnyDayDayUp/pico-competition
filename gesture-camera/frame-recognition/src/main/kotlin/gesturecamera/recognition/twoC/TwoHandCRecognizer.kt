package gesturecamera.recognition.twoC

import gesturecamera.recognition.FrameRecognizer
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.ViewBasis
import gesturecamera.recognition.cshape.CHandThresholds
import gesturecamera.recognition.cshape.CShape
import gesturecamera.recognition.hand.HandClearance
import gesturecamera.recognition.hand.HandClearanceConfig
import gesturecamera.recognition.hand.ImageGeometry
import gesturecamera.recognition.hand.ImageHand

/** Every tunable number of the two-hand C (big circle). [enter] / [exit] give hysteresis. */
data class TwoHandCConfig(
    val enter: Thresholds = Thresholds.ENTER,
    val exit: Thresholds = Thresholds.EXIT,
    /** Hand model the circle must stay clear of (R-339). */
    val clearance: HandClearanceConfig = HandClearanceConfig.LOOP,
) {
    data class Thresholds(
        /** Per-hand C test (looser than the one-hand C: each hand is only half of a big circle). */
        val hand: CHandThresholds,
        /** cos of the max angle between a hand's opening (web → between its tips) and the other hand. */
        val minFacingCos: Float,
        /** Circle fit RMS residual / radius over both hands' C joints. */
        val maxFitError: Float,
        /**
         * The same residual in meters. A relative limit alone lets two nearly flat hands far apart
         * "fit" a huge circle; the curved fingers must actually follow it.
         */
        val maxFitErrorMeters: Float,
        /** Frame radius after inset, meters. */
        val minRadius: Float,
        val maxRadius: Float,
        /** Eye → hands distance, meters. */
        val minDistance: Float,
        val maxDistance: Float,
    ) {
        companion object {
            val ENTER = Thresholds(CHandThresholds(0.04f, 0.25f, 20f, 0.45f), 0.5f, 0.15f, 0.010f, 0.035f, 0.25f, 0.20f, 0.70f)
            val EXIT = Thresholds(CHandThresholds(0.03f, 0.28f, 12f, 0.30f), 0.3f, 0.22f, 0.015f, 0.030f, 0.28f, 0.15f, 0.80f)
        }
    }

    companion object {
        val DEFAULT = TwoHandCConfig()
    }
}

/**
 * Two C hands facing each other → one big circle: a least-squares circle through both hands' C
 * joints (web, thumb IP/tip, index PIP/DIP/tip) in the viewer's image, accepted only when the
 * joints really lie on one circle and each hand opens towards the other. Placed at the hands'
 * mean depth facing the viewer. The frame is the largest circle inside the fitted circle that is
 * clear of both hand models (R-339, [HandClearance.largestCircle]; the old frame used the joint
 * circle and covered the fingers).
 *
 * Hands are paired by image position, not by the left/right labels.
 */
class TwoHandCRecognizer(val config: TwoHandCConfig = TwoHandCConfig.DEFAULT) : FrameRecognizer {
    override fun recognize(left: HandJoints?, right: HandJoints?, head: HeadPose, previous: ShapeFrame?): ShapeFrame? {
        val t = if (previous != null) config.exit else config.enter
        val l = left ?: return null
        val r = right ?: return null
        val view = ViewBasis.of(head) ?: return null
        if (!CShape.isCHand(l, t.hand, view) || !CShape.isCHand(r, t.hand, view)) return null
        val a = ImageHand.of(view, l) ?: return null
        val b = ImageHand.of(view, r) ?: return null

        // Each C opens towards the other hand.
        val ab = (b.web - a.web).normalized()
        if ((CShape.opening(a) dot ab) < t.minFacingCos) return null
        if ((CShape.opening(b) dot (ab * -1f)) < t.minFacingCos) return null

        val depth = (CShape.depth(a) + CShape.depth(b)) / 2f
        if (depth < t.minDistance || depth > t.maxDistance) return null
        val c = ImageGeometry.fitCircle(CShape.points(a) + CShape.points(b)) ?: return null
        if (c.rms > t.maxFitError * c.radius || c.rms * depth > t.maxFitErrorMeters) return null
        // The circle lies between the hands, not around one of them.
        if (((a.web - c.center) dot (b.web - c.center)) >= 0f) return null
        val hole = HandClearance.largestCircle(c.center, c.radius, HandClearance.obstacles(view, listOf(l, r), config.clearance))
        val radius = hole.radius
        if (radius * depth < t.minRadius || radius * depth > t.maxRadius) return null
        return ImageGeometry.frame(view, hole.center, depth, 2 * radius, 2 * radius, 0f, ShapeKind.CIRCLE)
    }
}
