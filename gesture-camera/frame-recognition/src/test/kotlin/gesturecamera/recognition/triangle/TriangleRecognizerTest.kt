package gesturecamera.recognition.triangle

import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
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

class TriangleRecognizerTest {
    private val rec = TriangleRecognizer()
    private val head = HeadPose.ORIGIN
    private val center = Vec3(0f, 0f, -0.4f)

    @Test
    fun `index tips together and thumbs collinear give an apex-up triangle`() {
        val (l, r) = TestHands.trianglePair(center)
        val f = rec.recognize(l, r, head, null)
        assertNotNull(f)
        f!!
        assertEquals(ShapeKind.TRIANGLE, f.kind)
        assertEquals(1f, f.up.y, 1e-4f)
        assertEquals(0f, f.tiltDeg, 1e-4f)
        // Apex just below the touching index tips, base just above the thumb tips (inset).
        val apex = f.center + f.up * (f.height / 2)
        val base = f.center - f.up * (f.height / 2)
        val idx = (l.indexTip + r.indexTip) / 2f
        val thb = (l.thumbTip + r.thumbTip) / 2f
        assertTrue(apex.y / -apex.z < idx.y / -idx.z)
        assertTrue(base.y / -base.z > thb.y / -thb.z)
        // Shrinking a triangle by half a finger takes ~25% off its height (the apex moves most).
        val tipSpan = idx.y / -idx.z - thb.y / -thb.z
        assertTrue(f.height / -f.center.z in (0.6f * tipSpan)..tipSpan)
        assertEquals(0f, f.center.x, 1e-3f)
    }

    @Test
    fun `thumbs meeting in a V give a diamond`() {
        val (l, r) = TestHands.trianglePair(center, vee = true)
        val f = rec.recognize(l, r, head, null)!!
        assertEquals(ShapeKind.DIAMOND, f.kind)
        assertTrue(f.height > f.width)
    }

    @Test
    fun `upside-down hands give an apex-down triangle, reported as level`() {
        val (l, r) = TestHands.trianglePair(center)
        val f = rec.recognize(l.rollZ(180f, center), r.rollZ(180f, center), head, null)!!
        assertEquals(ShapeKind.TRIANGLE, f.kind)
        assertEquals(-1f, f.up.y, 1e-4f)
        assertEquals(0f, f.tiltDeg, 1e-4f)
    }

    @Test
    fun `tilt policy - slight tilt snaps level, clear tilt is kept`() {
        val (l, r) = TestHands.trianglePair(center)
        assertEquals(0f, rec.recognize(l.rollZ(8f, center), r.rollZ(8f, center), head, null)!!.tiltDeg, 1e-4f)
        assertEquals(25f, rec.recognize(l.rollZ(25f, center), r.rollZ(25f, center), head, null)!!.tiltDeg, 0.5f)
    }

    @Test
    fun `fingertips not touching is not a triangle`() {
        val (l, r) = TestHands.trianglePair(center)
        assertNull(rec.recognize(l.translate(Vec3(-0.02f, 0f, 0f)), r.translate(Vec3(0.02f, 0f, 0f)), head, null))
    }

    @Test
    fun `touch hysteresis`() {
        // Tips 3.6 cm apart: rejected on enter (3.0), kept on exit (4.5).
        val (l, r) = TestHands.trianglePair(center)
        val l2 = l.translate(Vec3(-0.012f, 0f, 0f))
        val r2 = r.translate(Vec3(0.012f, 0f, 0f))
        assertNull(rec.recognize(l2, r2, head, null))
        val prev = ShapeFrame(center, Vec3(1f, 0f, 0f), Vec3.UP, Vec3(0f, 0f, 1f), 0.1f, 0.1f, kind = ShapeKind.TRIANGLE)
        assertNotNull(rec.recognize(l2, r2, head, prev))
    }

    @Test
    fun `heart hands (hooked index fingers) are not a triangle`() {
        val (l, r) = TestHands.heartPair(center)
        assertNull(rec.recognize(l, r, head, null))
    }
}
