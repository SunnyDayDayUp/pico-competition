package gesturecamera.core.card

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.Vec3
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Cable release: grab the button with a pinch, fire with a thumb press onto the side of the
 * index finger, drop by opening the hand; plus the poke depth window, UI zones and uiBusy.
 */
class CableReleaseTest {
    private val head = HeadPose.ORIGIN

    private enum class Pose { PINCH, PRESS, UP, REST, OPEN }

    /**
     * A full 21-joint right hand, palm facing the viewer (+Z), fingers pointing up (+Y), thumb on
     * the -X side. Index knuckle (INDEX_PROXIMAL) at [base]. Phalanges: proximal 4 cm, middle
     * 2.5 cm, distal 2 cm.
     */
    private fun hand(base: Vec3, pose: Pose, sideGap: Float = 0.012f): HandJoints {
        val straight = pose == Pose.OPEN || pose == Pose.UP
        fun finger(dx: Float): List<Vec3> {
            val mcp = base + Vec3(dx, if (dx == 0f) 0f else -0.004f, 0f)
            val pip = mcp + Vec3(0f, 0.04f, 0f)
            // Curled fingers (not index) bend towards the palm (-Z) for every pose but OPEN / UP.
            val dip = if (straight || dx == 0f) pip + Vec3(0f, 0.025f, 0f) else pip + Vec3(0f, 0.012f, -0.022f)
            val tip = if (straight || dx == 0f) dip + Vec3(0f, 0.02f, 0f) else dip + Vec3(0f, -0.005f, -0.018f)
            return listOf(mcp, pip, dip, tip)
        }
        val index = finger(0f)
        val middle = finger(0.02f)
        val ring = finger(0.04f)
        val little = finger(0.06f)
        val midPhalanx = (index[1] + index[2]) / 2f
        val thumbTip = when (pose) {
            Pose.PINCH -> index[3] + Vec3(-0.006f, 0f, 0f)
            Pose.PRESS -> midPhalanx + Vec3(-sideGap, 0f, 0f)
            Pose.REST -> midPhalanx + Vec3(-0.019f, 0f, 0f)
            Pose.UP -> midPhalanx + Vec3(-0.045f, 0.01f, 0f)
            Pose.OPEN -> base + Vec3(-0.07f, -0.01f, 0f)
        }
        val wrist = base + Vec3(0.03f, -0.09f, 0f)
        val thumbMeta = base + Vec3(-0.02f, -0.07f, 0f)
        val thumbProx = base + Vec3(-0.035f, -0.045f, 0f)
        val thumbDistal = (thumbProx + thumbTip) / 2f
        return HandJoints.fromMediaPipeOrder(
            listOf(wrist, thumbMeta, thumbProx, thumbDistal, thumbTip) + index + middle + ring + little
        )
    }

    /** Places the hand so its pinch point (thumb/index tip midpoint) is at [p]. */
    private fun handAtPinch(p: Vec3, pose: Pose, sideGap: Float = 0.012f): HandJoints {
        val probe = hand(Vec3.ZERO, Pose.PINCH)
        val offset = p - (probe.thumbTip + probe.indexTip) / 2f
        return hand(offset, pose, sideGap)
    }

    // --- pure geometry / state machine --------------------------------------------------------

    @Test
    fun `side distance measures thumb to index side and is null at the fingertip`() {
        val press = hand(Vec3.ZERO, Pose.PRESS)
        assertEquals(0.012f, CableHand.thumbSideDistance(press, 0.85f)!!, 1e-4f)
        assertNull(CableHand.thumbSideDistance(hand(Vec3.ZERO, Pose.PINCH), 0.85f))
        assertTrue(CableHand.isOpen(hand(Vec3.ZERO, Pose.OPEN), CableHoldConfig()))
        assertFalse(CableHand.isOpen(hand(Vec3.ZERO, Pose.PINCH), CableHoldConfig()))
        assertFalse(CableHand.isOpen(hand(Vec3.ZERO, Pose.PRESS), CableHoldConfig()))
        // Grip sits on the thumb side (-X) of the middle phalanx and faces that way.
        val g = CableHand.grip(press, CableHoldConfig())
        assertTrue(g.center.x < 0f)
        assertEquals(-1f, g.normal.x, 1e-3f)
    }

    @Test
    fun `thumb press fires after the hold time, once, and re-arms only after lifting`() {
        val tp = ThumbPress()
        val base = Vec3.ZERO
        assertFalse(tp.update(hand(base, Pose.PINCH), 0).fired) // at the tip → armed
        assertFalse(tp.update(hand(base, Pose.PRESS), 20).fired)
        assertTrue(tp.update(hand(base, Pose.PRESS), 60).pressed)
        assertFalse(tp.update(hand(base, Pose.PRESS), 90).fired) // 70 ms
        assertTrue(tp.update(hand(base, Pose.PRESS), 100).fired) // 80 ms
        for (t in 120L..1500L step 20L) assertFalse(tp.update(hand(base, Pose.PRESS), t).fired)
        // Into the hysteresis band (1.9 cm) and back down: still not re-armed.
        for (t in 1520L..1700L step 20L) tp.update(hand(base, Pose.REST), t)
        for (t in 1720L..1900L step 20L) assertFalse(tp.update(hand(base, Pose.PRESS), t).fired)
        // Lift (≥ 2.3 cm), then press again → fires.
        tp.update(hand(base, Pose.UP), 1920)
        val again = (1940L..2100L step 20L).map { tp.update(hand(base, Pose.PRESS), it).fired }
        assertEquals(1, again.count { it })
    }

    @Test
    fun `resting thumb in the hysteresis band and short taps never fire`() {
        val tp = ThumbPress()
        tp.update(hand(Vec3.ZERO, Pose.UP), 0)
        for (t in 20L..2000L step 20L) assertFalse(tp.update(hand(Vec3.ZERO, Pose.REST), t).fired)
        // 60 ms touch below the press distance, then up.
        tp.update(hand(Vec3.ZERO, Pose.UP), 2020)
        tp.update(hand(Vec3.ZERO, Pose.PRESS), 2040)
        assertFalse(tp.update(hand(Vec3.ZERO, Pose.PRESS), 2100).fired)
        assertFalse(tp.update(hand(Vec3.ZERO, Pose.UP), 2110).fired)
    }

    @Test
    fun `press just above the down distance does not fire`() {
        val tp = ThumbPress()
        tp.update(hand(Vec3.ZERO, Pose.UP), 0)
        for (t in 20L..1000L step 20L) assertFalse(tp.update(hand(Vec3.ZERO, Pose.PRESS, sideGap = 0.0175f), t).fired)
    }

    // --- controller ---------------------------------------------------------------------------

    @Test
    fun `pinch on the hanging button grabs it, thumb press fires, open hand drops it`() {
        val c = CardController()
        val hanging = c.update(null, null, head, 0).button
        val grab = c.update(null, handAtPinch(hanging, Pose.PINCH), head, 20)
        assertEquals(Hand.RIGHT, grab.buttonHeldBy)
        assertEquals(CardGrab.NONE, grab.grab) // never a card drag
        assertTrue(grab.events.any { it is CardEvent.CableGrab })

        // Move the hand away: the button follows it (sits beside the index middle phalanx).
        val away = hanging + Vec3(0.1f, -0.1f, 0.1f)
        var out = c.update(null, handAtPinch(away, Pose.PINCH), head, 40)
        assertTrue((out.button - hanging).length() > 0.08f)
        assertEquals(-1f, out.buttonNormal.x, 1e-3f)

        // Thumb onto the side of the index finger for 80 ms → one shot.
        val shots = (60L..300L step 20L).map { c.update(null, handAtPinch(away, Pose.PRESS), head, it) }
        assertEquals(1, shots.count { it.capture != null })
        assertTrue(shots.first { it.capture != null }.events.any { it is CardEvent.Press && it.source == "cable" })
        assertTrue(shots.last().pressed)

        // Opening the hand for 200 ms drops the button back under the card.
        out = c.update(null, handAtPinch(away, Pose.OPEN), head, 320)
        assertEquals(Hand.RIGHT, out.buttonHeldBy)
        out = c.update(null, handAtPinch(away, Pose.OPEN), head, 540)
        assertNull(out.buttonHeldBy)
        assertTrue(out.events.any { it is CardEvent.CableDrop && it.reason == "open" })
        assertEquals(hanging.y, out.button.y, 1e-4f)
    }

    @Test
    fun `holding hand cannot grab the card and a lost hand drops after the timeout`() {
        val c = CardController()
        val hanging = c.update(null, null, head, 0).button
        c.update(null, handAtPinch(hanging, Pose.PINCH), head, 20)
        // Unpinch, then pinch on the card centre with the holding hand: ignored.
        c.update(null, handAtPinch(hanging, Pose.UP), head, 40)
        val onCard = c.update(null, handAtPinch(Vec3(0f, 0.02f, -0.5f), Pose.PINCH), head, 60)
        assertEquals(CardGrab.NONE, onCard.grab)
        assertEquals(Hand.RIGHT, onCard.buttonHeldBy)
        // Tracking lost: kept for 700 ms, then dropped.
        assertEquals(Hand.RIGHT, c.update(null, null, head, 600).buttonHeldBy)
        val lost = c.update(null, null, head, 1300)
        assertNull(lost.buttonHeldBy)
        assertTrue(lost.events.any { it is CardEvent.CableDrop && it.reason == "lost" })
    }

    @Test
    fun `pinch lined up in front of the button grabs it, far off it does not`() {
        val c = CardController()
        val hanging = c.update(null, null, head, 0).button
        // 12 cm towards the eye along the line of sight, as users did on the device.
        val front = hanging * ((hanging.length() - 0.12f) / hanging.length())
        assertEquals(Hand.RIGHT, c.update(null, handAtPinch(front, Pose.PINCH), head, 20).buttonHeldBy)

        val c2 = CardController()
        c2.update(null, null, head, 0)
        assertNull(c2.update(null, handAtPinch(hanging + Vec3(0.08f, 0f, 0f), Pose.PINCH), head, 20).buttonHeldBy)
    }

    @Test
    fun `poke needs the thumb within the depth window and not right after a pinch`() {
        val c = CardController()
        val b = c.update(null, null, head, 0).button
        // Thumb 9 cm in front of the button, lined up in view: no shot.
        val front = b * ((b.length() - 0.09f) / b.length())
        for (t in 20L..600L step 20L) assertNull(c.update(null, handAtThumb(front), head, t).capture)
        // Thumb at the button: fires.
        val hits = (620L..900L step 20L).map { c.update(null, handAtThumb(b), head, it) }
        assertEquals(1, hits.count { it.capture != null })
    }

    @Test
    fun `ui zones and ui drag block grabs`() {
        val c = CardController()
        c.update(null, null, head, 0)
        val onCard = Vec3(0f, 0.02f, -0.5f)
        val zone = UiZone(onCard, 0.02f)
        assertEquals(CardGrab.NONE, c.update(null, handAtPinch(onCard, Pose.PINCH), head, 20, uiZones = listOf(zone)).grab)

        val c2 = CardController()
        c2.update(null, null, head, 0)
        assertEquals(CardGrab.DRAG, c2.update(null, handAtPinch(onCard, Pose.PINCH), head, 20).grab)
        // A UI drag starts (system gesture): the card grab ends and the pinch stays ignored.
        val busy = c2.update(null, handAtPinch(onCard, Pose.PINCH), head, 40, uiBusy = true)
        assertEquals(CardGrab.NONE, busy.grab)
        assertEquals(CardGrab.NONE, c2.update(null, handAtPinch(onCard + Vec3(0.05f, 0f, 0f), Pose.PINCH), head, 60).grab)
        // No shutter while busy, even from the UI request.
        val b = busy.button
        for (t in 80L..400L step 20L) assertNull(c2.update(handAtThumb(b), null, head, t, uiBusy = true).capture)
    }

    /** An open hand (not pinching) with its thumb tip at [tip]. */
    private fun handAtThumb(tip: Vec3): HandJoints {
        val probe = hand(Vec3.ZERO, Pose.OPEN)
        return hand(tip - probe.thumbTip, Pose.OPEN)
    }
}
