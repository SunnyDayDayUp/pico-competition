package gesturecamera.core

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ViewBasis
import kotlin.math.abs

/** What the viewfinder should show this frame (drives outline colour, progress strokes, flash). */
enum class ShutterPhase {
    /** Following the hands (tracker state IDLE / PREVIEW while aiming). */
    TRACKING,

    /** Region frozen; counting down. Hands may be lowered now (项目构想.md 3.1/3.2). */
    COUNTDOWN,

    /** Photo taken this frame; then a short cooldown before tracking resumes. */
    COOLDOWN,

    /**
     * After a photo: the gesture must be released (no frame recognised) before the next photo.
     * Holding the pose, or the frame briefly re-forming while the hands are lowered, must not
     * trigger a second shot (user test 2026-12-12).
     */
    REARM,
}

data class ShutterOutput(
    val phase: ShutterPhase,
    /** The region to draw: live frame while tracking, frozen frame during countdown/cooldown. */
    val frame: ShapeFrame?,
    /** Tracker state while tracking; LOCKED while counting down / cooling down. */
    val state: FrameState,
    /** 0..1 progress of the countdown (1 when the photo fires). */
    val countdownProgress: Float,
    /** Non-null exactly once per photo: the frozen region to capture. */
    val capture: ShapeFrame?,
    /**
     * 0..1 aim progress while TRACKING/PREVIEW: fills while the frame is held steady, rewinds when
     * it is adjusted; the frame locks at 1. 1 during countdown/cooldown, 0 in REARM.
     */
    val aimProgress: Float = 0f,
    /** True on the one sample where a countdown was cancelled because the hands formed a different frame. */
    val cancelled: Boolean = false,
    /**
     * The hands (and head) of the sample on which the frame locked; set during the countdown and
     * cooldown and with [capture]. The countdown outline is the crop cleared of these hands; the
     * photo itself avoids the hands at the shutter and falls back to these for a hand that is no
     * longer tracked (CaptureGeometry.handsToClear, R-339).
     */
    val lockHands: HandsSnapshot? = null,
)

/** Both hands and the head pose of one tracking sample. */
data class HandsSnapshot(val left: HandJoints?, val right: HandJoints?, val head: HeadPose) {
    val hands: List<HandJoints> get() = listOfNotNull(left, right)
}

/**
 * Tuning for [GestureShutter]. Times are milliseconds; angles are as seen by the eye
 * (at ≈0.4 m, 1° ≈ 7 mm).
 *
 * Countdown cancel: after lock the region is frozen, and lowering the hands must not cancel
 * (项目构想.md 3.1). But if the hands clearly form a *different* frame — another kind, or the
 * centre / size / tilt well beyond the aim tolerances of [SteadinessConfig] — for
 * [cancelConfirmMillis], the user is still adjusting, so the countdown is cancelled. A frame
 * that moved mostly **downward** (by more than [loweringMinDeg], within 45° of straight down)
 * is treated as hands being lowered and never cancels.
 */
data class ShutterConfig(
    /** Frozen-region countdown before the photo. */
    val countdownMillis: Long = 500L,
    /** Pause after the photo before REARM. */
    val cooldownMillis: Long = 1000L,
    /**
     * After a photo, the gesture counts as released only after no frame has been recognised for
     * this long. A brief tracking dropout while still holding the pose is not a release
     * (user test 2026-12-12: a large frame near the image edge dropped out and shot twice).
     */
    val releaseMillis: Long = 400L,
    /** Cancel when the live centre is farther than this from the frozen one (°; ≈4 cm at 0.4 m). */
    val cancelCenterDeg: Float = 6f,
    /** Cancel when live width or height differs from the frozen one by more than this (log ratio; 0.25 ≈ ±28%). */
    val cancelSizeChange: Float = 0.25f,
    /** Cancel when the tilt differs by more than this (°). */
    val cancelTiltDeg: Float = 12f,
    /** The different frame must be seen continuously for this long before the countdown is cancelled. */
    val cancelConfirmMillis: Long = 150L,
    /** A downward move larger than this (°, within 45° of straight down) counts as lowering the hands. */
    val loweringMinDeg: Float = 3f,
    /** Size floor for relative size comparison (same meaning as [SteadinessConfig.sizeFloor]). */
    val sizeFloor: Float = 0.08f,
)

/**
 * Gesture-mode automatic shutter: aim (tracker) → LOCKED → freeze region → countdown → capture →
 * cooldown → REARM.
 *
 * - The region is frozen at the moment of lock, so the user can lower their hands during the
 *   countdown and the photo will not contain fingers.
 * - A clearly different frame during the countdown cancels it (see [ShutterConfig]).
 * - Cooldown then REARM: the gesture must be released before the next photo (3.3).
 */
class GestureShutter(
    private val tracker: FrameTracker = FrameTracker(),
    private val config: ShutterConfig = ShutterConfig(),
) {
    private var phase = ShutterPhase.TRACKING
    private var frozen: ShapeFrame? = null
    private var frozenHands: HandsSnapshot? = null
    private var phaseStart = 0L
    private var differentSince: Long? = null

    fun update(
        left: HandJoints?,
        right: HandJoints?,
        head: HeadPose,
        nowMillis: Long,
    ): ShutterOutput {
        when (phase) {
            ShutterPhase.REARM -> {
                tracker.update(left, right, head, nowMillis)
                val released = tracker.state == FrameState.IDLE &&
                    nowMillis - maxOf(tracker.lastSeenMillis, phaseStart) >= config.releaseMillis
                if (released) phase = ShutterPhase.TRACKING
                return ShutterOutput(phase, null, FrameState.IDLE, 0f, null)
            }
            ShutterPhase.TRACKING -> {
                tracker.update(left, right, head, nowMillis)
                if (tracker.state == FrameState.LOCKED) {
                    phase = ShutterPhase.COUNTDOWN
                    frozen = tracker.frame
                    frozenHands = HandsSnapshot(left, right, head)
                    phaseStart = nowMillis
                    differentSince = null
                    return ShutterOutput(phase, frozen, FrameState.LOCKED, 0f, null, aimProgress = 1f, lockHands = frozenHands)
                }
                return ShutterOutput(phase, tracker.frame, tracker.state, 0f, null, tracker.aimProgress)
            }
            ShutterPhase.COUNTDOWN -> {
                // Keep tracking so a clearly different frame can cancel the countdown.
                tracker.update(left, right, head, nowMillis)
                if (shouldCancel(head, nowMillis)) {
                    phase = ShutterPhase.TRACKING
                    frozen = null
                    frozenHands = null
                    tracker.restartAim()
                    return ShutterOutput(
                        phase, tracker.frame, tracker.state, 0f, null,
                        aimProgress = tracker.aimProgress, cancelled = true,
                    )
                }
            }
            ShutterPhase.COOLDOWN -> {
                if (nowMillis - phaseStart >= config.cooldownMillis) {
                    phase = ShutterPhase.REARM
                    phaseStart = nowMillis
                    frozen = null
                    frozenHands = null
                    tracker.reset()
                    return update(left, right, head, nowMillis)
                }
                return ShutterOutput(phase, frozen, FrameState.LOCKED, 1f, null, aimProgress = 1f, lockHands = frozenHands)
            }
        }

        // COUNTDOWN
        val progress = ((nowMillis - phaseStart).toFloat() / config.countdownMillis).coerceIn(0f, 1f)
        if (progress >= 1f) {
            phase = ShutterPhase.COOLDOWN
            phaseStart = nowMillis
            return ShutterOutput(phase, frozen, FrameState.LOCKED, 1f, capture = frozen, aimProgress = 1f, lockHands = frozenHands)
        }
        return ShutterOutput(ShutterPhase.COUNTDOWN, frozen, FrameState.LOCKED, progress, null, aimProgress = 1f, lockHands = frozenHands)
    }

    /** True once a clearly different frame has been seen continuously for the confirm time. */
    private fun shouldCancel(head: HeadPose, nowMillis: Long): Boolean {
        val live = tracker.frame
        val f = frozen
        // Only freshly recognised samples count (not frames held through a dropout).
        val different = live != null && f != null && tracker.lastSeenMillis == nowMillis && isDifferent(live, f, head)
        if (!different) {
            differentSince = null
            return false
        }
        val since = differentSince ?: nowMillis.also { differentSince = it }
        return nowMillis - since >= config.cancelConfirmMillis
    }

    private fun isDifferent(live: ShapeFrame, frozen: ShapeFrame, head: HeadPose): Boolean {
        val basis = ViewBasis.of(head) ?: return false
        // Both projected with the current head pose: turning the head does not move a frozen region.
        val a = ViewPose.of(frozen, basis, config.sizeFloor) ?: return false
        val b = ViewPose.of(live, basis, config.sizeFloor) ?: return false
        val du = b.u - a.u
        val dv = b.v - a.v
        val lowering = -dv > degToImage(config.loweringMinDeg) && -dv >= abs(du)
        if (lowering) return false
        return live.kind != frozen.kind ||
            b.centerDistance(a) > degToImage(config.cancelCenterDeg) ||
            b.sizeDistance(a) > config.cancelSizeChange ||
            b.tiltDistance(a) > config.cancelTiltDeg
    }
}
