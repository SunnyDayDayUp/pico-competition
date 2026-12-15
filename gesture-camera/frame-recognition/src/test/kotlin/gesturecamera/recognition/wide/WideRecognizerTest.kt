package gesturecamera.recognition.wide

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.TestHands
import gesturecamera.recognition.Vec3
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import gesturecamera.recognition.ViewBasis
import gesturecamera.recognition.hand.HandClearance
import gesturecamera.recognition.hand.P2
import org.junit.Assert.assertTrue
import org.junit.Test

class WideRecognizerTest {
    private val rec = WideRecognizer()
    private val head = HeadPose.ORIGIN

    private fun palm(x: Float, y: Float = -0.08f, left: Boolean, pose: TestHands.HandPose = TestHands.OPEN, toViewer: Boolean = false): HandJoints {
        val at = if (toViewer) TestHands.palmToViewer(Vec3(x, y, -0.4f)) else TestHands.facingAway(Vec3(x, y, -0.4f))
        return TestHands.build(pose, at, left = left)
    }

    @Test
    fun `two open palms side by side give a 16-9 frame between their inner edges`() {
        val l = palm(-0.16f, left = true)
        val r = palm(0.16f, left = false)
        val f = rec.recognize(l, r, head, null)
        assertNotNull(f)
        f!!
        assertEquals(ShapeKind.RECT, f.kind)
        assertEquals(16f / 9f, f.width / f.height, 1e-3f)
        assertEquals(0f, f.tiltDeg, 1e-4f)
        // Inner edges (in the image): rightmost joint of the left hand / leftmost of the right
        // hand, each moved inwards by the 1 cm thumb radius; meters at the palms' depth (0.4 m).
        // At most that wide (it shrinks further if a finger leans in), and clear of both hands.
        val maxU = l.toMediaPipeOrder().maxOf { it.x / -it.z }
        val minU = r.toMediaPipeOrder().minOf { it.x / -it.z }
        val inner = (minU - maxU) * 0.4f - 0.02f
        assertTrue("width ${f.width} vs inner $inner", f.width <= inner + 1e-3f && f.width >= 0.6f * inner)
        assertEquals(0f, f.center.x, 1e-3f)
        val view = ViewBasis.of(head)!!
        val outline = f.outline().map { view.project(it)!! }.map { P2(it.first, it.second) }
        assertTrue(HandClearance.clearance(outline, HandClearance.obstacles(view, listOf(l, r))) >= -1e-4f)
    }

    @Test
    fun `palms facing the viewer work too`() {
        val l = palm(-0.16f, left = true, toViewer = true)
        val r = palm(0.16f, left = false, toViewer = true)
        assertNotNull(rec.recognize(l, r, head, null))
    }

    @Test
    fun `one open palm is not a wide frame`() {
        assertNull(rec.recognize(null, palm(0.12f, left = false), head, null))
    }

    @Test
    fun `palms at different heights are rejected`() {
        assertNull(rec.recognize(palm(-0.16f, left = true), palm(0.16f, y = 0.0f, left = false), head, null))
    }

    @Test
    fun `palms too close together are rejected`() {
        assertNull(rec.recognize(palm(-0.04f, left = true), palm(0.04f, left = false), head, null))
    }

    @Test
    fun `relaxed or folded hands are not open palms`() {
        assertNull(rec.recognize(palm(-0.16f, left = true, pose = TestHands.RELAXED), palm(0.16f, left = false, pose = TestHands.RELAXED), head, null))
        assertNull(rec.recognize(palm(-0.16f, left = true, pose = TestHands.FIST), palm(0.16f, left = false), head, null))
    }

    @Test
    fun `edge-on palms are rejected`() {
        val l = TestHands.build(TestHands.OPEN, TestHands.thumbSideToViewer(Vec3(-0.16f, -0.08f, -0.4f)), left = true)
        val r = TestHands.build(TestHands.OPEN, TestHands.thumbSideToViewer(Vec3(0.16f, -0.08f, -0.4f)))
        assertNull(rec.recognize(l, r, head, null))
    }
}
