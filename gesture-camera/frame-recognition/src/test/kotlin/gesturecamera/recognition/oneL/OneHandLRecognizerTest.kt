package gesturecamera.recognition.oneL

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.TestHands
import gesturecamera.recognition.TestHands.mirrorX
import gesturecamera.recognition.TestHands.rollZ
import gesturecamera.recognition.Vec3
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Viewer at the origin looking down -Z; the hand ~40 cm away. */
class OneHandLRecognizerTest {
    private val o = Vec3(0.05f, -0.05f, -0.4f)
    private val rec = OneHandLRecognizer()
    private val anyPrev = ShapeFrame(Vec3.ZERO, Vec3(1f, 0f, 0f), Vec3.UP, Vec3(0f, 0f, 1f), 0.1f, 0.1f)

    private fun lHand(angle: Float = 85f) = TestHands.build(TestHands.lPose(angle), TestHands.facingAway(o))

    private fun run(l: HandJoints?, r: HandJoints?, prev: ShapeFrame? = null) = rec.recognize(l, r, HeadPose.ORIGIN, prev)

    @Test
    fun `right-hand L gives a 3-2 portrait rectangle opening up and towards the thumb`() {
        val h = lHand()
        val f = run(null, h)
        assertNotNull(f)
        f!!
        assertEquals(ShapeKind.RECT, f.kind)
        assertEquals(1.5f, f.height / f.width, 1e-3f) // index (vertical) is the longer finger → portrait
        assertEquals(0f, f.tiltDeg, 1e-4f)
        assertEquals(1f, f.normal.z, 1e-4f)
        // The rectangle lies up-left of the corner: index points up, thumb points left.
        val corner = (h.thumbProximal + h.indexProximal) / 2f
        assertTrue(f.center.x < corner.x - f.width / 2 * 0.8f)
        assertTrue(f.center.y > corner.y)
        // Size rule: long side = what the index actually spans above the thumb's inner edge
        // (~9–10 cm here), never beyond the fingertip.
        assertTrue("height ${f.height}", f.height in 0.07f..0.12f)
        val top = (f.center.y + f.height / 2f) / -f.center.z
        assertTrue("top $top above the index tip", top <= h.indexTip.y / -h.indexTip.z + 1e-3f)
    }

    @Test
    fun `left hand works the same way, mirrored`() {
        val f = run(lHand().mirrorX(), null)!!
        assertTrue(f.center.x > -o.x)
        assertEquals(1.5f, f.height / f.width, 1e-3f)
    }

    @Test
    fun `index pointing sideways gives a landscape rectangle`() {
        // Rolled -90°: index points right, thumb points up.
        val f = run(null, lHand().rollZ(-90f, o))!!
        assertEquals(1.5f, f.width / f.height, 1e-3f)
        assertEquals(0f, f.tiltDeg, 1e-4f)
    }

    @Test
    fun `narrow L angles measured on real hands are accepted`() {
        assertNotNull(run(null, lHand(55f)))
        assertNotNull(run(null, lHand(120f)))
    }

    @Test
    fun `hysteresis keeps a closing L alive`() {
        assertNull(run(null, lHand(40f)))
        assertNotNull(run(null, lHand(40f), prev = anyPrev))
    }

    @Test
    fun `tilt follows the policy`() {
        assertEquals(0f, run(null, lHand().rollZ(10f, o))!!.tiltDeg, 1e-4f)
        assertEquals(25f, run(null, lHand().rollZ(25f, o))!!.tiltDeg, 1.5f)
    }

    @Test
    fun `open palm, pointing, fist and relaxed hands are not an L`() {
        for (pose in listOf(TestHands.OPEN, TestHands.POINTING, TestHands.FIST, TestHands.RELAXED)) {
            assertNull(run(null, TestHands.build(pose, TestHands.facingAway(o))))
        }
    }

    @Test
    fun `an L seen edge-on is rejected`() {
        assertNull(run(null, TestHands.build(TestHands.lPose(), TestHands.thumbSideToViewer(o))))
    }

    @Test
    fun `curved index (a C) is not an L`() {
        val c = TestHands.build(TestHands.C, TestHands.facingAway(o))
        assertNull(run(null, c))
    }

    @Test
    fun `silent while the other hand also forms an L (two-hand L being formed)`() {
        val other = lHand().mirrorX()
        assertNull(run(other, lHand()))
        // A fist or open hand elsewhere does not block it.
        val fist = TestHands.build(TestHands.FIST, TestHands.facingAway(Vec3(-0.15f, -0.1f, -0.4f)), left = true)
        assertNotNull(run(fist, lHand()))
    }

    @Test
    fun `legacy six-joint hands are ignored`() {
        val h = lHand()
        val legacy = HandJoints(h.thumbProximal, h.thumbDistal, h.thumbTip, h.indexProximal, h.indexIntermediate, h.indexTip)
        assertNull(run(null, legacy))
    }

    @Test
    fun `too far away is rejected`() {
        val far = TestHands.build(TestHands.lPose(), TestHands.facingAway(Vec3(0.05f, -0.05f, -0.9f)))
        assertNull(run(null, far))
    }
}
