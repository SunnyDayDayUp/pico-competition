package gesturecamera.recognition.heart

import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.TestHands
import gesturecamera.recognition.TestHands.rollZ
import gesturecamera.recognition.TestHands.translate
import gesturecamera.recognition.Vec3
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class HeartRecognizerTest {
    private val rec = HeartRecognizer()
    private val head = HeadPose.ORIGIN
    private val center = Vec3(0.01f, 0.02f, -0.4f)

    @Test
    fun `heart hands give an upright heart between dip and bottom point`() {
        val (l, r) = TestHands.heartPair(center)
        val f = rec.recognize(l, r, head, null)
        assertNotNull(f)
        f!!
        assertEquals(ShapeKind.HEART, f.kind)
        assertEquals(1f, f.up.y, 1e-4f)
        assertEquals(center.x / 0.4f, f.center.x / -f.center.z, 2e-3f)
        // The outline's bottom point sits just above the thumb tips (inset), below the dip.
        val bottom = f.center - f.up * (f.height / 2)
        val thumbs = (l.thumbTip + r.thumbTip) / 2f
        val dip = (l.indexTip + r.indexTip) / 2f
        assertTrue(bottom.y / -bottom.z > thumbs.y / -thumbs.z)
        assertTrue(bottom.y / -bottom.z < dip.y / -dip.z)
        assertTrue(f.width > 0.05f)
    }

    @Test
    fun `clearly tilted heart tilts`() {
        val (l, r) = TestHands.heartPair(center)
        val f = rec.recognize(l.rollZ(20f, center), r.rollZ(20f, center), head, null)!!
        assertEquals(20f, f.tiltDeg, 1f)
    }

    @Test
    fun `can be switched off`() {
        val (l, r) = TestHands.heartPair(center)
        assertNull(HeartRecognizer(HeartConfig(enabled = false)).recognize(l, r, head, null))
    }

    @Test
    fun `hands apart are not a heart`() {
        val (l, r) = TestHands.heartPair(center)
        assertNull(rec.recognize(l.translate(Vec3(-0.03f, 0f, 0f)), r.translate(Vec3(0.03f, 0f, 0f)), head, null))
    }

    @Test
    fun `triangle and two-hand C are not hearts`() {
        val (tl, tr) = TestHands.trianglePair(center)
        assertNull(rec.recognize(tl, tr, head, null))
        val (cl, cr) = TestHands.twoCPair(center)
        assertNull(rec.recognize(cl, cr, head, null))
    }

    @Test
    fun `upside-down heart is rejected`() {
        val (l, r) = TestHands.heartPair(center)
        assertNull(rec.recognize(l.rollZ(180f, center), r.rollZ(180f, center), head, null))
    }
}
