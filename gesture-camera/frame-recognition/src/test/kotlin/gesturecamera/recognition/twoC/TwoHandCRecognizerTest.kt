package gesturecamera.recognition.twoC

import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.TestHands
import gesturecamera.recognition.TestHands.mirrorX
import gesturecamera.recognition.TestHands.translate
import gesturecamera.recognition.Vec3
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class TwoHandCRecognizerTest {
    private val rec = TwoHandCRecognizer()
    private val head = HeadPose.ORIGIN

    @Test
    fun `two C hands facing each other give one big circle between them`() {
        val (l, r) = TestHands.twoCPair(Vec3(0.02f, 0.01f, -0.4f))
        val f = rec.recognize(l, r, head, null)
        assertNotNull(f)
        f!!
        assertEquals(ShapeKind.CIRCLE, f.kind)
        // Centred between the hands (image): the largest circle inside the fingers.
        assertEquals(0.02f / 0.4f, f.center.x / -f.center.z, 0.01f)
        assertEquals(0.01f / 0.4f, f.center.y / -f.center.z, 0.02f)
        assertTrue("diameter ${f.width}", f.width in 0.09f..0.16f)
    }

    @Test
    fun `labels swapped (hands crossed in the data) still work`() {
        val (l, r) = TestHands.twoCPair()
        assertNotNull(rec.recognize(r, l, head, null))
    }

    @Test
    fun `C hands opening away from each other are rejected`() {
        val (l, r) = TestHands.twoCPair()
        // Mirror each hand about its own wrist: both now open outwards.
        assertNull(rec.recognize(l.mirrorX(l.wrist.x), r.mirrorX(r.wrist.x), head, null))
    }

    @Test
    fun `moving the hands a little apart makes the circle bigger, far apart breaks it`() {
        val (l, r) = TestHands.twoCPair()
        val base = rec.recognize(l, r, head, null)!!
        val wider = rec.recognize(l.translate(Vec3(-0.015f, 0f, 0f)), r.translate(Vec3(0.015f, 0f, 0f)), head, null)
        assertNotNull(wider)
        // The hole between the fingers: limited by the fingers above and below as well, so it
        // grows less than the spacing, but never shrinks.
        assertTrue("${wider!!.width} vs ${base.width}", wider.width >= base.width - 1e-3f)
        // Same finger curvature 8 cm further apart: the fingers no longer follow one circle.
        assertNull(rec.recognize(l.translate(Vec3(-0.04f, 0f, 0f)), r.translate(Vec3(0.04f, 0f, 0f)), head, null))
        assertNull(rec.recognize(l.translate(Vec3(-0.25f, 0f, 0f)), r.translate(Vec3(0.25f, 0f, 0f)), head, null))
    }

    @Test
    fun `one hand at very different height does not form one circle`() {
        val (l, r) = TestHands.twoCPair()
        assertNull(rec.recognize(l, r.translate(Vec3(0f, 0.08f, 0f)), head, null))
    }

    @Test
    fun `a single C is not a two-hand C`() {
        val (_, r) = TestHands.twoCPair()
        assertNull(rec.recognize(null, r, head, null))
    }
}
