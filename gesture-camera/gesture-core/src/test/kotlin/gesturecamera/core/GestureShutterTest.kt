package gesturecamera.core

import gesturecamera.core.TestFrames.STEP
import gesturecamera.core.TestFrames.lHands
import gesturecamera.recognition.HeadPose
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class GestureShutterTest {
    private val head = HeadPose.ORIGIN
    private val still = lHands()

    /** Holds the default frame still until the countdown starts; returns (time, output). */
    private fun GestureShutter.aimUntilLocked(from: Long = 0): Pair<Long, ShutterOutput> {
        var t = from
        var lastAim = -1f
        while (t <= from + 3000) {
            val out = update(still.first, still.second, head, t)
            if (out.phase == ShutterPhase.COUNTDOWN) return t to out
            assertEquals(ShutterPhase.TRACKING, out.phase)
            assertTrue("aim must not go backwards while still", out.aimProgress >= lastAim)
            lastAim = out.aimProgress
            t += STEP
        }
        error("never locked")
    }

    @Test
    fun `aim then countdown fires exactly one capture even if hands are lowered`() {
        val shutter = GestureShutter()
        val (t0, locked) = shutter.aimUntilLocked()
        assertTrue("locked at $t0", t0 in 900L..1150L)
        assertNotNull(locked.frame)
        assertEquals(1f, locked.aimProgress, 0f)

        // Hands lowered during countdown: frame stays frozen, no cancel.
        val mid = shutter.update(null, null, head, t0 + 250)
        assertEquals(ShutterPhase.COUNTDOWN, mid.phase)
        assertEquals(0.5f, mid.countdownProgress, 1e-3f)
        assertEquals(locked.frame, mid.frame)
        assertNull(mid.capture)

        val fire = shutter.update(null, null, head, t0 + 500)
        assertEquals(ShutterPhase.COOLDOWN, fire.phase)
        assertEquals(locked.frame, fire.capture)

        // No second capture during cooldown.
        assertNull(shutter.update(still.first, still.second, head, t0 + 900).capture)
        // After cooldown, still holding the pose: no new frame, no second photo.
        var t = t0 + 1600
        while (t <= t0 + 3200) {
            val held = shutter.update(still.first, still.second, head, t)
            assertEquals(ShutterPhase.REARM, held.phase)
            assertNull(held.capture)
            t += 100
        }
        val lastSeen = t - 100
        // A dropout shorter than 400 ms is not a release.
        assertEquals(ShutterPhase.REARM, shutter.update(null, null, head, lastSeen + 200).phase)
        assertEquals(ShutterPhase.REARM, shutter.update(null, null, head, lastSeen + 350).phase)
        assertEquals(ShutterPhase.TRACKING, shutter.update(null, null, head, lastSeen + 400).phase)
        val again = shutter.update(still.first, still.second, head, lastSeen + 500)
        assertEquals(FrameState.PREVIEW, again.state)
        assertEquals(0f, again.aimProgress, 0f)
    }

    @Test
    fun `lowering the hands while the gesture is still recognised does not cancel`() {
        val shutter = GestureShutter()
        val (t0, locked) = shutter.aimUntilLocked()
        // Hands drop 15 cm over 200 ms while still forming the L, then disappear.
        var t = t0 + STEP
        while (t <= t0 + 200) {
            val (l, r) = lHands(cy = -0.15f * (t - t0) / 200f)
            val out = shutter.update(l, r, head, t)
            assertEquals(ShutterPhase.COUNTDOWN, out.phase)
            t += STEP
        }
        var capture: ShutterOutput? = null
        while (t <= t0 + 600 && capture == null) {
            val out = shutter.update(null, null, head, t)
            assertFalse(out.cancelled)
            if (out.capture != null) capture = out
            t += STEP
        }
        assertEquals(locked.frame, capture?.capture)
    }

    @Test
    fun `a clearly different frame during the countdown cancels without capturing`() {
        val shutter = GestureShutter()
        val (t0, _) = shutter.aimUntilLocked()
        // Still adjusting: the hands spread to a much larger frame.
        val (bl, br) = lHands(halfW = 0.16f, halfH = 0.10f)
        var t = t0 + STEP
        var cancelledAt: Long? = null
        while (t <= t0 + 700) {
            val out = shutter.update(bl, br, head, t)
            assertNull("must not capture", out.capture)
            if (out.cancelled) {
                cancelledAt = t
                assertEquals(ShutterPhase.TRACKING, out.phase)
                assertEquals(FrameState.PREVIEW, out.state)
                assertEquals(0f, out.aimProgress, 0f)
            }
            if (cancelledAt != null) assertEquals(ShutterPhase.TRACKING, out.phase)
            t += STEP
        }
        assertNotNull(cancelledAt)
        // Hold the new frame: aims again and locks on the new region.
        val (t1, relocked) = shutter.aimUntilLockedWith(bl to br, t)
        assertTrue(relocked.frame!!.width > 0.25f)
        assertTrue(t1 > t)
    }

    @Test
    fun `small residual movement during the countdown does not cancel`() {
        val shutter = GestureShutter()
        val (t0, locked) = shutter.aimUntilLocked()
        // 1 cm sideways and 8% bigger: within the cancel tolerance.
        val (l, r) = lHands(cx = 0.01f, halfW = 0.108f, halfH = 0.065f)
        var t = t0 + STEP
        var fired: ShapeFrameHolder? = null
        while (t <= t0 + 600 && fired == null) {
            val out = shutter.update(l, r, head, t)
            assertFalse(out.cancelled)
            if (out.capture != null) fired = ShapeFrameHolder(out)
            t += STEP
        }
        assertEquals(locked.frame, fired?.out?.capture)
    }

    private class ShapeFrameHolder(val out: ShutterOutput)

    private fun GestureShutter.aimUntilLockedWith(hands: Pair<gesturecamera.recognition.HandJoints, gesturecamera.recognition.HandJoints>, from: Long): Pair<Long, ShutterOutput> {
        var t = from
        while (t <= from + 3000) {
            val out = update(hands.first, hands.second, head, t)
            if (out.phase == ShutterPhase.COUNTDOWN) return t to out
            t += STEP
        }
        error("never locked")
    }
}
