package gesturecamera.recognition

import gesturecamera.recognition.TestHands.jitter
import gesturecamera.recognition.TestHands.mirrorX
import gesturecamera.recognition.TestHands.rollZ
import gesturecamera.recognition.TestHands.translate
import gesturecamera.recognition.hand.HandClearance
import gesturecamera.recognition.hand.HandClearanceConfig
import gesturecamera.recognition.hand.P2
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Cross-gesture confusion through the real arbiter: every canonical pose must produce exactly its
 * own shape (and be claimed by its own recognizer, not just "some" recognizer), and common
 * non-gesture poses must produce nothing.
 */
class FrameRecognizersTest {
    private val head = HeadPose.ORIGIN
    private val o = Vec3(0.03f, -0.05f, -0.4f)

    private data class Case(val name: String, val left: HandJoints?, val right: HandJoints?, val recognizer: String?, val kind: ShapeKind?)

    private fun one(pose: TestHands.HandPose, at: TestHands.Placement) = TestHands.build(pose, at)

    private fun gestures(): List<Case> {
        val (tl, tr) = TestHands.trianglePair()
        val (dl, dr) = TestHands.trianglePair(vee = true)
        val (hl, hr) = TestHands.heartPair()
        val (cl, cr) = TestHands.twoCPair()
        val (ll, lr) = TestHands.twoHandLPair()
        // Wide palms 32 cm apart: the frame is the gap between them (R-339).
        val wl = TestHands.build(TestHands.OPEN, TestHands.facingAway(Vec3(-0.16f, -0.08f, -0.4f)), left = true)
        val wr = TestHands.build(TestHands.OPEN, TestHands.facingAway(Vec3(0.16f, -0.08f, -0.4f)))
        return listOf(
            Case("one-hand L", null, one(TestHands.lPose(), TestHands.facingAway(o)), "oneHandL", ShapeKind.RECT),
            Case("one-hand L (left)", one(TestHands.lPose(), TestHands.facingAway(o)).mirrorX(), null, "oneHandL", ShapeKind.RECT),
            Case("OK", null, one(TestHands.OK, TestHands.thumbSideToViewer(o)), "ok", ShapeKind.CIRCLE),
            Case("C", null, one(TestHands.C, TestHands.thumbSideToViewer(o)), "cShape", ShapeKind.CIRCLE),
            Case("two-hand L", ll, lr, "twoHandL", ShapeKind.RECT),
            Case("two-hand C", cl, cr, "twoHandC", ShapeKind.CIRCLE),
            Case("triangle", tl, tr, "triangle", ShapeKind.TRIANGLE),
            Case("diamond", dl, dr, "triangle", ShapeKind.DIAMOND),
            Case("heart", hl, hr, "heart", ShapeKind.HEART),
            Case("wide", wl, wr, "wide", ShapeKind.RECT),
        )
    }

    private fun nonGestures(): List<Case> {
        val l = Vec3(-0.12f, -0.08f, -0.4f)
        val r = Vec3(0.12f, -0.08f, -0.4f)
        fun pair(pl: TestHands.HandPose, pr: TestHands.HandPose) =
            TestHands.build(pl, TestHands.facingAway(l), left = true) to TestHands.build(pr, TestHands.facingAway(r))
        val cases = mutableListOf<Case>()
        for ((n, p) in listOf("fist" to TestHands.FIST, "pointing" to TestHands.POINTING, "relaxed" to TestHands.RELAXED, "open palm" to TestHands.OPEN)) {
            cases += Case("$n (back)", null, one(p, TestHands.facingAway(o)), null, null)
            cases += Case("$n (side)", null, one(p, TestHands.thumbSideToViewer(o)), null, null)
            cases += Case("$n (palm)", null, one(p, TestHands.palmToViewer(o)), null, null)
        }
        cases += Case("pinch", null, one(TestHands.PINCH, TestHands.thumbSideToViewer(o)), null, null)
        val pairs = listOf(
            "fist+fist" to pair(TestHands.FIST, TestHands.FIST),
            "relaxed+relaxed" to pair(TestHands.RELAXED, TestHands.RELAXED),
            "pointing+open" to pair(TestHands.POINTING, TestHands.OPEN),
            "pointing+pointing" to pair(TestHands.POINTING, TestHands.POINTING),
            "fist+relaxed" to pair(TestHands.FIST, TestHands.RELAXED),
        )
        for ((n, p) in pairs) cases += Case(n, p.first, p.second, null, null)
        // Side-on pairs (thumb sides to the viewer, palms facing each other): the two-hand C and
        // wide frame must not fire on relaxed hands, flat hands or straight Ls.
        for ((n, p) in listOf("relaxed" to TestHands.RELAXED, "open" to TestHands.OPEN, "L" to TestHands.lPose())) {
            for (dx in listOf(0.07f, 0.12f)) {
                val rh = TestHands.build(p, TestHands.thumbSideToViewer(Vec3(dx, -0.08f, -0.4f)))
                cases += Case("$n+$n side-on ±$dx", rh.mirrorX(), rh, null, null)
            }
        }
        return cases
    }

    private fun check(c: Case, left: HandJoints? = c.left, right: HandJoints? = c.right, label: String = c.name) {
        val arb = FrameRecognizers.default()
        val f = arb.recognize(left, right, head, null)
        if (c.kind == null) {
            assertNull("$label: expected nothing, got ${f?.kind} from ${arb.lastMatch}", f)
        } else {
            assertNotNull("$label: expected ${c.kind}, got nothing", f)
            assertEquals("$label: shape", c.kind, f!!.kind)
            assertEquals("$label: recognizer", c.recognizer, arb.lastMatch)
        }
    }

    @Test
    fun `each canonical gesture yields exactly its own shape`() {
        for (c in gestures()) check(c)
    }

    @Test
    fun `each gesture is claimed by its own recognizer only`() {
        // Stronger than first-match: no other recognizer would match the canonical pose either.
        val all = FrameRecognizers.default().recognizers
        for (c in gestures()) {
            val matches = all.filter { (_, r) -> r.recognize(c.left, c.right, head, null) != null }.map { it.first }
            assertEquals(c.name, listOf(c.recognizer), matches)
        }
    }

    @Test
    fun `no finger, palm or forearm reaches into any frame (the hands are the viewfinder)`() {
        // R-339: in the viewer's image every frame lies inside the hands. Loop gestures are
        // checked against their loop (thumb, index, palm, forearm; the curled fingers lie behind it).
        val view = ViewBasis.of(head)!!
        val loops = setOf("heart", "triangle", "twoHandC", "ok", "cShape")
        for (c in gestures()) {
            for (seed in 0..3) {
                val l = if (seed == 0) c.left else c.left?.jitter(0.004f, seed)
                val r = if (seed == 0) c.right else c.right?.jitter(0.004f, seed + 100)
                val arb = FrameRecognizers.default()
                val f = arb.recognize(l, r, head, null) ?: continue
                val cfg = if (arb.lastMatch in loops) HandClearanceConfig.LOOP else HandClearanceConfig.DEFAULT
                val outline = f.outline().map { view.project(it)!! }.map { P2(it.first, it.second) }
                val gap = HandClearance.clearance(outline, HandClearance.obstacles(view, listOfNotNull(l, r), cfg))
                // Shapes are polygons and the search bisects: allow 0.5 mm at 0.4 m.
                assertTrue("${c.name}#$seed gap ${gap * 400f} mm", gap >= -0.0005f / 0.4f)
            }
        }
    }

    @Test
    fun `L aspect setting reaches both L recognizers`() {
        for (aspect in listOf(1.5f, 4f / 3f, 16f / 9f, 1f)) {
            val arb = FrameRecognizers.default(rectAspect = aspect)
            for (c in gestures().filter { it.recognizer == "twoHandL" || it.recognizer == "oneHandL" }) {
                val f = arb.recognize(c.left, c.right, head, null)
                assertNotNull("${c.name} at $aspect", f)
                assertEquals("${c.name} at $aspect", aspect, maxOf(f!!.width, f.height) / minOf(f.width, f.height), 1e-3f)
            }
        }
    }

    @Test
    fun `non-gesture poses yield nothing`() {
        for (c in nonGestures()) check(c)
    }

    @Test
    fun `gestures survive joint noise, size and small rolls`() {
        // ±4 mm per joint and axis (finger angles then wobble by ~10–20°), hands 15% smaller or
        // larger, rolled ±8°.
        for (c in gestures()) {
            for (seed in 1..6) {
                val noisy = c.copy(left = c.left?.jitter(0.004f, seed), right = c.right?.jitter(0.004f, seed + 100))
                check(c, noisy.left, noisy.right, "${c.name} noise#$seed")
            }
            for (s in listOf(0.85f, 1.15f)) {
                val pivot = Vec3(0f, 0f, -0.4f)
                fun sc(h: HandJoints?) = h?.let { TestHands.run { it.map { p -> pivot + (p - pivot) * s } } }
                check(c, sc(c.left), sc(c.right), "${c.name} scale $s")
            }
            for (deg in listOf(-8f, 8f)) {
                val pivot = Vec3(0f, 0f, -0.4f)
                check(c, c.left?.rollZ(deg, pivot), c.right?.rollZ(deg, pivot), "${c.name} roll $deg")
            }
        }
    }

    @Test
    fun `non-gestures stay silent under noise`() {
        for (c in nonGestures()) for (seed in 1..4) {
            check(c, c.left?.jitter(0.004f, seed), c.right?.jitter(0.004f, seed + 50), "${c.name} noise#$seed")
        }
    }

    @Test
    fun `forming the two-hand L - one-hand L hands over to the two-hand L`() {
        val arb = FrameRecognizers.default()
        val (l, r) = TestHands.twoHandLPair()
        val fist = TestHands.build(TestHands.FIST, TestHands.facingAway(Vec3(-0.12f, -0.15f, -0.4f)), left = true)
        // Right hand already an L, left hand still a fist → one-hand L.
        var prev = arb.recognize(fist, r, head, null)
        assertEquals("oneHandL", arb.lastMatch)
        // Left hand becomes an L: the previous gesture must not block the two-hand L.
        prev = arb.recognize(l, r, head, prev)
        assertEquals("twoHandL", arb.lastMatch)
        assertEquals(ShapeKind.RECT, prev!!.kind)
    }

    @Test
    fun `forming the two-hand C - one-hand C hands over to the two-hand C`() {
        val arb = FrameRecognizers.default()
        val (l, r) = TestHands.twoCPair()
        val c = TestHands.build(TestHands.C, TestHands.thumbSideToViewer(Vec3(0.07f, -0.08f, -0.4f)))
        var prev = arb.recognize(null, c, head, null)
        assertEquals("cShape", arb.lastMatch)
        prev = arb.recognize(l, r, head, prev)
        assertEquals("twoHandC", arb.lastMatch)
        assertEquals(ShapeKind.CIRCLE, prev!!.kind)
    }

    @Test
    fun `releasing OK into a C switches shape source cleanly`() {
        val arb = FrameRecognizers.default()
        val ok = TestHands.build(TestHands.OK, TestHands.thumbSideToViewer(o))
        val prev = arb.recognize(null, ok, head, null)
        assertEquals("ok", arb.lastMatch)
        val c = TestHands.build(TestHands.C, TestHands.thumbSideToViewer(o))
        val next = arb.recognize(null, c, head, prev)
        assertEquals("cShape", arb.lastMatch)
        assertTrue(next!!.kind == ShapeKind.CIRCLE)
    }

    @Test
    fun `legacy six-joint hands only reach the two-hand L`() {
        val (l, r) = TestHands.twoHandLPair()
        fun legacy(h: HandJoints) = HandJoints(h.thumbProximal, h.thumbDistal, h.thumbTip, h.indexProximal, h.indexIntermediate, h.indexTip)
        val arb = FrameRecognizers.default()
        assertNotNull(arb.recognize(legacy(l), legacy(r), head, null))
        assertEquals("twoHandL", arb.lastMatch)
        assertNull(FrameRecognizers.default().recognize(null, legacy(r), head, null))
    }

    @Test
    fun `hands moved off-centre still work (image-space geometry)`() {
        val shift = Vec3(0.12f, 0.08f, 0f)
        for (c in gestures()) check(c, c.left?.translate(shift), c.right?.translate(shift), "${c.name} shifted")
    }
}
