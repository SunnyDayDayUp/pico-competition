package gesturecamera.recognition.ok

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.TestHands
import gesturecamera.recognition.TestHands.mirrorX
import gesturecamera.recognition.Vec3
import gesturecamera.recognition.hand.HandFeatures
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class OkRecognizerTest {
    private val o = Vec3(0.03f, -0.05f, -0.4f)
    private val rec = OkRecognizer()
    private val anyPrev = ShapeFrame(Vec3.ZERO, Vec3(1f, 0f, 0f), Vec3.UP, Vec3(0f, 0f, 1f), 0.1f, 0.1f)
    private val ok = TestHands.build(TestHands.OK, TestHands.thumbSideToViewer(o))

    private fun run(l: HandJoints?, r: HandJoints?, prev: ShapeFrame? = null) = rec.recognize(l, r, HeadPose.ORIGIN, prev)

    @Test
    fun `OK gives a circle inside the thumb-index ring`() {
        val f = run(null, ok)
        assertNotNull(f)
        f!!
        assertEquals(ShapeKind.CIRCLE, f.kind)
        assertEquals(f.width, f.height, 1e-6f)
        // Ring centre: between the web and the touching tips.
        val ringCentre = (ok.thumbProximal + ok.indexProximal + ok.indexIntermediate + ok.thumbTip) / 4f
        val cx = f.center.x / -f.center.z
        val rx = ringCentre.x / -ringCentre.z
        assertEquals(rx, cx, 0.03f)
        // The hole of a ~4–6 cm ring: the largest circle clear of the ~2 cm thick thumb and index.
        assertTrue("diameter ${f.width}", f.width in 0.02f..0.05f)
        assertEquals(1f, f.normal.z, 1e-4f)
    }

    @Test
    fun `left hand OK works too`() {
        assertNotNull(run(ok.mirrorX(), null))
    }

    @Test
    fun `system pinch with the other fingers folded is not OK`() {
        assertNull(run(null, TestHands.build(TestHands.PINCH, TestHands.thumbSideToViewer(o))))
    }

    @Test
    fun `open thumb-index gap is not OK`() {
        val open = ok.copy(thumbTip = ok.thumbTip + (ok.thumbTip - ok.indexTip).normalized() * 0.03f)
        assertTrue(HandFeatures.thumbIndexGap(open) > 0.035f)
        assertNull(run(null, open))
    }

    @Test
    fun `touch hysteresis`() {
        // 3 cm apart: above enter (2.5) but within exit (3.5).
        val d = (ok.thumbTip - ok.indexTip).normalized()
        val loose = ok.copy(thumbTip = ok.indexTip + d * 0.03f)
        assertNull(run(null, loose))
        assertNotNull(run(null, loose, prev = anyPrev))
    }

    @Test
    fun `ring seen edge-on (back of the hand to the viewer) is rejected`() {
        assertNull(run(null, TestHands.build(TestHands.OK, TestHands.facingAway(o))))
    }

    @Test
    fun `other gestures are not OK`() {
        assertNull(run(null, TestHands.build(TestHands.C, TestHands.thumbSideToViewer(o))))
        assertNull(run(null, TestHands.build(TestHands.FIST, TestHands.thumbSideToViewer(o))))
        assertNull(run(null, TestHands.build(TestHands.lPose(), TestHands.facingAway(o))))
    }
}
