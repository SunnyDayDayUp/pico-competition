package gesturecamera.core.card

/**
 * Press detection for the shutter-cable button, in image space. See [CableShutterConfig] for the
 * rule. Pure state machine: the caller supplies the thumb distances to the button.
 */
class CableShutter(private val config: CableShutterConfig = CableShutterConfig()) {
    enum class State {
        /** Waiting for a thumb. */
        READY,

        /** A thumb is on the button; fires after [CableShutterConfig.holdMillis]. */
        HOLDING,

        /** Fired; waits until every thumb has left the button (and the cooldown) to re-arm. */
        FIRED,
    }

    data class Result(
        val state: State,
        /** 0..1 while holding (button sinking), 1 while fired and the thumb is still on it. */
        val progress: Float,
        /** Button drawn pressed (sunk). */
        val pressed: Boolean,
        /** True on exactly one sample per press. */
        val fired: Boolean,
    )

    var state = State.READY
        private set

    private var since = 0L
    private var firedAt = Long.MIN_VALUE
    private var offSince = Long.MIN_VALUE

    /**
     * @param eligibleDistUv smallest image distance from an *eligible* thumb tip (hand tracked,
     *   not pinching, depth plausible) to the button centre; null when there is none.
     * @param anyDistUv smallest distance from any tracked thumb tip (for the release check).
     * @param radiusUv the button's radius projected into the image.
     * @param blocked true while the card is grabbed or in the post-grab lockout.
     */
    fun update(eligibleDistUv: Float?, anyDistUv: Float?, radiusUv: Float, blocked: Boolean, nowMillis: Long): Result {
        val onButton = !blocked && eligibleDistUv != null && eligibleDistUv <= radiusUv + config.pressMarginUv
        val off = anyDistUv == null || anyDistUv > radiusUv + config.releaseMarginUv
        when (state) {
            State.READY ->
                if (onButton) {
                    state = State.HOLDING
                    since = nowMillis
                }
            State.HOLDING -> {
                if (!onButton) {
                    state = State.READY
                } else if (nowMillis - since >= config.holdMillis) {
                    state = State.FIRED
                    firedAt = nowMillis
                    offSince = Long.MIN_VALUE
                    return Result(state, 1f, pressed = true, fired = true)
                }
            }
            State.FIRED -> {
                if (!off) {
                    offSince = Long.MIN_VALUE
                } else if (offSince == Long.MIN_VALUE) {
                    offSince = nowMillis
                }
                val rearm = offSince != Long.MIN_VALUE && nowMillis - offSince >= config.rearmMillis &&
                    nowMillis - firedAt >= config.cooldownMillis
                if (rearm) state = State.READY
            }
        }
        return when (state) {
            State.READY -> Result(state, 0f, pressed = false, fired = false)
            State.HOLDING -> {
                val p = ((nowMillis - since).toFloat() / config.holdMillis).coerceIn(0f, 1f)
                Result(state, p, pressed = true, fired = false)
            }
            State.FIRED -> Result(state, 1f, pressed = !off, fired = false)
        }
    }

    fun reset() {
        state = State.READY
        firedAt = Long.MIN_VALUE
        offSince = Long.MIN_VALUE
    }
}
