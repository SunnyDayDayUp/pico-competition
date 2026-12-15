package com.example.gesturecamera.p9b56714c.pro

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ShotSequenceTest {
    /** Polls every [step] ms from [from] to [to]; returns (index, time) of each fired shot. */
    private fun run(seq: ShotSequence, from: Long, to: Long, step: Long = 10): List<Pair<Int, Long>> {
        val out = mutableListOf<Pair<Int, Long>>()
        var t = from
        while (t <= to) {
            seq.poll(t)?.let { out += it to t }
            t += step
        }
        return out
    }

    @Test
    fun noTimerSingleShotFiresImmediately() {
        val seq = ShotSequence(ShotPlan.of(0, 1, 300), startMillis = 1000)
        assertEquals(0, seq.poll(1000))
        assertTrue(seq.finished)
        assertNull(seq.poll(5000))
        assertEquals(0, seq.countdownSeconds(1000))
    }

    @Test
    fun timerThenBurstSpacing() {
        val seq = ShotSequence(ShotPlan.of(3, 3, 300), startMillis = 0)
        val shots = run(seq, 0, 5000)
        assertEquals(listOf(0 to 3000L, 1 to 3300L, 2 to 3600L), shots)
        assertTrue(seq.finished)
    }

    @Test
    fun countdownSecondsAndProgress() {
        val seq = ShotSequence(ShotPlan.of(3, 1, 300), startMillis = 0)
        assertEquals(3, seq.countdownSeconds(0))
        assertEquals(3, seq.countdownSeconds(999))
        assertEquals(2, seq.countdownSeconds(1000))
        assertEquals(1, seq.countdownSeconds(2500))
        assertEquals(0.5f, seq.countdownProgress(1500), 1e-6f)
        assertTrue(seq.countingDown(2999))
        assertEquals(0, seq.poll(3000))
        assertFalse(seq.countingDown(3000))
        assertEquals(0, seq.countdownSeconds(3000))
    }

    @Test
    fun latePollDelaysTheRestInsteadOfBunching() {
        val seq = ShotSequence(ShotPlan.of(0, 3, 300), startMillis = 0)
        assertEquals(0, seq.poll(0))
        // The main thread stalls for 1 s: only one shot comes out, the next keeps the spacing.
        assertEquals(1, seq.poll(1000))
        assertNull(seq.poll(1000))
        assertNull(seq.poll(1299))
        assertEquals(2, seq.poll(1300))
    }

    @Test
    fun cancelStopsEverything() {
        val seq = ShotSequence(ShotPlan.of(10, 5, 300), startMillis = 0)
        assertEquals(10, seq.countdownSeconds(0))
        seq.cancel()
        assertTrue(seq.finished)
        assertNull(seq.poll(20_000))
        assertEquals(0, seq.countdownSeconds(100))
    }

    @Test
    fun planClampsInputs() {
        assertEquals(ShotPlan(0, 1, 300), ShotPlan.of(-3, 0, 300))
        assertEquals(ShotPlan.MAX_COUNT, ShotPlan.of(0, 99, 300).count)
        assertEquals(10_000L, ShotPlan.of(10, 1, 300).timerMillis)
    }
}
