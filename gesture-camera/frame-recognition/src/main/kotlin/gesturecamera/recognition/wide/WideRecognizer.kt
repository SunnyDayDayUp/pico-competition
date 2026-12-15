package gesturecamera.recognition.wide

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

/** Every tunable number of the two-open-palms wide frame. [enter] / [exit] give hysteresis. */
data class WideConfig(
    val enter: Thresholds = Thresholds.ENTER,
    val exit: Thresholds = Thresholds.EXIT,
    /** Width / height of the frame (16:9; e.g. 2.0 or 3.0 for a panorama). */
    val aspect: Float = 16f / 9f,
    /** Hand model the frame must stay clear of (R-339). */
    val clearance: HandClearanceConfig = HandClearanceConfig.DEFAULT,
) {
    data class Thresholds(
        /** All four long fingers extended: curl and curvature ([HandFeatures.fingerBendDeg]) at most these, degrees. */
        val maxCurlDeg: Float,
        val maxBendDeg: Float,
        /** |palm normal · view direction|: palms face the eye or face away (not edge-on). */
        val minPalmFacing: Float,
        /** Fingers point up: wrist → middle fingertip within this angle of image-up, degrees. */
        val maxUprightDeg: Float,
        /** Palm centres at a similar height: vertical offset at most this, meters (image space). */
        val maxHeightOffset: Float,
        /** Palm centres side by side: horizontal distance range, meters (image space). */
        val minSeparation: Float,
        val maxSeparation: Float,
        /** Minimum frame width, meters. */
        val minWidth: Float,
        /** Eye → hands distance, meters. */
        val minDistance: Float,
        val maxDistance: Float,
    ) {
        companion object {
            val ENTER = Thresholds(45f, 40f, 0.6f, 35f, 0.06f, 0.10f, 0.60f, 0.08f, 0.20f, 0.70f)
            val EXIT = Thresholds(60f, 55f, 0.45f, 50f, 0.09f, 0.08f, 0.70f, 0.06f, 0.15f, 0.80f)
        }
    }

    companion object {
        val DEFAULT = WideConfig()
    }
}

/**
 * Two open palms side by side → wide level frame (RECT, [WideConfig.aspect] = 16:9).
 *
 * Rule (image space, R-303): the frame lies **between** the hands (R-339; it used to span their
 * outer edges, so both palms were in the photo): the left edge is the innermost (image-rightmost)
 * joint of the left hand, the right edge the innermost joint of the right hand — usually the
 * thumb tips — each moved inwards by the capsule radius. Height = width / aspect, centred
 * vertically on the hands (mean of each hand's wrist–middle-fingertip midpoint); then shrunk
 * about its centre until the hand model is clear (fingers leaning inwards). Always level: tilting
 * two flat palms is not a reliable way to ask for a tilted frame. Placed at the palms' mean depth
 * facing the viewer.
 */
class WideRecognizer(val config: WideConfig = WideConfig.DEFAULT) : FrameRecognizer {
    fun isOpenPalm(h: HandJoints, t: WideConfig.Thresholds, view: ViewBasis): Boolean {
        if (!HandFeatures.isComplete(h)) return false
        if (HandFeatures.countExtended(h, HandFeatures.ALL_FOUR, t.maxCurlDeg, t.maxBendDeg) < 4) return false
        return abs(HandFeatures.palmNormal(h) dot view.forward) >= t.minPalmFacing
    }

    override fun recognize(left: HandJoints?, right: HandJoints?, head: HeadPose, previous: ShapeFrame?): ShapeFrame? {
        val t = if (previous != null) config.exit else config.enter
        val l = left ?: return null
        val r = right ?: return null
        val view = ViewBasis.of(head) ?: return null
        if (!isOpenPalm(l, t, view) || !isOpenPalm(r, t, view)) return null
        var a = ImageHand.of(view, l) ?: return null
        var b = ImageHand.of(view, r) ?: return null
        if (a.palm.u > b.palm.u) a = b.also { b = a } // a = image-left hand
        val depth = (a.depth + b.depth) / 2f
        if (depth < t.minDistance || depth > t.maxDistance) return null

        for (h in listOf(a, b)) {
            val dir = h[J.MIDDLE_TIP] - h[J.WRIST]
            if (abs(ImageGeometry.wrapDeg(ImageGeometry.angleDeg(dir) - 90f)) > t.maxUprightDeg) return null
        }
        if (abs(a.palm.v - b.palm.v) * depth > t.maxHeightOffset) return null
        val sep = (b.palm.u - a.palm.u) * depth
        if (sep < t.minSeparation || sep > t.maxSeparation) return null

        val cl = config.clearance
        val rad = (maxOf(cl.fingerRadius, cl.thumbRadius) + cl.margin) / depth
        val x0 = a.pts.maxOf { it.u } + rad
        val x1 = b.pts.minOf { it.u } - rad
        val w = x1 - x0
        if (w <= 0f) return null
        val h = w / config.aspect
        val cv = listOf(a, b).map { (it[J.WRIST].v + it[J.MIDDLE_TIP].v) / 2f }.average().toFloat()
        val c = P2((x0 + x1) / 2f, cv)
        val s = HandClearance.maxScaleAbout(ShapeKind.RECT, c, w, h, 0f, c, HandClearance.obstacles(view, listOf(l, r), cl))
        if (w * s * depth < t.minWidth) return null
        return ImageGeometry.frame(view, c, depth, w * s, h * s, 0f, ShapeKind.RECT)
    }
}
