package gesturecamera.recognition.cshape

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.TestHands
import gesturecamera.recognition.TestHands.mirrorX
import gesturecamera.recognition.Vec3
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class CShapeRecognizerTest {
    private val o = Vec3(0.03f, -0.05f, -0.4f)
    private val rec = CShapeRecognizer()
    private val c = TestHands.build(TestHands.C, TestHands.thumbSideToViewer(o))

    private fun run(l: HandJoints?, r: HandJoints?) = rec.recognize(l, r, HeadPose.ORIGIN, null)

    @Test
    fun `C gives a circle through thumb tip, index tip and web`() {
        val f = run(null, c)
        assertNotNull(f)
        f!!
        assertEquals(ShapeKind.CIRCLE, f.kind)
        // Centre inside the C: left of the web (the C opens to image-left for a right hand here),
        // between the thumb tip and the index tip vertically.
        val web = (c.thumbProximal + c.indexProximal) / 2f
        assertTrue(f.center.x / -f.center.z < web.x / -web.z)
        assertTrue(f.center.y / -f.center.z in (c.thumbProximal.y / -c.thumbProximal.z)..(c.indexTip.y / -c.indexTip.z))
        assertTrue("diameter ${f.width}", f.width in 0.04f..0.09f)
    }

    @Test
    fun `left-hand C works too`() {
        assertNotNull(run(c.mirrorX(), null))
    }

    @Test
    fun `an L shown side-on is not a C (straight index)`() {
        assertNull(run(null, TestHands.build(TestHands.lPose(), TestHands.thumbSideToViewer(o))))
        assertNull(run(null, TestHands.build(TestHands.lPose(), TestHands.facingAway(o))))
    }

    @Test
    fun `OK (touching tips) is not a C`() {
        assertNull(run(null, TestHands.build(TestHands.OK, TestHands.thumbSideToViewer(o))))
    }

    @Test
    fun `relaxed hand is not a C`() {
        assertNull(run(null, TestHands.build(TestHands.RELAXED, TestHands.facingAway(o))))
        assertNull(run(null, TestHands.build(TestHands.RELAXED, TestHands.thumbSideToViewer(o))))
    }

    @Test
    fun `C seen from the back is rejected`() {
        assertNull(run(null, TestHands.build(TestHands.C, TestHands.facingAway(o))))
    }

    @Test
    fun `silent while the other hand forms a C too (two-hand C or heart being formed)`() {
        val other = TestHands.build(TestHands.C, TestHands.thumbSideToViewer(Vec3(-0.15f, -0.05f, -0.4f))).mirrorX(-0.15f)
        assertNull(run(other, c))
    }
}
