package gesturecamera.recognition.oneL

import gesturecamera.recognition.FrameRecognizer
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.ViewBasis
import gesturecamera.recognition.hand.Finger
import gesturecamera.recognition.hand.HandClearance
import gesturecamera.recognition.hand.HandClearanceConfig
import gesturecamera.recognition.hand.HandFeatures
import gesturecamera.recognition.hand.ImageGeometry
import gesturecamera.recognition.hand.ImageHand
import gesturecamera.recognition.hand.J
import gesturecamera.recognition.hand.P2
import gesturecamera.recognition.rect.RectRecognizer
import gesturecamera.recognition.rect.RectRecognizerConfig
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.sin

/**
 * Every tunable number of the one-hand L rectangle. [enter] must be met to start recognising;
 * the looser [exit] keeps an already-recognised gesture alive (hysteresis, 3.3).
 */
data class OneHandLConfig(
    val enter: Thresholds = Thresholds.ENTER,
    val exit: Thresholds = Thresholds.EXIT,
    /** Long side / short side of the rectangle (the user's aspect setting, R-338; 1.5 = 3:2). */
    val aspect: Float = 1.5f,
    /**
     * Landscape ↔ portrait hysteresis: an existing orientation is kept until the other finger
     * reaches this much farther (prevents flipping when both fingers reach about as far).
     */
    val orientationHysteresis: Float = 1.12f,
    /** Hand model the rectangle must stay clear of (R-339). */
    val clearance: HandClearanceConfig = HandClearanceConfig.DEFAULT,
    /** Same tilt policy as the two-hand rectangle (level unless clearly tilted, R-306). */
    val tilt: RectRecognizerConfig.TiltPolicy = RectRecognizerConfig.TiltPolicy(),
    /** Weight of the thumb when estimating the rotation (index weighs 1); the thumb is noisier. */
    val thumbTiltWeight: Float = 0.4f,
    /**
     * When the *other* hand passes the two-hand L's per-hand test with these thresholds, the user
     * is (probably) forming the two-hand L, so the one-hand L stays silent. null disables the veto.
     */
    val otherHandLVeto: RectRecognizerConfig.Thresholds? = RectRecognizerConfig.Thresholds.EXIT,
) {
    data class Thresholds(
        /** Thumb/index angle range (3D), degrees. Real L hands measured 48–107°. */
        val minAngleDeg: Float,
        val maxAngleDeg: Float,
        /** Index curvature ([HandFeatures.fingerBendDeg]), degrees: an L's index is straight (a C's is curved, ≥ 40°). */
        val maxIndexBendDeg: Float,
        /** Thumb chain (MCP, IP, tip) straightness, chord / path. */
        val minThumbStraightness: Float,
        /** A middle/ring/little finger counts as folded at this curl, degrees… */
        val minFoldedCurlDeg: Float,
        /** …and at least this many of the three must be folded (open palm is not an L). */
        val minFoldedFingers: Int,
        /** Thumb must stick out sideways ([HandFeatures.thumbOutward]); a tucked thumb is negative. */
        val minThumbOutward: Float,
        /** |palm normal · view direction|: the L must be shown roughly face-on, not edge-on. */
        val minPlaneFacing: Float,
        /** Rectangle long side, meters; smaller is rejected, larger is clamped to the max. */
        val minLongSide: Float,
        val maxLongSide: Float,
        /** Eye → hand distance, meters (3.3: 20–70 cm). */
        val minDistance: Float,
        val maxDistance: Float,
    ) {
        companion object {
            val ENTER = Thresholds(45f, 130f, 35f, 0.88f, 75f, 3, 0.2f, 0.35f, 0.08f, 0.40f, 0.20f, 0.70f)
            val EXIT = Thresholds(35f, 145f, 50f, 0.82f, 60f, 2, 0.0f, 0.25f, 0.06f, 0.40f, 0.15f, 0.80f)
        }
    }

    companion object {
        val DEFAULT = OneHandLConfig()
    }
}

/**
 * One-hand L → a rectangle of fixed aspect ([OneHandLConfig.aspect], R-338) with one corner in the
 * L (项目构想.md 3.1). Like the two-hand rectangle, everything is computed in the viewer's image
 * (R-303, R-305):
 * 1. rotation = weighted mean finger direction modulo 90°, then the tilt policy snaps it level;
 * 2. the finger closer to the rotated horizontal sets the horizontal edge (mean of its visible
 *    joints, no extrapolation), the other finger the vertical edge; their crossing, moved off both
 *    fingers by their capsule radius, is the inner corner;
 * 3. **size = what the fingers span** (R-339, was 1.5 × the finger length): the rectangle opens
 *    where the fingers point; the finger that reaches farther from the inner corner decides
 *    landscape / portrait and its reach is the long side, the short side follows from the aspect.
 *    The rectangle never extends past the fingertip along a finger, so both hand-bounded sides
 *    stay inside the L;
 * 4. it is shrunk about its far (open) corner until the hand model is clear of it (a curled tip,
 *    the other hand), and sits at the hand's depth on a plane perpendicular to the view direction.
 *
 * Silent when the other hand also forms (or nearly forms) an L: that is the two-hand L being
 * formed, and with the arbiter's previous-gesture priority a one-hand match would block it.
 */
class OneHandLRecognizer(val config: OneHandLConfig = OneHandLConfig.DEFAULT) : FrameRecognizer {
    private val rectL = RectRecognizer()

    /** True when [h] is a one-hand L under [t] (3D shape tests + face-on test). */
    fun isL(h: HandJoints, t: OneHandLConfig.Thresholds, view: ViewBasis): Boolean {
        if (!HandFeatures.isComplete(h)) return false
        val angle = HandFeatures.angleDeg(h.thumbTip - h.thumbProximal, h.indexTip - h.indexProximal)
        if (angle < t.minAngleDeg || angle > t.maxAngleDeg) return false
        if (HandFeatures.fingerBendDeg(h, Finger.INDEX) > t.maxIndexBendDeg) return false
        if (HandFeatures.straightness(HandFeatures.thumbChain(h)) < t.minThumbStraightness) return false
        if (HandFeatures.countCurled(h, HandFeatures.OTHER_THREE, t.minFoldedCurlDeg) < t.minFoldedFingers) return false
        if (HandFeatures.thumbOutward(h) < t.minThumbOutward) return false
        if (abs(HandFeatures.palmNormal(h) dot view.forward) < t.minPlaneFacing) return false
        return true
    }

    override fun recognize(left: HandJoints?, right: HandJoints?, head: HeadPose, previous: ShapeFrame?): ShapeFrame? {
        val t = if (previous != null) config.exit else config.enter
        val view = ViewBasis.of(head) ?: return null
        val candidates = listOf(left to right, right to left).mapNotNull { (h, other) ->
            if (h == null || !isL(h, t, view)) return@mapNotNull null
            val veto = config.otherHandLVeto
            if (other != null && veto != null && rectL.recognizeL(other, veto) != null) return@mapNotNull null
            val f = frameFor(view, h, t, previous, listOfNotNull(left, right)) ?: return@mapNotNull null
            f to (view.project(f.center)?.let { P2(it.first, it.second) } ?: return@mapNotNull null)
        }
        return ImageGeometry.pickClosest(view, candidates, previous)
    }

    private class Finger2(val pts: List<P2>, val dir: P2)

    private fun frameFor(
        view: ViewBasis, h: HandJoints, t: OneHandLConfig.Thresholds, previous: ShapeFrame?, hands: List<HandJoints>,
    ): ShapeFrame? {
        val ih = ImageHand.of(view, h) ?: return null
        val thumb = Finger2(listOf(ih[J.THUMB_IP], ih[J.THUMB_TIP]), (ih[J.THUMB_TIP] - ih[J.THUMB_MCP]).normalized())
        val index = Finger2(
            listOf(ih[J.INDEX_PIP], ih[J.INDEX_DIP], ih[J.INDEX_TIP]),
            (ih[J.INDEX_TIP] - ih[J.INDEX_MCP]).normalized(),
        )
        if (thumb.dir == P2.ZERO || index.dir == P2.ZERO) return null
        val depth = (ih.depths[J.THUMB_MCP] + ih.depths[J.INDEX_MCP]) / 2f
        if (depth < t.minDistance || depth > t.maxDistance) return null

        // Rotation: weighted mean direction modulo 90° (angle × 4 makes 0/90/180/270° agree).
        var c4 = 0f
        var s4 = 0f
        for ((f, w) in listOf(index to 1f, thumb to config.thumbTiltWeight)) {
            val a = atan2(f.dir.v, f.dir.u)
            c4 += w * cos(4f * a)
            s4 += w * sin(4f * a)
        }
        val raw = Math.toDegrees((atan2(s4, c4) / 4f).toDouble()).toFloat()
        val tiltDeg = ImageGeometry.applyTilt(config.tilt, raw, previous)
        val th = Math.toRadians(tiltDeg.toDouble()).toFloat()
        val ex = P2(cos(th), sin(th))
        val ey = P2(-sin(th), cos(th))

        // The finger closer to horizontal is the horizontal edge. Relative, not "closer than 45°":
        // narrow real L shapes (≈ 40–50°) would otherwise put both fingers on the same side.
        fun horizontalness(f: Finger2) = abs(f.dir dot ex) - abs(f.dir dot ey)
        if (horizontalness(thumb) == horizontalness(index)) return null
        val thumbHorizontal = horizontalness(thumb) > horizontalness(index)
        val hf = if (thumbHorizontal) thumb else index
        val vf = if (thumbHorizontal) index else thumb

        val y = hf.pts.map { it dot ey }.average().toFloat() // horizontal edge
        val x = vf.pts.map { it dot ex }.average().toFloat() // vertical edge
        val hDir = if ((hf.dir dot ex) >= 0f) 1f else -1f
        val vDir = if ((vf.dir dot ey) >= 0f) 1f else -1f
        // Inner corner: off each finger by its capsule radius.
        val cl = config.clearance
        fun radius(f: Finger2) = ((if (f === thumb) cl.thumbRadius else cl.fingerRadius) + cl.margin) / depth
        val x0 = x + hDir * radius(vf)
        val y0 = y + vDir * radius(hf)
        // How far each finger reaches from the inner corner (to its tip joint).
        val reachH = hf.pts.maxOf { ((it dot ex) - x0) * hDir }
        val reachV = vf.pts.maxOf { ((it dot ey) - y0) * vDir }
        if (reachH <= 0f || reachV <= 0f) return null

        val wasLandscape = previous?.let { it.width >= it.height }
        val landscape = when (wasLandscape) {
            true -> reachV <= reachH * config.orientationHysteresis
            false -> reachH > reachV * config.orientationHysteresis
            null -> reachH >= reachV
        }
        var long = if (landscape) reachH else reachV
        if (long * depth > t.maxLongSide) long = t.maxLongSide / depth
        val w = if (landscape) long else long / config.aspect
        val hgt = if (landscape) long / config.aspect else long

        // Shrink about the far (open) corner until both hands are clear.
        val far = ex * (x0 + hDir * w) + ey * (y0 + vDir * hgt)
        val c0 = ex * (x0 + hDir * w / 2f) + ey * (y0 + vDir * hgt / 2f)
        val obstacles = HandClearance.obstacles(view, hands, cl)
        val s = HandClearance.maxScaleAbout(ShapeKind.RECT, c0, w, hgt, tiltDeg, far, obstacles)
        if (maxOf(w, hgt) * s * depth < t.minLongSide) return null
        val c = far + (c0 - far) * s
        return ImageGeometry.frame(view, c, depth, w * s, hgt * s, tiltDeg, ShapeKind.RECT)
    }
}
