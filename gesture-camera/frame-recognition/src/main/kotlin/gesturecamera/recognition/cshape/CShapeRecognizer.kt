package gesturecamera.recognition.cshape

import gesturecamera.recognition.FrameRecognizer
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.ViewBasis
import gesturecamera.recognition.hand.Circle
import gesturecamera.recognition.hand.Finger
import gesturecamera.recognition.hand.HandClearance
import gesturecamera.recognition.hand.HandClearanceConfig
import gesturecamera.recognition.hand.HandFeatures
import gesturecamera.recognition.hand.ImageGeometry
import gesturecamera.recognition.hand.ImageHand
import gesturecamera.recognition.hand.J
import gesturecamera.recognition.hand.P2
import kotlin.math.abs

/** Per-hand shape test of a "C" (shared by the one-hand C and the two-hand C). */
data class CHandThresholds(
    /** Thumb tip ↔ index tip distance (3D, same hand), meters: open, but not a whole hand apart. */
    val minGap: Float,
    val maxGap: Float,
    /** Index curvature ([HandFeatures.fingerBendDeg]), degrees: the C's index is curved (an L's is straight, ≤ 35°). */
    val minIndexBendDeg: Float,
    /**
     * |thumb-side axis · view direction|: the C must be seen side-on (thumb or little-finger side
     * towards the eye) so that it looks like a C in the image. Also rejects a relaxed hand seen
     * from the back.
     */
    val minFacing: Float,
)

/** Every tunable number of the one-hand C circle. [enter] / [exit] give hysteresis. */
data class CShapeConfig(
    val enter: Thresholds = Thresholds.ENTER,
    val exit: Thresholds = Thresholds.EXIT,
    /** Hand model the circle must stay clear of (R-339). */
    val clearance: HandClearanceConfig = HandClearanceConfig.LOOP,
    /**
     * When the other hand also passes this C test, the user is (probably) forming the two-hand C
     * or the heart, so the one-hand C stays silent. null disables the veto.
     */
    val otherHandCVeto: CHandThresholds? = Thresholds.EXIT.hand,
) {
    data class Thresholds(
        val hand: CHandThresholds,
        /** Circle fit RMS residual / radius over the C joints (0 = perfect arc). */
        val maxFitError: Float,
        /** Angle the gap between the tips subtends at the circle centre, degrees (C, not a U or L). */
        val maxOpeningDeg: Float,
        /** Frame radius after inset, meters (rejects degenerate, nearly straight "C"s). */
        val minRadius: Float,
        val maxRadius: Float,
        /** Eye → hand distance, meters. */
        val minDistance: Float,
        val maxDistance: Float,
    ) {
        companion object {
            val ENTER = Thresholds(CHandThresholds(0.030f, 0.10f, 40f, 0.45f), 0.15f, 150f, 0.015f, 0.08f, 0.20f, 0.70f)
            val EXIT = Thresholds(CHandThresholds(0.022f, 0.12f, 30f, 0.30f), 0.22f, 170f, 0.012f, 0.10f, 0.15f, 0.80f)
        }
    }

    companion object {
        val DEFAULT = CShapeConfig()
    }
}

/** Shared C geometry. */
object CShape {
    /** True when [h] has the shape of a C under [t] (3D shape + side-on test). */
    fun isCHand(h: HandJoints, t: CHandThresholds, view: ViewBasis): Boolean {
        if (!HandFeatures.isComplete(h)) return false
        val gap = HandFeatures.thumbIndexGap(h)
        if (gap < t.minGap || gap > t.maxGap) return false
        if (HandFeatures.fingerBendDeg(h, Finger.INDEX) < t.minIndexBendDeg) return false
        val radial = (h.indexProximal - h.littleProximal).normalized()
        return abs(radial dot view.forward) >= t.minFacing
    }

    /** The image points along a C: web, thumb IP and tip, index PIP, DIP and tip. */
    fun points(ih: ImageHand): List<P2> =
        listOf(ih.web, ih[J.THUMB_IP], ih[J.THUMB_TIP], ih[J.INDEX_PIP], ih[J.INDEX_DIP], ih[J.INDEX_TIP])

    /** Where the C opens: web → midpoint of the two tips (image, unit). */
    fun opening(ih: ImageHand): P2 = ((ih[J.THUMB_TIP] + ih[J.INDEX_TIP]) / 2f - ih.web).normalized()

    /** Depth of a C (mean of its joints), meters. */
    fun depth(ih: ImageHand): Float =
        listOf(J.THUMB_MCP, J.INDEX_MCP, J.THUMB_IP, J.THUMB_TIP, J.INDEX_PIP, J.INDEX_DIP, J.INDEX_TIP)
            .map { ih.depths[it] }.average().toFloat()
}

/**
 * One-hand C → circle (项目构想.md 3.1: thumb tip, index tip and the web define the circle).
 * The circle is a least-squares fit through those three points plus the thumb IP and index
 * PIP/DIP joints — three points alone follow every tracking wobble. It must be a real C: the fit
 * must be good, the tips' gap must subtend less than [CShapeConfig.Thresholds.maxOpeningDeg] with
 * the web on the far side, and the radius must be plausible. Computed in the viewer's image and
 * placed at the hand's depth facing the viewer. The frame is the largest circle inside the fitted
 * circle that is clear of the hand model (R-339, [HandClearance.largestCircle]), so it fills the
 * inside of the C without covering any finger.
 */
class CShapeRecognizer(val config: CShapeConfig = CShapeConfig.DEFAULT) : FrameRecognizer {
    override fun recognize(left: HandJoints?, right: HandJoints?, head: HeadPose, previous: ShapeFrame?): ShapeFrame? {
        val t = if (previous != null) config.exit else config.enter
        val view = ViewBasis.of(head) ?: return null
        val candidates = listOf(left to right, right to left).mapNotNull { (h, other) ->
            if (h == null || !CShape.isCHand(h, t.hand, view)) return@mapNotNull null
            val veto = config.otherHandCVeto
            if (other != null && veto != null && CShape.isCHand(other, veto, view)) return@mapNotNull null
            val f = frameFor(view, h, t, listOfNotNull(left, right)) ?: return@mapNotNull null
            f to (view.project(f.center)?.let { P2(it.first, it.second) } ?: return@mapNotNull null)
        }
        return ImageGeometry.pickClosest(view, candidates, previous)
    }

    /** The fitted C circle of [ih] (before inset), or null when it is not a convincing C. */
    fun circle(ih: ImageHand, t: CShapeConfig.Thresholds): Circle? {
        val c = ImageGeometry.fitCircle(CShape.points(ih)) ?: return null
        if (c.rms > t.maxFitError * c.radius) return null
        val a = ih[J.THUMB_TIP] - c.center
        val b = ih[J.INDEX_TIP] - c.center
        if (ImageGeometry.angleBetweenDeg(a, b) > t.maxOpeningDeg) return null
        // The web must be on the closed side of the C, opposite the gap.
        if (((ih.web - c.center) dot ((a + b) / 2f)) >= 0f) return null
        return c
    }

    private fun frameFor(view: ViewBasis, h: HandJoints, t: CShapeConfig.Thresholds, hands: List<HandJoints>): ShapeFrame? {
        val ih = ImageHand.of(view, h) ?: return null
        val depth = CShape.depth(ih)
        if (depth < t.minDistance || depth > t.maxDistance) return null
        val c = circle(ih, t) ?: return null
        val hole = HandClearance.largestCircle(c.center, c.radius, HandClearance.obstacles(view, hands, config.clearance))
        val r = hole.radius
        if (r * depth < t.minRadius || r * depth > t.maxRadius) return null
        return ImageGeometry.frame(view, hole.center, depth, 2 * r, 2 * r, 0f, ShapeKind.CIRCLE)
    }
}
