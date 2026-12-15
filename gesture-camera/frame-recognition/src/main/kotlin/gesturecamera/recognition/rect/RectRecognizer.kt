package gesturecamera.recognition.rect

import gesturecamera.recognition.FrameRecognizer
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.Vec3
import gesturecamera.recognition.ViewBasis
import gesturecamera.recognition.hand.HandClearance
import gesturecamera.recognition.hand.HandClearanceConfig
import gesturecamera.recognition.hand.P2
import kotlin.math.abs
import kotlin.math.acos
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.sin

/**
 * Every tunable number of the two-hand L rectangle, in one place, so it can be tuned on the
 * headset without touching the algorithm.
 *
 * Thresholds use hysteresis: [enter] must be met to start recognising, while the looser [exit]
 * values keep an already-recognised gesture alive (prevents flicker, 3.3).
 */
data class RectRecognizerConfig(
    val enter: Thresholds = Thresholds.ENTER,
    val exit: Thresholds = Thresholds.EXIT,
    /**
     * Long side / short side of the rectangle (the user's aspect setting, R-338; 1.5 = 3:2). The
     * hands only choose landscape or portrait and where the rectangle sits.
     */
    val aspect: Float = 1.5f,
    /**
     * Landscape ↔ portrait hysteresis: an existing orientation is kept until the free area is this
     * much longer the other way (prevents flipping when the hands frame a near-square area).
     */
    val orientationHysteresis: Float = 1.12f,
    /** Hand model the rectangle must stay clear of (fingers as capsules, palms, forearms; R-339). */
    val clearance: HandClearanceConfig = HandClearanceConfig.DEFAULT,
    /**
     * true = the rectangle stays centred in the opening and shrinks about its centre (the first
     * R-339 rule); false = it may slide inside the opening to the placement that keeps it largest
     * (a slanted finger or a knuckle on one side then costs a shift, not a shrink).
     */
    val centred: Boolean = false,
    val tilt: TiltPolicy = TiltPolicy(),
    /**
     * Weight of the thumbs when estimating the frame's rotation (index fingers weigh 1). Thumbs
     * are less reliable: the measured thumb axis is often 20–30° off what the user perceives.
     */
    val thumbTiltWeight: Float = 0.4f,
) {
    data class Thresholds(
        /** Allowed thumb/index angle range in degrees (3D). */
        val minAngleDeg: Float,
        val maxAngleDeg: Float,
        /** Finger straightness: chord length / sum of segment lengths (1 = perfectly straight). */
        val minStraightness: Float,
        /** Minimum long side / short side in meters, either orientation (limits tiny crops). */
        val minLongSide: Float,
        val minShortSide: Float,
        /** Allowed distance from the eye to the frame, meters. */
        val minDistance: Float,
        val maxDistance: Float,
    ) {
        companion object {
            // Angles from desktop-sim recordings (2026-12-12): one user's left-hand L measured
            // 48–71°, right hand 77–107°, so the range is wide and asymmetric hands are normal.
            val ENTER = Thresholds(50f, 125f, 0.90f, 0.08f, 0.04f, 0.20f, 0.70f)
            val EXIT = Thresholds(40f, 140f, 0.85f, 0.06f, 0.03f, 0.15f, 0.80f)
        }
    }

    /**
     * When does the frame tilt with the hands, and when does it stay level? Hand-measured finger
     * angles wobble by ±10–20°, so a frame the user means to be level must not come out crooked
     * (user feedback 2026-12-12, R-306). Level is relative to gravity, not the head.
     */
    data class TiltPolicy(
        /** False = always level (a "lock level" setting). */
        val allowTilt: Boolean = true,
        /** From a level frame, each hand must tilt beyond this (same direction) before the frame tilts. */
        val tiltStartDeg: Float = 15f,
        /** Once tilted, the frame snaps back to level below this. */
        val levelReturnDeg: Float = 10f,
    )

    companion object {
        val DEFAULT = RectRecognizerConfig()
    }
}

/** One hand recognised as an "L": the web point plus the two finger directions (3D). */
data class LShape(val corner: Vec3, val thumbDir: Vec3, val indexDir: Vec3)

/**
 * The opening two L hands enclose, in the viewer's image (see [RectRecognizer.opening]): the box
 * between the four finger edges minus the finger radii ([freeW] × [freeH], centred on [center],
 * axes [ex] / [ey] rotated [rotDeg]), and the largest rectangle of the configured aspect that fits
 * it ([w] × [h]: the theoretical maximum frame before the knuckles, palms and slanted fingers are
 * taken into account). Image units (tan of the angle); multiply by [depth] for meters.
 */
class RectOpening(
    val view: ViewBasis,
    val center: P2,
    val rotDeg: Float,
    val ex: P2,
    val ey: P2,
    val freeW: Float,
    val freeH: Float,
    val w: Float,
    val h: Float,
    val depth: Float,
) {
    /** The opening box as a polygon (image units). */
    fun box(grow: Float = 1f): List<P2> = HandClearance.outline(ShapeKind.RECT, center, freeW * grow, freeH * grow, rotDeg)
}

/**
 * Two-hand L ("diagonal corners") → standard rectangle, defined in the **viewer's image** the
 * way a photographer reads this gesture:
 * 1. **Each finger is one edge.** The four fingers give the four edges; an edge's position is the
 *    average of that finger's visible joints, so a foreshortened or slightly bent finger cannot
 *    throw a corner far away (R-305).
 * 2. **Rotation** is the weighted average of the finger directions (modulo 90°), then the
 *    [RectRecognizerConfig.TiltPolicy] decides whether to keep it or snap to level.
 * 3. **Inside the hands** (R-339): the free area between the four finger edges, minus the finger
 *    radius on each side ([opening]), decides landscape or portrait; the rectangle of the
 *    configured [RectRecognizerConfig.aspect] (R-338) is the largest one that fits that area.
 *    It then takes the placement inside the opening where it stays largest while no part of
 *    either hand model (finger capsules, palm, forearm, see [HandClearance]) touches it
 *    ([HandClearance.bestPlacement]; centred when there is slack), so a curled fingertip or a
 *    slanted finger cannot poke into the photo but costs as little size as possible.
 * 4. It is placed at the hands' average depth on a plane perpendicular to the view direction, so
 *    it projects to an exact rectangle (never a trapezoid, R-303).
 */
class RectRecognizer(val config: RectRecognizerConfig = RectRecognizerConfig.DEFAULT) :
    FrameRecognizer {

    /** Recognises a single hand's L shape, or returns null. */
    fun recognizeL(hand: HandJoints, t: RectRecognizerConfig.Thresholds): LShape? {
        val thumbDir = (hand.thumbTip - hand.thumbProximal).normalized()
        val indexDir = (hand.indexTip - hand.indexProximal).normalized()
        if (thumbDir == Vec3.ZERO || indexDir == Vec3.ZERO) return null
        if (straightness(hand.thumbProximal, hand.thumbDistal, hand.thumbTip) < t.minStraightness) return null
        if (straightness(hand.indexProximal, hand.indexIntermediate, hand.indexTip) < t.minStraightness) {
            return null
        }
        val angle = Math.toDegrees(acos((thumbDir dot indexDir).coerceIn(-1f, 1f)).toDouble())
        if (angle < t.minAngleDeg || angle > t.maxAngleDeg) return null
        return LShape((hand.thumbProximal + hand.indexProximal) / 2f, thumbDir, indexDir)
    }

    override fun recognize(
        left: HandJoints?,
        right: HandJoints?,
        head: HeadPose,
        previous: ShapeFrame?,
    ): ShapeFrame? {
        val t = if (previous != null) config.exit else config.enter
        val o = opening(left, right, head, previous) ?: return null
        val obstacles = HandClearance.obstacles(o.view, listOfNotNull(left, right), config.clearance)
        val placed =
            if (config.centred) {
                HandClearance.Placement2(o.center, HandClearance.maxScaleAbout(ShapeKind.RECT, o.center, o.w, o.h, o.rotDeg, o.center, obstacles))
            } else {
                // Slide within the opening: up to the slack of each side, at least a quarter of it.
                val rx = maxOf((o.freeW - o.w) / 2f, 0.25f * o.freeW)
                val ry = maxOf((o.freeH - o.h) / 2f, 0.25f * o.freeH)
                HandClearance.bestPlacement(ShapeKind.RECT, o.center, o.w, o.h, o.rotDeg, o.ex, rx, o.ey, ry, obstacles, container = o.box(1.002f))
            }
        val s = placed.scale
        val width = o.w * s * o.depth
        val height = o.h * s * o.depth
        if (maxOf(width, height) < t.minLongSide || minOf(width, height) < t.minShortSide) return null
        val view = o.view
        val c = placed.center
        return ShapeFrame(
            center = view.unproject(c.u, c.v, o.depth),
            right = view.right * o.ex.u + view.up * o.ex.v,
            up = view.right * o.ey.u + view.up * o.ey.v,
            normal = view.forward * -1f,
            width = width,
            height = height,
            tiltDeg = o.rotDeg,
        )
    }

    /**
     * The opening the two L hands enclose (see [RectOpening]), or null when they do not form the
     * gesture. [previous] selects the exit thresholds and keeps the tilt / orientation hysteresis.
     */
    fun opening(left: HandJoints?, right: HandJoints?, head: HeadPose, previous: ShapeFrame?): RectOpening? {
        val t = if (previous != null) config.exit else config.enter
        val lHand = left ?: return null
        val rHand = right ?: return null
        if (recognizeL(lHand, t) == null || recognizeL(rHand, t) == null) return null

        val view = ViewBasis.of(head) ?: return null
        val a = hand(view, lHand) ?: return null
        val b = hand(view, rHand) ?: return null

        val theta = Math.toRadians(chooseTilt(a, b, previous).toDouble()).toFloat()
        val ex = floatArrayOf(cos(theta), sin(theta)) // rectangle "right" in the image
        val ey = floatArrayOf(-sin(theta), cos(theta)) // rectangle "up" in the image

        // Per hand: one finger runs along ex (a horizontal edge), the other along ey (vertical).
        val ea = a.edges(ex, ey) ?: return null
        val eb = b.edges(ex, ey) ?: return null

        // Each L must open towards the other hand: its vertical finger points towards the other
        // hand's horizontal edge, its horizontal finger towards the other hand's vertical edge.
        if ((eb.y - ea.y) * ea.vDir <= 0f || (ea.y - eb.y) * eb.vDir <= 0f) return null
        if ((eb.x - ea.x) * ea.hDir <= 0f || (ea.x - eb.x) * eb.hDir <= 0f) return null

        val depth = (a.depth + b.depth) / 2f
        if (depth < t.minDistance || depth > t.maxDistance) return null

        // Free area between the finger edges (image units): the finger axes minus their radii.
        val cl = config.clearance
        val freeW = abs(eb.x - ea.x) - 2f * (maxOf(cl.fingerRadius, cl.thumbRadius) + cl.margin) / depth
        val freeH = abs(eb.y - ea.y) - 2f * (maxOf(cl.fingerRadius, cl.thumbRadius) + cl.margin) / depth
        if (freeW <= 0f || freeH <= 0f) return null
        val wasLandscape = previous?.let { it.width >= it.height }
        val landscape = when (wasLandscape) {
            true -> freeH <= freeW * config.orientationHysteresis
            false -> freeW > freeH * config.orientationHysteresis
            null -> freeW >= freeH
        }
        val k = config.aspect
        // Largest rectangle of the fixed aspect that fits the free area (centred in it).
        val w = if (landscape) minOf(freeW, freeH * k) else minOf(freeW, freeH / k)
        val h = if (landscape) w / k else w * k

        val xc = (ea.x + eb.x) / 2f
        val yc = (ea.y + eb.y) / 2f
        val c = P2(ex[0] * xc + ey[0] * yc, ex[1] * xc + ey[1] * yc)
        val rotDeg = Math.toDegrees(theta.toDouble()).toFloat()
        return RectOpening(view, c, rotDeg, P2(ex[0], ex[1]), P2(ey[0], ey[1]), freeW, freeH, w, h, depth)
    }

    /** Weighted mean finger direction modulo 90° (angle × 4 makes 0/90/180/270° agree), degrees. */
    private fun tiltDeg(vararg hands: HandView): Float {
        var c4 = 0f
        var s4 = 0f
        for (h in hands) {
            for ((f, w) in listOf(h.index to 1f, h.thumb to config.thumbTiltWeight)) {
                val ang = atan2(f.dv, f.du)
                c4 += w * cos(4f * ang)
                s4 += w * sin(4f * ang)
            }
        }
        return Math.toDegrees((atan2(s4, c4) / 4f).toDouble()).toFloat()
    }

    /**
     * Applies the tilt policy (see [RectRecognizerConfig.TiltPolicy]):
     * - From level, the frame tilts only when **both hands** tilt the same way beyond
     *   [RectRecognizerConfig.TiltPolicy.tiltStartDeg]. A deliberate tilt turns both hands; a
     *   sloppy level frame usually has just one hand off (user test 2026-12-12, R-306).
     * - Once tilted, it follows the combined tilt and snaps back to level below
     *   [RectRecognizerConfig.TiltPolicy.levelReturnDeg] (hysteresis).
     */
    private fun chooseTilt(a: HandView, b: HandView, previous: ShapeFrame?): Float {
        val p = config.tilt
        if (!p.allowTilt) return 0f
        val combined = tiltDeg(a, b)
        val wasTilted = previous != null && previous.tiltDeg != 0f
        if (wasTilted) return if (abs(combined) < p.levelReturnDeg) 0f else combined
        val ta = tiltDeg(a)
        val tb = tiltDeg(b)
        val bothTilted = abs(ta) >= p.tiltStartDeg && abs(tb) >= p.tiltStartDeg && ta * tb > 0f
        return if (bothTilted) combined else 0f
    }

    /** A finger in normalised image coordinates. */
    private class Finger(val pts: List<Pair<Float, Float>>, val du: Float, val dv: Float, val len: Float)

    /** One hand's two edges in the rectangle's rotated image axes. */
    private class Edges(val y: Float, val vDir: Float, val x: Float, val hDir: Float)

    private class HandView(val thumb: Finger, val index: Finger, val depth: Float) {
        fun edges(ex: FloatArray, ey: FloatArray): Edges? {
            fun along(f: Finger, e: FloatArray) = (f.du * e[0] + f.dv * e[1]) / f.len
            fun mean(f: Finger, e: FloatArray) =
                f.pts.map { it.first * e[0] + it.second * e[1] }.average().toFloat()
            // Relative test: the finger that is MORE horizontal is the horizontal edge. A fixed
            // "within 45° of horizontal" rule rejected narrow real L shapes (40–50°), where both
            // fingers can fall on the same side of 45°.
            val thumbH = abs(along(thumb, ex)) - abs(along(thumb, ey))
            val indexH = abs(along(index, ex)) - abs(along(index, ey))
            if (abs(thumbH - indexH) < 0.1f) return null // both equally diagonal: ambiguous
            val thumbHorizontal = thumbH > indexH
            val h = if (thumbHorizontal) thumb else index
            val v = if (thumbHorizontal) index else thumb
            return Edges(y = mean(h, ey), vDir = along(v, ey), x = mean(v, ex), hDir = along(h, ex))
        }
    }

    private fun finger(view: ViewBasis, base: Vec3, edgePts: List<Vec3>, tip: Vec3): Finger? {
        val b = view.project(base) ?: return null
        val tp = view.project(tip) ?: return null
        val pts = edgePts.map { p -> view.project(p)?.let { it.first to it.second } ?: return null }
        val du = tp.first - b.first
        val dv = tp.second - b.second
        val len = hypot(du, dv)
        if (len < 1e-6f) return null
        return Finger(pts, du, dv, len)
    }

    private fun hand(view: ViewBasis, h: HandJoints): HandView? {
        // Edge position from the visible part of each finger (the thumb's proximal joint sits
        // inside the palm, so it only sets the direction).
        val thumb = finger(view, h.thumbProximal, listOf(h.thumbDistal, h.thumbTip), h.thumbTip) ?: return null
        val index = finger(view, h.indexProximal, listOf(h.indexIntermediate, h.indexTip), h.indexTip) ?: return null
        val depth = ((view.project(h.thumbProximal)?.third ?: return null) +
            (view.project(h.indexProximal)?.third ?: return null)) / 2f
        return HandView(thumb, index, depth)
    }

    private fun straightness(a: Vec3, b: Vec3, c: Vec3): Float {
        val path = (b - a).length() + (c - b).length()
        return if (path < 1e-6f) 0f else (c - a).length() / path
    }
}
