package gesturecamera.recognition.triangle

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
import gesturecamera.recognition.rect.RectRecognizerConfig
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.sin

/** Every tunable number of the two-hand triangle / diamond. [enter] / [exit] give hysteresis. */
data class TriangleConfig(
    val enter: Thresholds = Thresholds.ENTER,
    val exit: Thresholds = Thresholds.EXIT,
    /** Hand model the shape must stay clear of (R-339). */
    val clearance: HandClearanceConfig = HandClearanceConfig.LOOP,
    /** A shape that must shrink below this fraction of the finger outline to clear the hands is rejected. */
    val minScale: Float = 0.3f,
    /** Tilt of the apex axis: level (apex straight up or down) unless clearly tilted, R-306. */
    val tilt: RectRecognizerConfig.TiltPolicy = RectRecognizerConfig.TiltPolicy(),
    /**
     * Triangle vs diamond: the angle at the base point between the two thumbs (towards their
     * knuckles), degrees. Collinear thumbs (≈ 180°) make a flat base → TRIANGLE; thumbs meeting
     * in a V → DIAMOND. A triangle becomes a diamond at or below [diamondEnterVeeDeg]; a diamond
     * stays one up to [diamondExitVeeDeg] (hysteresis against flicker between the two).
     */
    val diamondEnterVeeDeg: Float = 135f,
    val diamondExitVeeDeg: Float = 145f,
) {
    data class Thresholds(
        /**
         * Two fingertips "touch" when their image distance, converted to meters at the hands'
         * depth, is at most this. Image space, because between two hands the desktop depth
         * estimates differ by up to ±20 cm.
         */
        val maxTouchGap: Float,
        /** Index curvature ([HandFeatures.fingerBendDeg]), degrees: straight-ish index fingers (a heart's are hooked). */
        val maxIndexBendDeg: Float,
        /** cos between each index fingertip's direction and the apex direction (they point at the apex). */
        val minIndexToApexCos: Float,
        /** Apex axis (base point → apex) may deviate from vertical by at most this, degrees. */
        val maxAxisTiltDeg: Float,
        /** Minimum height (base → apex) and width (web to web), meters. */
        val minHeight: Float,
        val minWidth: Float,
        /** Eye → hands distance, meters. */
        val minDistance: Float,
        val maxDistance: Float,
    ) {
        companion object {
            val ENTER = Thresholds(0.030f, 45f, 0.3f, 40f, 0.05f, 0.05f, 0.20f, 0.70f)
            val EXIT = Thresholds(0.045f, 60f, 0.1f, 50f, 0.04f, 0.04f, 0.15f, 0.80f)
        }
    }

    companion object {
        val DEFAULT = TriangleConfig()
    }
}

/**
 * Two hands, index tips touching and thumb tips touching → TRIANGLE or DIAMOND
 * (项目构想.md 3.1: from the two touching points and the two webs). In the viewer's image:
 * - apex = between the index tips, base point = between the thumb tips; the axis between them
 *   sets the orientation (apex up or down; level unless clearly tilted);
 * - width = twice the mean distance of the two webs from the axis;
 * - TRIANGLE (thumbs collinear): apex at the index tips, flat base through the thumb tips;
 *   DIAMOND (thumbs in a V): top / bottom vertices at the two touching points, side vertices
 *   at the webs' distance;
 * - then slid (along the axis and sideways) and shrunk until it is the largest such shape clear of both hand
 *   models (finger capsules, palms, forearms; R-339), placed at the hands' depth facing the viewer.
 * Reported [ShapeFrame.tiltDeg] is the deviation from level (0 also for an apex-down triangle).
 */
class TriangleRecognizer(val config: TriangleConfig = TriangleConfig.DEFAULT) : FrameRecognizer {
    override fun recognize(left: HandJoints?, right: HandJoints?, head: HeadPose, previous: ShapeFrame?): ShapeFrame? {
        val t = if (previous != null) config.exit else config.enter
        val l = left ?: return null
        val r = right ?: return null
        if (!HandFeatures.isComplete(l) || !HandFeatures.isComplete(r)) return null
        for (h in listOf(l, r)) {
            if (HandFeatures.fingerBendDeg(h, Finger.INDEX) > t.maxIndexBendDeg) return null
        }
        val view = ViewBasis.of(head) ?: return null
        val a = ImageHand.of(view, l) ?: return null
        val b = ImageHand.of(view, r) ?: return null
        val depth = (a.depth + b.depth) / 2f
        if (depth < t.minDistance || depth > t.maxDistance) return null

        val touch = t.maxTouchGap / depth
        if ((a[J.INDEX_TIP] - b[J.INDEX_TIP]).length() > touch) return null
        if ((a[J.THUMB_TIP] - b[J.THUMB_TIP]).length() > touch) return null

        val apex = (a[J.INDEX_TIP] + b[J.INDEX_TIP]) / 2f
        val base = (a[J.THUMB_TIP] + b[J.THUMB_TIP]) / 2f
        val axis = apex - base
        val height = axis.length()
        if (height * depth < t.minHeight) return null

        // Orientation: apex up or down, plus a (policy-snapped) tilt.
        val phi = ImageGeometry.angleDeg(axis)
        val apexUp = phi > 0f
        val dev = ImageGeometry.wrapDeg(phi - if (apexUp) 90f else -90f)
        if (abs(dev) > t.maxAxisTiltDeg) return null
        val tilt = ImageGeometry.applyTilt(config.tilt, dev, previous)
        val rot = (if (apexUp) 0f else 180f) + tilt
        val rr = Math.toRadians(rot.toDouble())
        val eRight = P2(cos(rr).toFloat(), sin(rr).toFloat())
        val eUp = P2(-sin(rr).toFloat(), cos(rr).toFloat())

        // Index fingers point at the apex (a heart's hooked fingertips point down at its dip).
        for (h in listOf(a, b)) {
            if (((h[J.INDEX_TIP] - h[J.INDEX_DIP]).normalized() dot eUp) < t.minIndexToApexCos) return null
        }
        // Webs on opposite sides of the axis set the width.
        val pa = (a.web - base) dot eRight
        val pb = (b.web - base) dot eRight
        if (pa * pb >= 0f) return null
        val width = abs(pa) + abs(pb)
        if (width * depth < t.minWidth) return null

        val vee = ImageGeometry.angleBetweenDeg(a[J.THUMB_MCP] - base, b[J.THUMB_MCP] - base)
        val diamondLimit = if (previous?.kind == ShapeKind.DIAMOND) config.diamondExitVeeDeg else config.diamondEnterVeeDeg
        val kind = if (vee <= diamondLimit) ShapeKind.DIAMOND else ShapeKind.TRIANGLE

        // Finger outline (apex / top at the index tips, base / bottom at the thumb tips), then the
        // largest copy clear of the hands, sliding along the axis and sideways.
        val c0 = base + eUp * (height / 2f)
        val obstacles = HandClearance.obstacles(view, listOf(l, r), config.clearance)
        val best = HandClearance.bestIn(
            kind, c0, width, height, rot, eUp, -0.5f * height, 0.5f * height,
            eRight, -0.25f * width, 0.25f * width, obstacles, container = HandClearance.loop(a, b),
        )
        val k = best.scale
        if (k < config.minScale) return null
        return ImageGeometry.frame(view, best.center, depth, k * width, k * height, rot, kind, tiltDeg = tilt)
    }
}
