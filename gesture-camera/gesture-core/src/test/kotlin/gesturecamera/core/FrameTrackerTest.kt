package gesturecamera.core

import gesturecamera.core.TestFrames.STEP
import gesturecamera.core.TestFrames.lHands
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.Vec3
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.random.Random

/** Viewer at the origin looking down -Z; hands ~40 cm in front. */
class FrameTrackerTest {
    private val head = HeadPose.ORIGIN

    /** Feeds the still default frame from [from] to [to] (inclusive) and returns the first LOCKED time, or null. */
    private fun FrameTracker.holdStill(from: Long, to: Long): Long? {
        val (l, r) = lHands()
        var lockedAt: Long? = null
        var t = from
        while (t <= to) {
            update(l, r, head, t)
            if (state == FrameState.LOCKED && lockedAt == null) lockedAt = t
            t += STEP
        }
        return lockedAt
    }

    @Test
    fun `steady hold fills the aim progress and locks after about a second`() {
        val tracker = FrameTracker()
        val (l, r) = lHands()
        assertTrue(tracker.update(l, r, head, nowMillis = 0))
        assertEquals(FrameState.PREVIEW, tracker.state)
        assertEquals(0f, tracker.aimProgress, 0f)

        // The old 300 ms hold no longer locks.
        tracker.holdStill(STEP, 320)
        assertEquals(FrameState.PREVIEW, tracker.state)
        assertTrue(tracker.aimProgress in 0.05f..0.4f)

        val lockedAt = tracker.holdStill(320 + STEP, 2000)!!
        // Window warm-up (≈180 ms) + aimMillis (800 ms).
        assertTrue("locked at $lockedAt", lockedAt in 900L..1150L)
        assertEquals(1f, tracker.aimProgress, 0f)
    }

    @Test
    fun `lock survives a short dropout and resets after a long one`() {
        val tracker = FrameTracker()
        tracker.holdStill(0, 1300)
        assertEquals(FrameState.LOCKED, tracker.state)
        tracker.update(null, null, head, nowMillis = 1360)
        assertEquals(FrameState.LOCKED, tracker.state)
        tracker.update(null, null, head, nowMillis = 1600)
        assertEquals(FrameState.IDLE, tracker.state)
        assertNull(tracker.frame)
        assertEquals(0f, tracker.aimProgress, 0f)
    }

    @Test
    fun `jitter within tolerance still locks`() {
        val tracker = FrameTracker()
        val random = Random(42)
        var lockedAt: Long? = null
        var t = 0L
        while (t <= 2000 && lockedAt == null) {
            // ±3 mm per joint per sample: well above real PICO tracking noise.
            val (l, r) = lHands(jitter = 0.003f, random = random)
            tracker.update(l, r, head, t)
            if (tracker.state == FrameState.LOCKED) lockedAt = t
            t += STEP
        }
        assertTrue("locked at $lockedAt", lockedAt != null && lockedAt <= 1400)
    }

    @Test
    fun `slowly growing frame does not lock`() {
        val tracker = FrameTracker()
        // Hands slowly moving apart: +8% size per second (the real-headset log was 75–200%/s).
        // Slow enough to pass the rate gate, so this exercises the drift bound.
        var t = 0L
        while (t <= 4000) {
            val k = kotlin.math.exp(0.08f * t / 1000f)
            val (l, r) = lHands(halfW = 0.10f * k, halfH = 0.06f * k)
            tracker.update(l, r, head, t)
            assertEquals("t=$t", FrameState.PREVIEW, tracker.state)
            t += STEP
        }
    }

    @Test
    fun `quickly resizing frame does not lock and keeps the progress at zero`() {
        val tracker = FrameTracker()
        var t = 0L
        while (t <= 1500) {
            // Circle-like growth seen on the headset: 5 → 16 cm in ≈0.6 s, here back and forth.
            // (Large enough at its smallest that the inner frame, clear of the fingers, still exists.)
            val k = 1f + 0.5f * kotlin.math.sin(t / 300f)
            val (l, r) = lHands(halfW = 0.12f * k, halfH = 0.08f * k)
            tracker.update(l, r, head, t)
            assertEquals("t=$t", FrameState.PREVIEW, tracker.state)
            t += STEP
        }
        assertTrue(tracker.aimProgress < 0.1f)
    }

    @Test
    fun `adjusting rewinds the progress and the lock needs a fresh steady period`() {
        val tracker = FrameTracker()
        tracker.holdStill(0, 640)
        val before = tracker.aimProgress
        assertTrue("progress $before", before > 0.4f)

        // Move the frame 6 cm to the right over 200 ms (an adjustment).
        var t = 640L + STEP
        while (t <= 840) {
            val dx = 0.06f * (t - 640) / 200f
            val (l, r) = lHands(cx = dx)
            tracker.update(l, r, head, t)
            t += STEP
        }
        assertEquals(0f, tracker.aimProgress, 0.05f)

        // Hold the new position: locks only after another full aim period.
        val (l, r) = lHands(cx = 0.06f)
        var lockedAt: Long? = null
        while (t <= 3000 && lockedAt == null) {
            tracker.update(l, r, head, t)
            if (tracker.state == FrameState.LOCKED) lockedAt = t
            t += STEP
        }
        assertTrue("locked at $lockedAt", lockedAt != null && lockedAt - 840 >= 800)
    }

    @Test
    fun `a single glitch only drains a little progress`() {
        val tracker = FrameTracker()
        tracker.holdStill(0, 800)
        val before = tracker.aimProgress
        // One sample 1.5 cm off (tracking glitch), then still again.
        val (gl, gr) = lHands(cx = 0.015f)
        tracker.update(gl, gr, head, 800 + STEP)
        tracker.holdStill(800 + 2 * STEP, 800 + 6 * STEP)
        assertTrue("before=$before after=${tracker.aimProgress}", tracker.aimProgress > before - 0.3f)
    }

    @Test
    fun `turning the head slightly does not restart a world-fixed frame`() {
        val tracker = FrameTracker()
        val (l, r) = lHands()
        var t = 0L
        var lockedAt: Long? = null
        while (t <= 2000 && lockedAt == null) {
            // Head yaws at 1°/s; hands stay put in the world.
            val yaw = Math.toRadians(1.0 * t / 1000.0)
            val fwd = Vec3(kotlin.math.sin(yaw).toFloat(), 0f, -kotlin.math.cos(yaw).toFloat())
            tracker.update(l, r, HeadPose(Vec3.ZERO, fwd, Vec3.UP), t)
            if (tracker.state == FrameState.LOCKED) lockedAt = t
            t += STEP
        }
        assertTrue("locked at $lockedAt", lockedAt != null)
    }
}
