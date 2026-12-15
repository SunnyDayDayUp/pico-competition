package com.example.gesturecamera.p9b56714c.pro

import kotlin.math.ceil

/** What one shutter press asks for: self-timer delay, burst size and burst spacing. */
data class ShotPlan(val timerMillis: Long, val count: Int, val intervalMillis: Long) {
    init {
        require(timerMillis >= 0) { "timer must be >= 0" }
        require(count >= 1) { "count must be >= 1" }
        require(intervalMillis >= 0) { "interval must be >= 0" }
    }

    companion object {
        /** Burst sizes beyond this are clamped (each shot reads back a full camera frame). */
        const val MAX_COUNT = 10

        fun of(timerSeconds: Int, burstCount: Int, intervalMillis: Long) =
            ShotPlan(maxOf(0, timerSeconds) * 1000L, burstCount.coerceIn(1, MAX_COUNT), intervalMillis)
    }
}

/**
 * Timeline of one shutter press (self-timer, then a burst), as a pure state machine driven by
 * [poll] with the caller's clock, so it is unit-tested without Android.
 *
 * The first shot is due [ShotPlan.timerMillis] after [startMillis]; each further shot
 * [ShotPlan.intervalMillis] after the previous shot *actually fired*, so a late poll delays the
 * rest of the burst instead of firing several shots at once.
 */
class ShotSequence(val plan: ShotPlan, val startMillis: Long) {
    /** Shots fired so far. */
    var fired = 0
        private set

    var cancelled = false
        private set

    private var nextAt = startMillis + plan.timerMillis

    val finished: Boolean
        get() = cancelled || fired >= plan.count

    /** Index (0-based) of the shot to fire now, or null; a returned shot counts as fired. */
    fun poll(nowMillis: Long): Int? {
        if (finished || nowMillis < nextAt) return null
        val i = fired
        fired++
        nextAt = nowMillis + plan.intervalMillis
        return i
    }

    /** Milliseconds until the next shot (0 when due or finished). */
    fun untilNextMillis(nowMillis: Long): Long = if (finished) 0L else maxOf(0L, nextAt - nowMillis)

    /** True while the self-timer runs (before the first shot). */
    fun countingDown(nowMillis: Long): Boolean = !finished && fired == 0 && nowMillis < nextAt

    /** Whole seconds left on the self-timer, rounded up (3, 2, 1); 0 once it has run out. */
    fun countdownSeconds(nowMillis: Long): Int =
        if (!countingDown(nowMillis)) 0 else ceil(untilNextMillis(nowMillis) / 1000.0).toInt()

    /** 0..1 elapsed fraction of the self-timer (1 without a timer or once it has run out). */
    fun countdownProgress(nowMillis: Long): Float =
        if (plan.timerMillis <= 0L || !countingDown(nowMillis)) 1f
        else ((nowMillis - startMillis).toFloat() / plan.timerMillis).coerceIn(0f, 1f)

    fun cancel() {
        cancelled = true
    }
}
