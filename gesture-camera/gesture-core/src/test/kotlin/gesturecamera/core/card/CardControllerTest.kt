package gesturecamera.core.card

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.Vec3
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.atan

class CardControllerTest {
    private val head = HeadPose.ORIGIN

    /** A hand whose thumb and index tips are [gap] apart (horizontally) around [p]. */
    private fun pinchHand(p: Vec3, gap: Float = 0.008f): HandJoints {
        val half = Vec3(gap / 2f, 0f, 0f)
        return HandJoints(
            thumbProximal = p + Vec3(-0.04f, -0.04f, 0f),
            thumbDistal = p + Vec3(-0.02f, -0.02f, 0f),
            thumbTip = p - half,
            indexProximal = p + Vec3(0.02f, -0.06f, 0f),
            indexIntermediate = p + Vec3(0.02f, -0.03f, 0f),
            indexTip = p + half,
        )
    }

    /** An open hand with its thumb tip at [tip] (index tip 7 cm away: not a pinch). */
    private fun thumbHand(tip: Vec3) =
        HandJoints(
            thumbProximal = tip + Vec3(0f, -0.05f, 0f),
            thumbDistal = tip + Vec3(0f, -0.025f, 0f),
            thumbTip = tip,
            indexProximal = tip + Vec3(0.04f, -0.04f, 0f),
            indexIntermediate = tip + Vec3(0.06f, -0.01f, 0f),
            indexTip = tip + Vec3(0.07f, 0f, 0f),
        )

    // --- optics ------------------------------------------------------------------------------

    @Test
    fun `focal and field of view round-trip`() {
        for (f in listOf(16f, 24f, 35f, 50f, 70f, 300f)) {
            assertEquals(f, CardOptics.focalForAngle(CardOptics.horizontalFov(f)), 1e-3f * f)
        }
        // 36 mm lens: FOV = 2·atan(0.5) ≈ 53.13°.
        assertEquals(2 * atan(0.5f), CardOptics.horizontalFov(36f), 1e-5f)
        assertEquals(0.36f, CardOptics.widthAt(0.5f, 50f), 1e-5f)
        assertEquals(50f, CardOptics.focalForWidth(0.5f, 0.36f), 1e-3f)
    }

    @Test
    fun `head-locked card size follows the focal and clamps to 24-70`() {
        val c = CardController()
        val f50 = c.update(null, null, head, 0)
        assertEquals(50f, f50.focalMm, 1e-4f)
        assertEquals(0.36f, f50.frame.width, 1e-4f)
        assertEquals(0.24f, f50.frame.height, 1e-4f) // RECT 3:2
        // The card width subtends exactly the lens FOV when centred.
        val centred = f50.frame.copy(center = Vec3(0f, 0f, -0.5f))
        assertEquals(50f, CardOptics.subtendedFocal(centred, head.position), 0.01f)

        c.setFocal(24f)
        assertEquals(0.75f, c.update(null, null, head, 20).frame.width, 1e-4f)
        c.setFocal(200f)
        val clamped = c.update(null, null, head, 40)
        assertEquals(70f, clamped.focalMm, 1e-4f)
        assertTrue(clamped.events.any { it is CardEvent.FocalChanged })
        c.setFocal(10f)
        assertEquals(24f, c.update(null, null, head, 60).focalMm, 1e-4f)

        // Shape keeps the width; height from the shape's aspect.
        c.setShape(ShapeKind.TREE)
        val tree = c.update(null, null, head, 80).frame
        assertEquals(ShapeKind.TREE, tree.kind)
        assertEquals(0.75f / 0.75f, tree.height, 1e-4f)
    }

    @Test
    fun `world card focal changes as the viewer moves`() {
        val c = CardController()
        c.setFocal(35f)
        c.update(null, null, head, 0)
        c.setAnchor(CardAnchor.WORLD)
        val here = c.update(null, null, head, 20)
        assertEquals(CardAnchor.WORLD, here.anchor)
        // Card is slightly off-axis (v = 0.04) so allow a small difference.
        assertEquals(35f, here.focalMm, 0.2f)
        val width = here.frame.width

        // Step back to twice the distance: same physical card, ~twice the focal.
        val back = HeadPose(Vec3(0f, 0.02f, 0.5f), Vec3(0f, 0f, -1f), Vec3.UP)
        val far = c.update(null, null, back, 40)
        assertEquals(width, far.frame.width, 1e-6f)
        assertEquals(70f, far.focalMm, 0.5f)
        // Even further: displayed focal leaves the open range, the card is not resized.
        val farther = HeadPose(Vec3(0f, 0.02f, 1.0f), Vec3(0f, 0f, -1f), Vec3.UP)
        val out = c.update(null, null, farther, 60)
        assertFalse(out.focalInRange)
        assertEquals(width, out.frame.width, 1e-6f)

        // Back to head-locked: takes the current focal, clamped.
        c.setAnchor(CardAnchor.HEAD)
        assertEquals(70f, c.update(null, null, farther, 80).focalMm, 1e-3f)
    }

    @Test
    fun `switching an off-centre card to world keeps the displayed focal`() {
        val c = CardController()
        c.setFocal(35f)
        val p = Vec3(0f, 0.02f, -0.5f)
        c.update(pinchHand(p), null, head, 0)
        c.update(pinchHand(p + Vec3(0.15f, 0.05f, 0f)), null, head, 20) // drag off-centre
        c.update(pinchHand(p + Vec3(0.15f, 0.05f, 0f), gap = 0.06f), null, head, 40)
        c.setAnchor(CardAnchor.WORLD)
        val w = c.update(null, null, head, 60)
        assertEquals(35f, w.focalMm, 0.01f)
        assertEquals(0.15f, w.frame.center.x, 1e-3f)
    }

    // --- drag --------------------------------------------------------------------------------

    @Test
    fun `pinch on the card drags it and release drops it`() {
        val c = CardController()
        val start = c.update(null, null, head, 0).frame.center // (0, 0.02, -0.5)
        val grabAt = Vec3(0.05f, 0.05f, -0.5f)
        c.update(null, pinchHand(grabAt, gap = 0.06f), head, 20) // open hand on the card
        val grabbed = c.update(null, pinchHand(grabAt), head, 40)
        assertEquals(CardGrab.DRAG, grabbed.grab)
        assertEquals(listOf(Hand.RIGHT), grabbed.grabHands)
        assertTrue(grabbed.events.any { it is CardEvent.Grab })
        assertEquals(start.x, grabbed.frame.center.x, 1e-4f) // no jump on grab

        // Move the pinch 10 cm right and 5 cm down at the same depth → card follows, same depth.
        val moved = c.update(null, pinchHand(grabAt + Vec3(0.10f, -0.05f, 0f)), head, 60)
        assertEquals(start.x + 0.10f, moved.frame.center.x, 1e-3f)
        assertEquals(start.y - 0.05f, moved.frame.center.y, 1e-3f)
        assertEquals(-0.5f, moved.frame.center.z, 1e-3f)
        // Size (focal) unchanged by dragging.
        assertEquals(50f, moved.focalMm, 1e-3f)

        // Unpinch: released; further hand motion does not move the card.
        val released = c.update(null, pinchHand(grabAt + Vec3(0.10f, -0.05f, 0f), gap = 0.06f), head, 80)
        assertEquals(CardGrab.NONE, released.grab)
        assertTrue(released.events.any { it is CardEvent.Release })
        val after = c.update(null, pinchHand(Vec3(-0.2f, 0f, -0.5f), gap = 0.06f), head, 100)
        assertEquals(moved.frame.center.x, after.frame.center.x, 1e-5f)
    }

    @Test
    fun `pinch hysteresis keeps the grab between enter and exit distance`() {
        val c = CardController()
        val p = Vec3(0f, 0.02f, -0.5f)
        assertEquals(CardGrab.DRAG, c.update(pinchHand(p, gap = 0.015f), null, head, 0).grab)
        // 3 cm: above enter (2 cm) but below exit (3.5 cm) → still pinched.
        assertEquals(CardGrab.DRAG, c.update(pinchHand(p, gap = 0.03f), null, head, 20).grab)
        assertEquals(CardGrab.NONE, c.update(pinchHand(p, gap = 0.04f), null, head, 40).grab)
        // 3 cm from open: not a pinch.
        assertEquals(CardGrab.NONE, c.update(pinchHand(p, gap = 0.03f), null, head, 60).grab)
    }

    @Test
    fun `pinch that starts off the card is ignored even when moved onto it`() {
        val c = CardController()
        val off = Vec3(0.35f, 0.25f, -0.5f) // well outside the 36 × 24 cm card
        assertEquals(CardGrab.NONE, c.update(pinchHand(off), null, head, 0).grab)
        assertEquals(CardGrab.NONE, c.update(pinchHand(Vec3(0f, 0.02f, -0.5f)), null, head, 20).grab)
        // Release and pinch again on the card: grabs.
        c.update(pinchHand(Vec3(0f, 0.02f, -0.5f), gap = 0.06f), null, head, 40)
        assertEquals(CardGrab.DRAG, c.update(pinchHand(Vec3(0f, 0.02f, -0.5f)), null, head, 60).grab)
    }

    @Test
    fun `pinch on the corner handle grabs the card`() {
        val c = CardController()
        val out = c.update(null, null, head, 0)
        // Handle sits just outside the top-right corner; put the pinch a bit further out still.
        val atHandle = out.handle + Vec3(0.012f, 0.012f, 0f)
        val grabbed = c.update(null, pinchHand(atHandle), head, 20)
        assertEquals(CardGrab.DRAG, grabbed.grab)
        assertTrue((grabbed.events.first { it is CardEvent.Grab } as CardEvent.Grab).onHandle)
    }

    // --- scale -------------------------------------------------------------------------------

    @Test
    fun `two-hand stretch scales the card and clamps the focal`() {
        val c = CardController() // 50 mm, 36 cm wide
        val l0 = Vec3(-0.15f, 0.02f, -0.5f)
        val r0 = Vec3(0.15f, 0.02f, -0.5f)
        assertEquals(CardGrab.DRAG, c.update(pinchHand(l0), null, head, 0).grab)
        val start = c.update(pinchHand(l0), pinchHand(r0), head, 20)
        assertEquals(CardGrab.SCALE, start.grab)
        assertTrue(start.events.any { it is CardEvent.ScaleStart })

        // 30 cm → 44 cm apart: ×1.467 → 50 / 1.467 = 34.1 mm.
        val wider = c.update(pinchHand(l0 - Vec3(0.07f, 0f, 0f)), pinchHand(r0 + Vec3(0.07f, 0f, 0f)), head, 40)
        assertEquals(50f * 0.30f / 0.44f, wider.focalMm, 0.05f)
        assertEquals(CardOptics.widthAt(0.5f, wider.focalMm), wider.frame.width, 1e-4f)
        // Centre stays (midpoint did not move).
        assertEquals(0f, wider.frame.center.x, 1e-4f)

        // Huge stretch → clamped at 24 mm; tiny → 70 mm.
        assertEquals(24f, c.update(pinchHand(Vec3(-0.6f, 0.02f, -0.5f)), pinchHand(Vec3(0.6f, 0.02f, -0.5f)), head, 60).focalMm, 1e-4f)
        assertEquals(70f, c.update(pinchHand(Vec3(-0.05f, 0.02f, -0.5f)), pinchHand(Vec3(0.05f, 0.02f, -0.5f)), head, 80).focalMm, 1e-4f)

        // Release the right hand → back to dragging with the left.
        val end = c.update(pinchHand(Vec3(-0.05f, 0.02f, -0.5f)), pinchHand(Vec3(0.05f, 0.02f, -0.5f), gap = 0.06f), head, 100)
        assertEquals(CardGrab.DRAG, end.grab)
        assertEquals(listOf(Hand.LEFT), end.grabHands)
        val ev = end.events.first { it is CardEvent.ScaleEnd } as CardEvent.ScaleEnd
        assertEquals(50f, ev.fromMm, 1e-3f)
        assertEquals(70f, ev.toMm, 1e-3f)
    }

    @Test
    fun `world card scaling clamps its physical size to the focal range at grab time`() {
        val c = CardController()
        c.update(null, null, head, 0)
        c.setAnchor(CardAnchor.WORLD)
        val l0 = Vec3(-0.15f, 0.02f, -0.5f)
        val r0 = Vec3(0.15f, 0.02f, -0.5f)
        c.update(pinchHand(l0), null, head, 20)
        assertEquals(CardGrab.SCALE, c.update(pinchHand(l0), pinchHand(r0), head, 40).grab)
        val big = c.update(pinchHand(Vec3(-0.8f, 0.02f, -0.5f)), pinchHand(Vec3(0.8f, 0.02f, -0.5f)), head, 60)
        assertEquals(24f, big.focalMm, 0.05f)
        val dist = big.frame.center.length()
        assertEquals(CardOptics.widthAt(dist, 24f), big.frame.width, 1e-3f)
        val mid = c.update(pinchHand(Vec3(-0.18f, 0.02f, -0.5f)), pinchHand(Vec3(0.18f, 0.02f, -0.5f)), head, 80)
        assertEquals(50f * 0.30f / 0.36f, mid.focalMm, 0.2f)
    }

    // --- shutter cable -----------------------------------------------------------------------

    @Test
    fun `thumb dwell on the button fires once and re-arms after leaving`() {
        val c = CardController()
        val button = c.update(null, null, head, 0).button // (0, 0.02 - 0.12 - 0.06, -0.5)
        assertEquals(-0.16f, button.y, 1e-4f)

        val first = (20L..100L step 20L).map { c.update(null, thumbHand(button), head, it) }
        assertTrue(first.all { it.capture == null })
        assertTrue(first.last().pressed)
        assertTrue(first.last().pressProgress > 0.5f)
        val fire = c.update(null, thumbHand(button), head, 140) // 120 ms after entry
        assertNotNull(fire.capture)
        assertTrue(fire.events.any { it is CardEvent.Press && it.source == "thumb" })
        assertTrue(fire.events.any { it is CardEvent.Capture })

        // Keep holding for a second: no second shot.
        for (t in 160L..1200L step 20L) assertNull(c.update(null, thumbHand(button), head, t).capture)

        // Leave (thumb 10 cm away) long enough to re-arm, then press again → fires again.
        for (t in 1220L..1400L step 20L) assertNull(c.update(null, thumbHand(button + Vec3(0.1f, -0.05f, 0f)), head, t).capture)
        val again = (1420L..1600L step 20L).map { c.update(null, thumbHand(button), head, it) }
        assertEquals(1, again.count { it.capture != null })
    }

    @Test
    fun `brief touch does not fire`() {
        val c = CardController()
        val button = c.update(null, null, head, 0).button
        c.update(null, thumbHand(button), head, 20)
        c.update(null, thumbHand(button), head, 80)
        for (t in 100L..600L step 20L) {
            assertNull(c.update(null, thumbHand(button + Vec3(0.12f, 0f, 0f)), head, t).capture)
        }
    }

    @Test
    fun `pinch dragging never fires the shutter`() {
        val c = CardController()
        val button = c.update(null, null, head, 0).button
        // Grab the card near its bottom edge and drag it down so the pinch passes over the
        // button position; the other hand's thumb also rests on the (moving) button.
        val grabAt = Vec3(0f, -0.09f, -0.5f)
        assertEquals(CardGrab.DRAG, c.update(pinchHand(grabAt), null, head, 20).grab)
        var t = 40L
        var last = c.update(pinchHand(grabAt), null, head, t)
        repeat(20) { i ->
            t += 20
            last = c.update(pinchHand(grabAt + Vec3(0f, -0.004f * i, 0f)), thumbHand(last.button), head, t)
            assertNull(last.capture)
            assertFalse(last.pressed)
        }
        val p = c.update(pinchHand(grabAt + Vec3(0f, -0.08f, 0f), gap = 0.06f), null, head, t + 20) // release
        assertEquals(CardGrab.NONE, p.grab)

        // Right after the drag ends (lockout 400 ms) an open thumb on the button does nothing...
        val t0 = t + 260
        assertNull(c.update(null, thumbHand(p.button), head, t0).capture)
        assertNull(c.update(null, thumbHand(p.button), head, t0 + 100).capture)
        // ...after the lockout it works.
        val later = (1..20).map { c.update(null, thumbHand(p.button), head, t0 + 200 + it * 20L) }
        assertEquals(1, later.count { it.capture != null })
        assertEquals(button.x, p.button.x, 1e-4f)
    }

    @Test
    fun `keyboard fallback fires once`() {
        val c = CardController()
        c.update(null, null, head, 0)
        c.requestShutter()
        val out = c.update(null, null, head, 20)
        assertNotNull(out.capture)
        assertTrue(out.events.any { it is CardEvent.Press && it.source == "key" })
        assertNull(c.update(null, null, head, 40).capture)
    }

    @Test
    fun `cable hangs from the outline on the vertical centreline`() {
        val c = CardController()
        val rect = c.update(null, null, head, 0)
        assertEquals(rect.frame.center.y - 0.12f, rect.cableTop.y, 1e-4f)
        c.setShape(ShapeKind.STAR)
        val star = c.update(null, null, head, 20)
        // Star's lower notch is above the bounding-box bottom; button stays below the box.
        assertTrue(star.cableTop.y > star.frame.center.y - star.frame.height / 2f)
        assertEquals(star.frame.center.y - star.frame.height / 2f - c.config.shutter.cableLength, star.button.y, 1e-4f)
    }
}
