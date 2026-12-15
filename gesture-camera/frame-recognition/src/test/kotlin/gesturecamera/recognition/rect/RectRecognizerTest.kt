package gesturecamera.recognition.rect

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.Vec3
import gesturecamera.recognition.ViewBasis
import gesturecamera.recognition.hand.HandClearance
import gesturecamera.recognition.hand.P2
import kotlin.math.min

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Viewer at the origin looking down -Z; hands ~40 cm in front. */
class RectRecognizerTest {
    private val head = HeadPose.ORIGIN

    /** Thumb capsule radius (the larger of the two finger radii): the frame stays clear of it. */
    private val rad = 0.010f

    /**
     * Expected frame size for L corners spanning [w] × [h] (meters at 0.4 m, legacy hands without
     * a palm): the free area inside the finger capsules, then the largest 3:2 rectangle in it,
     * landscape when the free area is wider than tall.
     */
    private fun fit(w: Float, h: Float, aspect: Float = 1.5f): Pair<Float, Float> {
        val fw = w - 2 * rad
        val fh = h - 2 * rad
        return if (fw >= fh) min(fw, fh * aspect).let { it to it / aspect } else min(fh, fw * aspect).let { it / aspect to it }
    }

    /** Any non-null previous frame: selects the looser exit thresholds (hysteresis). */
    private val levelPrev = ShapeFrame(Vec3.ZERO, Vec3(1f, 0f, 0f), Vec3.UP, Vec3(0f, 0f, 1f), 0.1f, 0.1f)

    private fun rec(l: HandJoints?, r: HandJoints?, h: HeadPose = head, prev: ShapeFrame? = null, cfg: RectRecognizerConfig = RectRecognizerConfig()) =
        RectRecognizer(cfg).recognize(l, r, h, prev)

    private fun hand(corner: Vec3, thumbDir: Vec3, indexDir: Vec3, bend: Vec3 = Vec3.ZERO) =
        HandJoints(
            thumbProximal = corner,
            thumbDistal = corner + thumbDir * 0.03f,
            thumbTip = corner + thumbDir * 0.06f,
            indexProximal = corner,
            indexIntermediate = corner + indexDir * 0.03f + bend,
            indexTip = corner + indexDir * 0.06f,
        )

    // Bottom-left corner: thumb → right, index → up. Top-right corner: thumb → left, index → down.
    private val left = hand(Vec3(-0.10f, -0.06f, -0.4f), Vec3(1f, 0f, 0f), Vec3(0f, 1f, 0f))
    private val right = hand(Vec3(0.10f, 0.06f, -0.4f), Vec3(-1f, 0f, 0f), Vec3(0f, -1f, 0f))

    @Test
    fun `two diagonal L shapes give an upright standard rectangle`() {
        val frame = rec(left, right, head)
        assertNotNull(frame)
        frame!!
        // Inside the finger capsules (free 18 × 10 cm), fixed 3:2: 15 × 10 cm, centred.
        val (w, h) = fit(0.20f, 0.12f)
        assertEquals(0.15f, w, 1e-4f)
        assertEquals(w, frame.width, 1e-3f)
        assertEquals(h, frame.height, 1e-3f)
        assertEquals(0f, frame.center.x, 1e-3f)
        assertEquals(0f, frame.center.y, 1e-3f)
        assertEquals(-0.4f, frame.center.z, 1e-3f)
        assertEquals(1f, frame.normal.z, 1e-3f) // faces the viewer
        assertEquals(1f, frame.up.y, 1e-3f)
        assertEquals(1f, frame.right.x, 1e-3f)
    }

    @Test
    fun `missing hand gives nothing`() {
        assertNull(rec(left, null, head))
    }

    @Test
    fun `L shapes opening away from each other are rejected`() {
        val outward = hand(Vec3(-0.10f, -0.06f, -0.4f), Vec3(-1f, 0f, 0f), Vec3(0f, -1f, 0f))
        assertNull(rec(outward, right, head))
    }

    @Test
    fun `parallel thumb and index is not an L`() {
        val flat = hand(Vec3(-0.10f, -0.06f, -0.4f), Vec3(1f, 0f, 0f), Vec3(1f, 0.1f, 0f))
        assertNull(rec(flat, right, head))
    }

    @Test
    fun `curled index finger is rejected`() {
        val curled =
            hand(
                Vec3(-0.10f, -0.06f, -0.4f),
                Vec3(1f, 0f, 0f),
                Vec3(0f, 1f, 0f),
                bend = Vec3(0f, 0f, 0.03f),
            )
        assertNull(rec(curled, right, head))
    }

    @Test
    fun `too small or too far frames are rejected`() {
        val tinyRight = hand(Vec3(-0.07f, -0.04f, -0.4f), Vec3(-1f, 0f, 0f), Vec3(0f, -1f, 0f))
        assertNull(rec(left, tinyRight, head))
        val farHead = HeadPose.ORIGIN.copy(position = Vec3(0f, 0f, 1.0f))
        assertNull(rec(left, right, farHead))
    }

    @Test
    fun `hysteresis keeps a slightly smaller frame once detected`() {
        // 7.0 × 4.7 cm inside the fingers: long side below enter (8) but above exit (6).
        val l = hand(Vec3(-0.045f, -0.035f, -0.4f), Vec3(1f, 0f, 0f), Vec3(0f, 1f, 0f))
        val r = hand(Vec3(0.045f, 0.035f, -0.4f), Vec3(-1f, 0f, 0f), Vec3(0f, -1f, 0f))
        assertNull(rec(l, r, head))
        assertNotNull(rec(l, r, head, levelPrev))
    }

    @Test
    fun `frame is an exact rectangle in view even when hands are at different depths`() {
        // Right hand 15 cm further away but at the same image position (scaled along its ray).
        val k = 0.55f / 0.4f
        fun scale(p: Vec3) = p * k
        val far = right.copy(
            thumbProximal = scale(right.thumbProximal), thumbDistal = scale(right.thumbDistal),
            thumbTip = scale(right.thumbTip), indexProximal = scale(right.indexProximal),
            indexIntermediate = scale(right.indexIntermediate), indexTip = scale(right.indexTip),
        )
        val frame = rec(left, far, head)!!
        // Still faces straight back at the viewer (perpendicular to the view direction).
        assertEquals(1f, frame.normal.z, 1e-4f)
        assertEquals(1f, frame.right.x, 1e-4f)
        // Image-space corners: u spans -0.25..0.25, v -0.15..0.15; the free area loses the
        // (nearer, larger) capsule radius 0.01 / 0.4 on each side: 0.45 × 0.25 → 3:2 0.375 × 0.25.
        // The far hand's capsules look thinner (0.01 / 0.55), so the frame may slide towards it and
        // grow a little beyond that (the free area at the mean depth is 0.458 × 0.258 → 0.387 wide).
        val depth = (0.4f + 0.55f) / 2f
        assertEquals(-depth, frame.center.z, 1e-3f)
        assertEquals(1.5f, frame.width / frame.height, 1e-3f)
        assertTrue("${frame.width / depth}", frame.width / depth in 0.375f - 1e-3f..0.387f + 1e-3f)
    }

    @Test
    fun `corner is the finger-line intersection, not the knuckles`() {
        // Thumb and index start 2 cm apart along their own lines; lines still meet at the corner.
        val c = Vec3(-0.10f, -0.06f, -0.4f)
        val l = HandJoints(
            thumbProximal = c + Vec3(0.02f, 0f, 0f), thumbDistal = c + Vec3(0.04f, 0f, 0f),
            thumbTip = c + Vec3(0.06f, 0f, 0f), indexProximal = c + Vec3(0f, 0.02f, 0f),
            indexIntermediate = c + Vec3(0f, 0.04f, 0f), indexTip = c + Vec3(0f, 0.06f, 0f),
        )
        val frame = rec(l, right, head)!!
        val (w, h) = fit(0.20f, 0.12f)
        assertEquals(w, frame.width, 1e-3f)
        assertEquals(h, frame.height, 1e-3f)
    }

    /** Two L hands framing a w × h rectangle centred in view, rotated by [deg] (CCW). */
    private fun rotatedPair(w: Float, h: Float, deg: Double): Pair<HandJoints, HandJoints> {
        val a = Math.toRadians(deg)
        val ex = Vec3(Math.cos(a).toFloat(), Math.sin(a).toFloat(), 0f)
        val ey = Vec3(-Math.sin(a).toFloat(), Math.cos(a).toFloat(), 0f)
        val c = Vec3(0f, 0f, -0.4f)
        val bl = c - ex * (w / 2) - ey * (h / 2)
        val tr = c + ex * (w / 2) + ey * (h / 2)
        return hand(bl, ex, ey) to hand(tr, ex * -1f, ey * -1f)
    }

    @Test
    fun `tilted hands give a tilted rectangle`() {
        val (l, r) = rotatedPair(0.20f, 0.12f, 20.0)
        val frame = rec(l, r, head)!!
        val tilt = Math.toDegrees(Math.atan2(frame.right.y.toDouble(), frame.right.x.toDouble()))
        assertEquals(20.0, tilt, 0.5)
        val (w, h) = fit(0.20f, 0.12f)
        assertEquals(w, frame.width, 1e-3f)
        assertEquals(h, frame.height, 1e-3f)
    }

    @Test
    fun `slight tilt snaps to level`() {
        val (l, r) = rotatedPair(0.20f, 0.12f, 10.0)
        val frame = rec(l, r, head)!!
        assertEquals(1f, frame.right.x, 1e-4f)
    }

    @Test
    fun `portrait frame stays portrait`() {
        // Narrow portrait (free area 7 × 18 cm → 7 × 10.5 cm at 3:2): must not be rejected by a
        // landscape-only minimum.
        val (l, r) = rotatedPair(0.09f, 0.20f, 0.0)
        val frame = rec(l, r, head)!!
        assertTrue(frame.height > frame.width)
        val (w, h) = fit(0.09f, 0.20f)
        assertEquals(w, frame.width, 1e-3f)
        assertEquals(h, frame.height, 1e-3f)
    }

    @Test
    fun `other diagonal (top-left and bottom-right corners) also works`() {
        // Top-left: thumb down, index right. Bottom-right: thumb up, index left.
        val tl = hand(Vec3(-0.10f, 0.06f, -0.4f), Vec3(0f, -1f, 0f), Vec3(1f, 0f, 0f))
        val br = hand(Vec3(0.10f, -0.06f, -0.4f), Vec3(0f, 1f, 0f), Vec3(-1f, 0f, 0f))
        val frame = rec(tl, br, head)!!
        val (w, h) = fit(0.20f, 0.12f)
        assertEquals(w, frame.width, 1e-3f)
        assertEquals(h, frame.height, 1e-3f)
    }

    @Test
    fun `tilt has hysteresis - an already tilted frame stays tilted at 12 degrees`() {
        val (l, r) = rotatedPair(0.20f, 0.12f, 12.0)
        val tiltedPrev = levelPrev.copy(tiltDeg = 20f)
        val frame = rec(l, r, prev = tiltedPrev)!!
        assertEquals(12f, frame.tiltDeg, 0.5f)
        // ...and returns to level below 10 degrees.
        val (l2, r2) = rotatedPair(0.20f, 0.12f, 8.0)
        assertEquals(0f, rec(l2, r2, prev = tiltedPrev)!!.tiltDeg, 1e-4f)
    }

    @Test
    fun `lock level setting never tilts`() {
        val (l, r) = rotatedPair(0.20f, 0.12f, 30.0)
        val cfg = RectRecognizerConfig(tilt = RectRecognizerConfig.TiltPolicy(allowTilt = false))
        assertEquals(1f, rec(l, r, cfg = cfg)!!.right.x, 1e-4f)
    }

    @Test
    fun `level follows gravity, not a rolled head`() {
        // Hands frame a level (world) rectangle; the head is rolled 20 degrees.
        val a = Math.toRadians(20.0)
        val rolled = head.copy(up = Vec3(-Math.sin(a).toFloat(), Math.cos(a).toFloat(), 0f))
        val frame = rec(left, right, rolled)!!
        assertEquals(0f, frame.tiltDeg, 1e-4f)
        assertEquals(1f, frame.right.x, 1e-4f)
    }

    @Test
    fun `one crooked hand does not tilt a level frame`() {
        // Left hand tilted 25 degrees, right hand level: the user meant a level frame.
        val (l, _) = rotatedPair(0.20f, 0.12f, 25.0)
        val frame = rec(l, right)
        if (frame != null) assertEquals(0f, frame.tiltDeg, 1e-4f)
    }

    @Test
    fun `narrow L (45 degrees between thumb and index) still frames`() {
        // Left hand: index up, thumb 45° (pointing up-right); right hand mirrored. Real left-hand
        // L shapes measured 48–71°, so ~45° must not be rejected by the edge assignment.
        val c = Math.sqrt(0.5).toFloat()
        val l = hand(Vec3(-0.10f, -0.06f, -0.4f), Vec3(c, c, 0f), Vec3(0f, 1f, 0f))
        val r = hand(Vec3(0.10f, 0.06f, -0.4f), Vec3(-1f, 0f, 0f), Vec3(0f, -1f, 0f))
        assertNotNull(rec(l, r, prev = levelPrev))
    }

    @Test
    fun `aspect setting sets the ratio, the hands set the orientation`() {
        val wide = RectRecognizerConfig(aspect = 16f / 9f)
        val land = rec(left, right, cfg = wide)!!
        assertEquals(16f / 9f, land.width / land.height, 1e-3f)
        val (w, h) = fit(0.20f, 0.12f, 16f / 9f)
        assertEquals(w, land.width, 1e-3f)
        assertEquals(h, land.height, 1e-3f)
        val (l, r) = rotatedPair(0.12f, 0.24f, 0.0)
        val port = rec(l, r, cfg = wide)!!
        assertEquals(16f / 9f, port.height / port.width, 1e-3f)
        val square = rec(left, right, cfg = RectRecognizerConfig(aspect = 1f))!!
        assertEquals(1f, square.width / square.height, 1e-3f)
    }

    @Test
    fun `orientation has hysteresis near a square free area`() {
        // Free area 11 × 10.4 cm: slightly wider than tall.
        val (l, r) = rotatedPair(0.13f, 0.124f, 0.0)
        assertTrue(rec(l, r)!!.let { it.width > it.height })
        // Previously portrait: stays portrait (within the hysteresis ratio).
        val portraitPrev = levelPrev.copy(width = 0.06f, height = 0.09f)
        assertTrue(rec(l, r, prev = portraitPrev)!!.let { it.height > it.width })
    }

    @Test
    fun `frame stays clear of every finger capsule`() {
        val view = ViewBasis.of(head)!!
        for ((l, r) in listOf(left to right, rotatedPair(0.20f, 0.12f, 20.0), rotatedPair(0.09f, 0.20f, 0.0))) {
            val f = rec(l, r)!!
            val outline = f.outline().map { view.project(it)!! }.map { P2(it.first, it.second) }
            val gap = HandClearance.clearance(outline, HandClearance.obstacles(view, listOf(l, r)))
            assertTrue("gap $gap", gap >= -1e-4f)
        }
    }

    @Test
    fun `a finger slanting into one side moves the frame instead of shrinking it`() {
        // The top-right hand's index slants inwards (its tip 3.7 cm further left than its base) and
        // pokes into the opening: centred, the rectangle shrinks about its centre; free to move,
        // it shifts away from the fingertip and stays bigger.
        val slanted = hand(Vec3(0.10f, 0.06f, -0.4f), Vec3(-1f, 0f, 0f), Vec3(-0.8f, -1f, 0f).normalized())
        val view = ViewBasis.of(head)!!
        val best = rec(left, slanted)!!
        val centred = rec(left, slanted, cfg = RectRecognizerConfig(centred = true))!!
        assertTrue("best ${best.width} ${best.center} vs centred ${centred.width} ${centred.center}", best.width > centred.width * 1.03f)
        assertEquals(1.5f, best.width / best.height, 1e-3f)
        val outline = best.outline().map { view.project(it)!! }.map { P2(it.first, it.second) }
        val gap = HandClearance.clearance(outline, HandClearance.obstacles(view, listOf(left, slanted)))
        assertTrue("gap $gap", gap >= -1e-4f)
    }

    @Test
    fun `with slack the frame stays centred`() {
        // Free area 18 × 10 cm, 3:2 frame 15 × 10 cm: nothing in the way, so no sliding.
        assertEquals(0f, rec(left, right)!!.center.x, 1e-4f)
    }

    @Test
    fun `opening is the box between the finger edges and its largest rectangle`() {
        val o = RectRecognizer().opening(left, right, head, null)!!
        assertEquals(0.18f, o.freeW * o.depth, 1e-3f)
        assertEquals(0.10f, o.freeH * o.depth, 1e-3f)
        assertEquals(0.15f, o.w * o.depth, 1e-3f)
        assertEquals(0.10f, o.h * o.depth, 1e-3f)
    }

    @Test
    fun `frames are defined from the framing eye`() {
        // The same hands seen from an eye 3 cm to the left: the frame is centred on the opening
        // as that eye sees it (the hands are at one depth, so the opening is the same in world).
        val eyeLeft = head.copy(eyeOffset = Vec3(-0.03f, 0f, 0f))
        val f = rec(left, right, eyeLeft)!!
        assertEquals(0f, f.center.x, 2e-3f)
        assertEquals(0.15f, f.width, 2e-3f)
        // Its plane still faces along the head's view direction.
        assertEquals(1f, f.normal.z, 1e-4f)
    }
}
