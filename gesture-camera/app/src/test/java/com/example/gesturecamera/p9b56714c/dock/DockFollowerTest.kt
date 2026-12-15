package com.example.gesturecamera.p9b56714c.dock

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.sin
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DockFollowerTest {
    private val dt = 1f / 72f

    /** Forward vector for a yaw in degrees (0 = -Z, positive turns left towards -X). */
    private fun fwd(yawDeg: Float): Triple<Float, Float, Float> {
        val r = (yawDeg * PI / 180).toFloat()
        return Triple(-sin(r), 0f, -cos(r))
    }

    private fun DockFollower.run(yawDeg: Float, seconds: Float, y: Float = 1.6f): DockPose {
        val (fx, fy, fz) = fwd(yawDeg)
        var pose: DockPose? = null
        repeat((seconds / dt).toInt()) { pose = step(0f, y, 0f, fx, fy, fz, dt) }
        return pose!!
    }

    private fun deg(rad: Float) = rad * 180f / PI.toFloat()

    @Test
    fun placesBelowAndInFrontOnFirstSample() {
        val pose = DockFollower().run(0f, dt)
        assertEquals(0f, pose.x, 1e-4f)
        assertTrue("below eye level", pose.y < 1.6f - 0.3f)
        assertTrue("in front (-Z)", pose.z < -0.5f)
        assertTrue("faces up to the eye", pose.tiltRad < 0f)
    }

    @Test
    fun smallTurnsAndShortGlancesDoNotMoveIt() {
        val f = DockFollower()
        f.run(0f, 0.5f)
        assertEquals(0f, deg(f.run(30f, 3f).yawRad), 0.01f)
        // A big glance shorter than the dwell time.
        assertEquals(0f, deg(f.run(80f, 0.8f).yawRad), 0.01f)
        assertEquals(0f, deg(f.run(0f, 1f).yawRad), 0.01f)
    }

    @Test
    fun sustainedTurnRecentresSmoothly() {
        val f = DockFollower()
        f.run(0f, 0.5f)
        val early = f.run(90f, 1.1f)
        assertTrue("barely started", deg(early.yawRad) < 30f)
        val done = f.run(90f, 2f)
        assertEquals(90f, deg(done.yawRad), 2f)
        assertFalse(f.moving)
        assertEquals(1, f.recenters)
    }

    @Test
    fun wrapsAroundBehind() {
        val f = DockFollower()
        f.run(170f, 0.5f)
        val pose = f.run(-170f, 3f)
        // Short way round (20°): below the threshold, so it stays.
        assertEquals(170f, deg(pose.yawRad), 0.01f)
    }

    @Test
    fun dragPlacementIsKeptRelativeToTheHeadingAfterRecentre() {
        val f = DockFollower()
        val start = f.run(0f, 0.5f)
        // Drag 30 cm to the left and 15 cm up; while dragged it faces the eye.
        f.beginDrag()
        f.dragBy(-0.3f, 0.15f, 0f)
        val dragged = f.run(0f, 0.1f)
        assertEquals(start.x - 0.3f, dragged.x, 1e-4f)
        assertEquals(start.y + 0.15f, dragged.y, 1e-4f)
        assertTrue("turned towards the eye (left of centre → positive yaw)", dragged.yawRad > 0f)
        f.endDrag()
        assertTrue(f.userPlaced)
        val dropped = f.run(0f, 0.5f)
        assertEquals(dragged.x, dropped.x, 1e-3f)
        assertEquals(dragged.y, dropped.y, 1e-3f)
        assertEquals(dragged.z, dropped.z, 1e-3f)
        val offsetDeg = deg(dropped.yawRad)

        // Turn 90° right and wait: the dock comes back with the same offset from the new heading.
        val after = f.run(-90f, 4f)
        assertEquals(-90f + offsetDeg, deg(after.yawRad), 2f)
        assertEquals(dropped.y, after.y, 1e-3f)
        assertEquals(1, f.recenters)
    }

    @Test
    fun lookingAtADockPlacedToTheSideDoesNotChaseIt() {
        val f = DockFollower()
        f.run(0f, 0.5f)
        val p = f.run(0f, dt)
        // Move it 60° to the left (same distance, same height).
        f.beginDrag()
        val r = (60f * PI / 180f).toFloat()
        val d = hypot(p.x, p.z)
        f.dragBy(-sin(r) * d - p.x, 0f, -cos(r) * d - p.z)
        f.run(0f, dt)
        f.endDrag()
        val placed = f.run(0f, 0.2f)
        assertEquals(60f, deg(placed.yawRad), 1f)
        // Look at it for a long time: no re-centre.
        val stay = f.run(60f, 5f)
        assertEquals(60f, deg(stay.yawRad), 1f)
        assertEquals(0, f.recenters)
        // Reset goes back to the default placement in front.
        f.resetPlacement()
        assertEquals(0f, deg(f.run(0f, dt).yawRad), 1e-3f)
    }

    @Test
    fun dropDistanceAndPitchAreClamped() {
        val f = DockFollower()
        f.run(0f, 0.5f)
        f.beginDrag()
        f.dragBy(0f, 0f, 5f) // behind the head, very close / far: clamp
        f.run(0f, dt)
        f.endDrag()
        val (_, pitch, dist) = f.placement
        assertTrue(dist in 0.35f..1.6f)
        assertTrue(pitch in -40f..75f)
    }
}
