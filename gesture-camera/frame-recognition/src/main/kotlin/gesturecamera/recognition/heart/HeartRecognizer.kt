package gesturecamera.recognition.heart

import gesturecamera.recognition.FrameRecognizer
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.ShapeOutlines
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

/** Every tunable number of the two-hand heart. [enter] / [exit] give hysteresis. */
data class HeartConfig(
    /**
     * Bonus gesture (R-002): two contacts between the hands are where hand tracking is most
     * likely to fail. Switch off here if it misfires on the headset.
     */
    val enabled: Boolean = true,
    val enter: Thresholds = Thresholds.ENTER,
    val exit: Thresholds = Thresholds.EXIT,
    /** Hand model the heart must stay clear of (R-339). */
    val clearance: HandClearanceConfig = HandClearanceConfig.LOOP,
    /** Smallest heart width (after clearing the hands) that is still a frame, meters. */
    val minFrameWidth: Float = 0.03f,
    /** Tilt of the heart's axis: level unless clearly tilted (R-306). */
    val tilt: RectRecognizerConfig.TiltPolicy = RectRecognizerConfig.TiltPolicy(),
) {
    data class Thresholds(
        /**
         * Fingertips touch when their image distance in meters (at the hands' depth) is at most
         * this. Top: closest pair among the index and middle tips; bottom: the thumb tips.
         */
        val maxTouchGap: Float,
        /** Index curvature ([HandFeatures.fingerBendDeg]), degrees: the fingers are hooked to form the lobes. */
        val minIndexBendDeg: Float,
        /** cos between each thumb (MCP → tip) and the heart's downward axis: thumbs point down. */
        val minThumbDownCos: Float,
        /**
         * The lobes (index / middle PIP and DIP joints) must rise above the top contact by this
         * fraction of the dip → bottom height: that "dip" is what makes it a heart, not a C.
         */
        val minDipDepth: Float,
        /** Bottom → dip axis may deviate from vertical by at most this, degrees. */
        val maxAxisTiltDeg: Float,
        /** Minimum dip → bottom height, meters. */
        val minHeight: Float,
        /** Eye → hands distance, meters. */
        val minDistance: Float,
        val maxDistance: Float,
    ) {
        companion object {
            // Headset data 2026-12-14: a real heart bends the index only ~60° (p10 35°) and the thumbs
            // meet roughly horizontally (cos to "down" ≈ 0). The dip check is what separates it
            // from the triangle, so bend and thumb direction are only loose sanity checks now.
            // Dip depth 0.10 / 0.05 → 0.07 / 0.03 (2026-12-15): framing from the camera (≈ left eye)
            // instead of the head centre sees the same heart's dip shallower (0.05–0.07 instead of
            // 0.10–0.12 on the 2026-12-14 recording); a triangle's straight index tips are the top
            // of the loop (dip ≤ 0), so a small positive dip still separates them.
            val ENTER = Thresholds(0.035f, 35f, -0.35f, 0.07f, 40f, 0.05f, 0.20f, 0.70f)
            val EXIT = Thresholds(0.050f, 25f, -0.55f, 0.03f, 50f, 0.04f, 0.15f, 0.80f)
        }
    }

    companion object {
        val DEFAULT = HeartConfig()
    }
}

/**
 * Two-hand heart (references/heart-gesture.png) → standard HEART outline, placed by
 * "top dip + bottom point + widest extent" (项目构想.md 3.1), in the viewer's image:
 * - dip = between the touching index (or middle) fingertips, bottom = between the thumb tips;
 *   the bottom → dip axis sets the orientation (level unless clearly tilted);
 * - the standard outline (its own aspect) starts as wide as the widest extent of the loop joints,
 *   bottom point at the thumbs; it is then slid (along the axis and sideways) and shrunk until it is the largest
 *   heart clear of both hand models (finger capsules, palms, forearms; R-339) — the heart inside
 *   the hands, not one drawn over them;
 * - placed at the hands' depth facing the viewer.
 * Must have hooked index fingers, thumbs pointing down and lobes rising above the dip, which keeps
 * it apart from the triangle (straight fingers) and the two-hand C (no dip, thumbs not down).
 */
class HeartRecognizer(val config: HeartConfig = HeartConfig.DEFAULT) : FrameRecognizer {
    override fun recognize(left: HandJoints?, right: HandJoints?, head: HeadPose, previous: ShapeFrame?): ShapeFrame? {
        if (!config.enabled) return null
        val t = if (previous != null) config.exit else config.enter
        val l = left ?: return null
        val r = right ?: return null
        for (h in listOf(l, r)) {
            if (!HandFeatures.isComplete(h)) return null
            if (HandFeatures.fingerBendDeg(h, Finger.INDEX) < t.minIndexBendDeg) return null
        }
        val view = ViewBasis.of(head) ?: return null
        val a = ImageHand.of(view, l) ?: return null
        val b = ImageHand.of(view, r) ?: return null
        val depth = (a.depth + b.depth) / 2f
        if (depth < t.minDistance || depth > t.maxDistance) return null
        val touch = t.maxTouchGap / depth

        // Top contact: the closest index/middle fingertip pair.
        var best = Float.MAX_VALUE
        var dip = P2.ZERO
        for (i in TOP_TIPS) for (j in TOP_TIPS) {
            val d = (a[i] - b[j]).length()
            if (d < best) {
                best = d
                dip = (a[i] + b[j]) / 2f
            }
        }
        if (best > touch) return null
        if ((a[J.THUMB_TIP] - b[J.THUMB_TIP]).length() > touch) return null
        val bottom = (a[J.THUMB_TIP] + b[J.THUMB_TIP]) / 2f

        val axis = dip - bottom
        val dev = ImageGeometry.wrapDeg(ImageGeometry.angleDeg(axis) - 90f)
        if (abs(dev) > t.maxAxisTiltDeg) return null
        val tilt = ImageGeometry.applyTilt(config.tilt, dev, previous)
        val rr = Math.toRadians(tilt.toDouble())
        val eRight = P2(cos(rr).toFloat(), sin(rr).toFloat())
        val eUp = P2(-sin(rr).toFloat(), cos(rr).toFloat())

        val height = axis dot eUp
        if (height * depth < t.minHeight) return null
        for (h in listOf(a, b)) {
            if (((h[J.THUMB_TIP] - h[J.THUMB_MCP]).normalized() dot eUp) > -t.minThumbDownCos) return null
        }
        val lobeTop = listOf(a, b).maxOf { h -> LOBE.maxOf { (h[it] - bottom) dot eUp } }
        if (lobeTop - height < t.minDipDepth * height) return null

        // One hand on each side; widest extent of each side's loop joints.
        val sa = (a.palm - bottom) dot eRight
        val sb = (b.palm - bottom) dot eRight
        if (sa * sb >= 0f) return null
        fun extent(h: ImageHand) = (LOOP.map { h[it] } + h.web).maxOf { abs((it - bottom) dot eRight) }
        val width = extent(a) + extent(b)

        // Size from the width only, with the standard outline's aspect, bottom point at the thumbs.
        // Deriving the height from dip → bottom (old) gave a squashed heart (12 × 5.5 cm on the
        // headset) whose height jittered ±10% with the fingertip contacts, so it never held
        // steady long enough to lock (device test 2026-12-14).
        val boxHeight = width / ShapeOutlines.aspect(ShapeKind.HEART)
        val c0 = bottom + eUp * (boxHeight / 2f)
        val obstacles = HandClearance.obstacles(view, listOf(l, r), config.clearance)
        val fit = HandClearance.bestIn(
            ShapeKind.HEART, c0, width, boxHeight, tilt, eUp, -0.5f * boxHeight, 0.5f * boxHeight,
            eRight, -0.25f * width, 0.25f * width, obstacles, container = HandClearance.loop(a, b),
        )
        if (width * fit.scale * depth < config.minFrameWidth) return null
        return ImageGeometry.frame(view, fit.center, depth, width * fit.scale, boxHeight * fit.scale, tilt, ShapeKind.HEART)
    }

    companion object {
        private val TOP_TIPS = listOf(J.INDEX_TIP, J.MIDDLE_TIP)
        private val LOBE = listOf(J.INDEX_PIP, J.INDEX_DIP, J.MIDDLE_PIP, J.MIDDLE_DIP)
        private val LOOP = listOf(J.THUMB_MCP, J.THUMB_IP, J.THUMB_TIP, J.INDEX_MCP, J.INDEX_PIP, J.INDEX_DIP, J.INDEX_TIP)

        /** Height of the standard outline's top dip above its bottom point, as a fraction of its height. */
        val DIP_FRACTION: Float by lazy {
            val pts = ShapeOutlines.path(ShapeKind.HEART, 1f, 1f)
            val dipY = pts.filter { abs(it.first) < 0.02f }.maxOf { it.second }
            dipY + 0.5f
        }
    }
}
