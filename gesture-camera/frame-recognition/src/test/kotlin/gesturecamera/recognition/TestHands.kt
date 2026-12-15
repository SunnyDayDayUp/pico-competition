package gesturecamera.recognition

import kotlin.math.cos
import kotlin.math.sin
import kotlin.random.Random

/**
 * Anatomical synthetic hands (all 21 joints) for recognizer tests.
 *
 * Local frame of a **right** hand: wrist at the origin, fingers along +Y, palm facing -Z, thumb on
 * the -X side, meters (adult hand: palm ≈ 9 cm, index ≈ 8.4 cm). A left hand is the mirror
 * image (x → -x). [Placement] maps the local frame into the world (viewer at the origin looking
 * down -Z, hands ≈ 40 cm away, like [HeadPose.ORIGIN]).
 *
 * Fingers are posed by flexion angles at the knuckle (MCP), PIP and DIP, flexing towards the palm;
 * the thumb by the direction of each of its three segments.
 */
object TestHands {
    /** Long finger pose: [spreadDeg] towards the thumb side; flexion angles in degrees. */
    data class FingerPose(val spreadDeg: Float = 0f, val mcp: Float = 0f, val pip: Float = 0f, val dip: Float = 0f)

    /**
     * Thumb pose: per segment (metacarpal, proximal, distal) an angle [Seg.out] away from the
     * fingers' direction towards the thumb side (0 = along the fingers, 90 = straight out
     * sideways, > 90 = pointing back towards the wrist, < 0 = across the palm) and [Seg.palmar]
     * towards the palm side.
     */
    data class Seg(val out: Float, val palmar: Float)

    data class ThumbPose(val meta: Seg, val prox: Seg = meta, val dist: Seg = prox)

    data class HandPose(
        val index: FingerPose,
        val middle: FingerPose,
        val ring: FingerPose,
        val little: FingerPose,
        val thumb: ThumbPose,
    )

    /** Local → world: local x/y/z map to [right]/[up]/[back] (orthonormal), scaled by [scale]. */
    data class Placement(
        val origin: Vec3,
        val right: Vec3 = Vec3(1f, 0f, 0f),
        val up: Vec3 = Vec3.UP,
        val back: Vec3 = Vec3(0f, 0f, 1f),
        val scale: Float = 1f,
    ) {
        fun apply(p: Vec3): Vec3 = origin + (right * p.x + up * p.y + back * p.z) * scale
    }

    // --- anatomy (right hand, local) ----------------------------------------------------------
    private val MCP = mapOf(
        0 to Vec3(-0.024f, 0.090f, 0f), 1 to Vec3(-0.004f, 0.093f, 0f),
        2 to Vec3(0.014f, 0.088f, 0f), 3 to Vec3(0.030f, 0.080f, 0f),
    )
    private val SEG = mapOf(
        0 to floatArrayOf(0.040f, 0.024f, 0.020f), 1 to floatArrayOf(0.044f, 0.028f, 0.021f),
        2 to floatArrayOf(0.041f, 0.027f, 0.021f), 3 to floatArrayOf(0.032f, 0.020f, 0.018f),
    )
    private val THUMB_CMC = Vec3(-0.020f, 0.025f, -0.010f)
    private const val THUMB_META = 0.040f
    private const val THUMB_PROX = 0.032f
    private const val THUMB_DIST = 0.027f
    private val PALM_N = Vec3(0f, 0f, -1f)

    private fun rad(d: Float) = Math.toRadians(d.toDouble()).toFloat()

    private fun fingerDir(spreadDeg: Float, flexDeg: Float): Vec3 {
        val base = Vec3(-sin(rad(spreadDeg)), cos(rad(spreadDeg)), 0f)
        return base * cos(rad(flexDeg)) + PALM_N * sin(rad(flexDeg))
    }

    private fun thumbDir(s: Seg): Vec3 =
        Vec3(-sin(rad(s.out)) * cos(rad(s.palmar)), cos(rad(s.out)) * cos(rad(s.palmar)), -sin(rad(s.palmar)))

    private fun finger(i: Int, p: FingerPose): List<Vec3> {
        val l = SEG.getValue(i)
        val a = MCP.getValue(i)
        val b = a + fingerDir(p.spreadDeg, p.mcp) * l[0]
        val c = b + fingerDir(p.spreadDeg, p.mcp + p.pip) * l[1]
        val d = c + fingerDir(p.spreadDeg, p.mcp + p.pip + p.dip) * l[2]
        return listOf(a, b, c, d)
    }

    /** All 21 local joints (MediaPipe order) of a right hand. */
    fun local(pose: HandPose): List<Vec3> {
        val cmc = THUMB_CMC
        val mcp = cmc + thumbDir(pose.thumb.meta) * THUMB_META
        val ip = mcp + thumbDir(pose.thumb.prox) * THUMB_PROX
        val tip = ip + thumbDir(pose.thumb.dist) * THUMB_DIST
        return listOf(Vec3.ZERO, cmc, mcp, ip, tip) +
            finger(0, pose.index) + finger(1, pose.middle) + finger(2, pose.ring) + finger(3, pose.little)
    }

    /** Builds a world hand from local joints; a left hand mirrors the local x first. */
    fun place(local: List<Vec3>, at: Placement, left: Boolean = false): HandJoints =
        HandJoints.fromMediaPipeOrder(local.map { at.apply(if (left) Vec3(-it.x, it.y, it.z) else it) })

    fun build(pose: HandPose, at: Placement, left: Boolean = false): HandJoints = place(local(pose), at, left)

    // --- standard poses (right-hand local) -----------------------------------------------------
    val EXTENDED_INDEX = FingerPose(spreadDeg = 6f, mcp = 5f, pip = 5f, dip = 3f)
    val EXTENDED_MIDDLE = FingerPose(spreadDeg = 0f, mcp = 5f, pip = 5f, dip = 3f)
    val EXTENDED_RING = FingerPose(spreadDeg = -6f, mcp = 5f, pip = 5f, dip = 3f)
    val EXTENDED_LITTLE = FingerPose(spreadDeg = -12f, mcp = 5f, pip = 5f, dip = 3f)
    val CURLED = FingerPose(mcp = 85f, pip = 100f, dip = 65f)
    val RELAXED_FINGER = FingerPose(mcp = 25f, pip = 35f, dip = 20f)
    val STRAIGHT = FingerPose()

    val THUMB_OPEN = ThumbPose(Seg(35f, 20f), Seg(50f, 5f), Seg(55f, 0f))
    val THUMB_L = ThumbPose(Seg(45f, 15f), Seg(85f, 0f), Seg(85f, 0f))
    val THUMB_TUCKED = ThumbPose(Seg(20f, 45f), Seg(-40f, 60f), Seg(-70f, 40f))
    val THUMB_RELAXED = ThumbPose(Seg(30f, 30f), Seg(25f, 25f), Seg(20f, 20f))

    val OPEN = HandPose(EXTENDED_INDEX, EXTENDED_MIDDLE, EXTENDED_RING, EXTENDED_LITTLE, THUMB_OPEN)
    val FIST = HandPose(CURLED, CURLED, CURLED, CURLED, THUMB_TUCKED)
    val POINTING = HandPose(STRAIGHT, CURLED, CURLED, CURLED, THUMB_TUCKED)
    val RELAXED = HandPose(RELAXED_FINGER, RELAXED_FINGER, RELAXED_FINGER, RELAXED_FINGER, THUMB_RELAXED)

    /** L: index straight, thumb out sideways at [angleDeg] from the index, other fingers folded. */
    fun lPose(angleDeg: Float = 85f) =
        HandPose(STRAIGHT, CURLED, CURLED, CURLED, ThumbPose(Seg(45f, 15f), Seg(angleDeg, 0f), Seg(angleDeg, 0f)))

    /**
     * In-plane thumb segment: [palmarDeg] rotates from "along the fingers" towards the palm side
     * (90 = straight out in front of the palm, > 90 = pointing back down), with a small sideways
     * component so the thumb is not exactly in the fingers' flexion plane.
     */
    private fun inPlane(palmarDeg: Float) = Seg(10f, palmarDeg)

    /** OK: index curled into a ring that the thumb tip touches; the other three extended. */
    val OK = HandPose(
        FingerPose(mcp = 30f, pip = 70f, dip = 50f), EXTENDED_MIDDLE, EXTENDED_RING, EXTENDED_LITTLE,
        ThumbPose(inPlane(50f), inPlane(35f), inPlane(10f)),
    )

    /** Pinch (system click): the same thumb/index ring, other fingers loosely folded. */
    val PINCH = OK.copy(
        middle = FingerPose(mcp = 60f, pip = 70f, dip = 40f),
        ring = FingerPose(spreadDeg = -6f, mcp = 65f, pip = 75f, dip = 40f),
        little = FingerPose(spreadDeg = -12f, mcp = 70f, pip = 75f, dip = 40f),
    )

    /** C: index arched over a thumb that points up towards it, ≈ 4.5 cm apart; others folded. */
    val C = HandPose(
        FingerPose(mcp = 5f, pip = 45f, dip = 55f), CURLED, CURLED, CURLED,
        ThumbPose(inPlane(50f), inPlane(35f), inPlane(20f)),
    )

    /** One half of a two-hand big circle: gently curved index, thumb curving out under it. */
    val BIG_C = HandPose(
        FingerPose(mcp = 20f, pip = 30f, dip = 20f), CURLED, CURLED, CURLED,
        ThumbPose(inPlane(60f), inPlane(90f), inPlane(100f)),
    )

    /** One half of a heart: index hooked over to point down at the dip, thumb pointing down. */
    val HEART_HALF = HandPose(
        FingerPose(mcp = 0f, pip = 90f, dip = 60f),
        FingerPose(mcp = 5f, pip = 95f, dip = 60f),
        FingerPose(spreadDeg = -6f, mcp = 10f, pip = 95f, dip = 60f),
        FingerPose(spreadDeg = -12f, mcp = 15f, pip = 95f, dip = 60f),
        ThumbPose(inPlane(80f), inPlane(120f), inPlane(140f)),
    )

    // --- placements ----------------------------------------------------------------------------
    /** Back of the hand towards the viewer, fingers up. */
    fun facingAway(origin: Vec3, scale: Float = 1f) = Placement(origin, scale = scale)

    /**
     * Thumb side towards the viewer (flexion plane = image plane): OK, C and heart loops are seen
     * face-on. For a right hand the palm faces image-left; for a left hand (mirrored) image-right.
     */
    fun thumbSideToViewer(origin: Vec3, scale: Float = 1f) =
        Placement(origin, right = Vec3(0f, 0f, -1f), up = Vec3.UP, back = Vec3(1f, 0f, 0f), scale = scale)

    /** Palm towards the viewer, fingers up (a right hand's thumb then points image-right). */
    fun palmToViewer(origin: Vec3, scale: Float = 1f) =
        Placement(origin, right = Vec3(-1f, 0f, 0f), up = Vec3.UP, back = Vec3(0f, 0f, -1f), scale = scale)

    // --- whole-hand transforms -----------------------------------------------------------------
    fun HandJoints.map(f: (Vec3) -> Vec3): HandJoints = HandJoints.fromMediaPipeOrder(toMediaPipeOrder().map(f))

    fun HandJoints.translate(d: Vec3) = map { it + d }

    /** Rotates about the view axis (world z through [pivot]) by [deg] counter-clockwise. */
    fun HandJoints.rollZ(deg: Float, pivot: Vec3 = Vec3.ZERO): HandJoints {
        val c = cos(rad(deg))
        val s = sin(rad(deg))
        return map {
            val p = it - pivot
            pivot + Vec3(p.x * c - p.y * s, p.x * s + p.y * c, p.z)
        }
    }

    /** Mirror image about the plane x = [x0] (turns a right hand into a left hand). */
    fun HandJoints.mirrorX(x0: Float = 0f) = map { Vec3(2 * x0 - it.x, it.y, it.z) }

    /** Adds uniform noise of ±[amp] meters to every joint (deterministic for a given [seed]). */
    fun HandJoints.jitter(amp: Float, seed: Int): HandJoints {
        val r = Random(seed)
        fun n() = (r.nextFloat() * 2 - 1) * amp
        return map { it + Vec3(n(), n(), n()) }
    }

    // --- two-hand gestures (left, right) -------------------------------------------------------
    /**
     * Two-hand L ("diagonal corners"): left hand at the bottom-left corner (thumb right, index up,
     * back of the hand to the viewer), right hand at the top-right corner (palm to the viewer,
     * rotated so the thumb points left and the index down). [w] × [h] is roughly the finger-joint
     * rectangle, centred on [center].
     */
    fun twoHandLPair(center: Vec3 = Vec3(0f, 0f, -0.4f), w: Float = 0.20f, h: Float = 0.12f): Pair<HandJoints, HandJoints> {
        val l0 = build(lPose(), facingAway(Vec3.ZERO), left = true)
        val r0 = build(lPose(), palmToViewer(Vec3.ZERO)).rollZ(180f)
        fun corner(hand: HandJoints) = (hand.thumbProximal + hand.indexProximal) / 2f
        val l = l0.translate(center + Vec3(-w / 2, -h / 2, 0f) - corner(l0))
        val r = r0.translate(center + Vec3(w / 2, h / 2, 0f) - corner(r0))
        return l to r
    }

    /**
     * A symmetric two-hand gesture whose right hand touches the left at two of its joints ([a], [b],
     * MediaPipe indices). The right hand is rolled so a→b is vertical (a below), moved so both lie
     * just right of the centre line (half of [gap]), with the midpoint at [center]; the left hand is
     * its mirror image.
     */
    fun symmetricPair(right: HandJoints, a: Int, b: Int, center: Vec3, gap: Float = 0.012f): Pair<HandJoints, HandJoints> {
        val pts = right.toMediaPipeOrder()
        val d = pts[b] - pts[a]
        val roll = 90f - Math.toDegrees(kotlin.math.atan2(d.y.toDouble(), d.x.toDouble())).toFloat()
        val r1 = right.rollZ(roll, pts[a])
        val p = r1.toMediaPipeOrder()
        val mid = (p[a] + p[b]) / 2f
        val r2 = r1.translate(Vec3(center.x + gap / 2 - mid.x, center.y - mid.y, center.z - mid.z))
        return r2.mirrorX(center.x) to r2
    }

    /** Triangle (apex up): index tips meet at the apex, thumb tips at the base. [vee] → diamond. */
    fun trianglePair(center: Vec3 = Vec3(0f, 0f, -0.4f), vee: Boolean = false): Pair<HandJoints, HandJoints> {
        val thumbAngle = if (vee) 110f else 60f
        val pose = HandPose(STRAIGHT, CURLED, CURLED, CURLED, ThumbPose(Seg(40f, 10f), Seg(thumbAngle, 0f), Seg(thumbAngle, 0f)))
        val right = build(pose, facingAway(Vec3.ZERO))
        return symmetricPair(right, 4, 8, center)
    }

    /** Heart (references/heart-gesture.png): curled index tips meet at the top dip, thumb tips at the bottom. */
    fun heartPair(center: Vec3 = Vec3(0f, 0f, -0.4f)): Pair<HandJoints, HandJoints> =
        symmetricPair(build(HEART_HALF, thumbSideToViewer(Vec3.ZERO)), 4, 8, center)

    /**
     * Two [BIG_C] hands facing each other: the right hand is moved so that the circle through its
     * thumb tip, web and index tip is centred on [center] (in the image plane), the left hand is
     * its mirror image, so together they outline one circle.
     */
    fun twoCPair(center: Vec3 = Vec3(0f, 0f, -0.4f)): Pair<HandJoints, HandJoints> {
        val right0 = build(BIG_C, thumbSideToViewer(Vec3.ZERO))
        val p = right0.toMediaPipeOrder()
        val c = circumcentreXY(p[4], (p[2] + p[5]) / 2f, p[8])
        val right = right0.translate(Vec3(center.x - c.x, center.y - c.y, center.z - p[0].z))
        return right.mirrorX(center.x) to right
    }

    /** Circumcentre of three points in the x/y plane (z = 0). */
    private fun circumcentreXY(a: Vec3, b: Vec3, c: Vec3): Vec3 {
        val d = 2 * (a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y))
        val a2 = a.x * a.x + a.y * a.y
        val b2 = b.x * b.x + b.y * b.y
        val c2 = c.x * c.x + c.y * c.y
        return Vec3(
            (a2 * (b.y - c.y) + b2 * (c.y - a.y) + c2 * (a.y - b.y)) / d,
            (a2 * (c.x - b.x) + b2 * (a.x - c.x) + c2 * (b.x - a.x)) / d,
            0f,
        )
    }
}
