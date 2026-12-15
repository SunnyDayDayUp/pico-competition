package com.example.gesturecamera.p9b56714c.pro

import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import com.example.gesturecamera.p9b56714c.AppState
import com.example.gesturecamera.p9b56714c.ProSettings
import com.example.gesturecamera.p9b56714c.camera.PhotoCapturer
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import java.util.Locale
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/** Tuning for [ProCapture]. */
data class ProCaptureConfig(
    /** Spacing of burst shots (each one is a full camera readback; captures queue in PhotoCapturer). */
    val burstIntervalMillis: Long = 300L,
    /** Scheduler tick while a sequence runs. */
    val tickMillis: Long = 33L,
    /** A head pose fed through [ProCapture.onHeadPose] is used for a delayed shot if this fresh. */
    val headFreshMillis: Long = 250L,
    /** Self-timer: PhotoCapturer.prewarm() this long before the first shot (like gesture mode at lock). */
    val prewarmLeadMillis: Long = 800L,
)

/**
 * The shutter entry point of both capture modes (pro mode, 项目构想.md 9): one call per shutter
 * press, which runs the self-timer (AppState.pro.timerSeconds: 0 / 3 / 10 s) and the burst
 * (burstCount: 1 / 3 / 5, [ProCaptureConfig.burstIntervalMillis] apart), then hands each shot to
 * [PhotoCapturer.capture]. Exposure, white balance and bracketing happen later, when the photo is
 * saved ([ProPostProcessor] via PhotoStore), so they need nothing here.
 *
 * Delayed shots: the camera frame is read when the shot fires, so the head pose must be the one at
 * that moment — scenes feed it with [onHeadPose] every sample. The frame is the one passed to
 * [shoot] (gesture mode: frozen in the world at the lock), or, when [shoot] gets `liveFrame`, the
 * frame at firing time (card mode: a head-locked card follows the head during the countdown).
 *
 * With no timer and a single shot, [shoot] captures synchronously, exactly like calling
 * PhotoCapturer directly. While a sequence runs, further [shoot] calls are refused (returns
 * false); [cancel] stops it. Main thread only. Logs: `PRO shoot …`, `PRO shot i/n …`, `PRO cancel …`.
 */
object ProCapture {
    private const val TAG = "GestureCam"

    /** Observable progress of the running sequence, for countdown / burst labels. */
    data class State(
        val active: Boolean = false,
        /** Seconds left on the self-timer (3, 2, 1), 0 when not counting down. */
        val countdownSeconds: Int = 0,
        /** 0..1 elapsed fraction of the self-timer. */
        val countdownProgress: Float = 0f,
        /** Shots fired / planned in this sequence. */
        val fired: Int = 0,
        val count: Int = 0,
        /** Who pressed the shutter ("card", "gesture", …). */
        val by: String = "",
    ) {
        val countingDown: Boolean get() = active && countdownSeconds > 0
    }

    var config = ProCaptureConfig()

    private val main = Handler(Looper.getMainLooper())
    private val _state = MutableStateFlow(State())
    val state: StateFlow<State> = _state.asStateFlow()

    private var latestHead: HeadPose? = null
    private var latestHeadAt = 0L

    private class Running(
        val seq: ShotSequence,
        val frame: ShapeFrame,
        val head: HeadPose,
        val kind: ShapeKind,
        val by: String,
        val liveFrame: ((HeadPose) -> ShapeFrame?)?,
        /** Hands the camera crop must keep clear of (gesture mode, R-339); empty in card mode. */
        val hands: List<HandJoints>,
    ) {
        var prewarmed = false
    }

    private var running: Running? = null
    private var shotSerial = 0

    private val tick =
        object : Runnable {
            override fun run() {
                step()
                if (running != null) main.postDelayed(this, config.tickMillis)
            }
        }

    /** True while the self-timer of a sequence runs (e.g. a second press may cancel it). */
    val isCountingDown: Boolean
        get() = running?.seq?.countingDown(SystemClock.uptimeMillis()) == true

    val isActive: Boolean
        get() = running != null

    /** Latest head pose; call every tracking sample while a scene is active. */
    fun onHeadPose(head: HeadPose) {
        latestHead = head
        latestHeadAt = SystemClock.uptimeMillis()
    }

    /**
     * One shutter press. [frame] / [head] / [kind] as for PhotoCapturer.capture; [by] goes into
     * the logs; [liveFrame] (optional) returns the frame to shoot at firing time for a head pose.
     * Returns false when another sequence is still running (nothing is scheduled).
     */
    fun shoot(
        frame: ShapeFrame,
        head: HeadPose,
        kind: ShapeKind,
        by: String = "gesture",
        liveFrame: ((HeadPose) -> ShapeFrame?)? = null,
        settings: ProSettings = AppState.pro,
        hands: List<HandJoints> = emptyList(),
    ): Boolean {
        if (running != null) {
            Log.i(TAG, "PRO busy: shutter by=$by ignored (sequence running)")
            return false
        }
        val now = SystemClock.uptimeMillis()
        val plan = ShotPlan.of(settings.timerSeconds, settings.burstCount, config.burstIntervalMillis)
        Log.i(
            TAG,
            "PRO shoot by=$by kind=$kind timer=${plan.timerMillis / 1000}s burst=${plan.count} " +
                "bracket=${settings.bracketing} ev=${String.format(Locale.US, "%+.2f", settings.exposureEv)} wb=${settings.whiteBalance}",
        )
        latestHead = head
        latestHeadAt = now
        running = Running(ShotSequence(plan, now), frame, head, kind, by, liveFrame, hands)
        step()
        if (running != null) {
            main.removeCallbacks(tick)
            main.postDelayed(tick, config.tickMillis)
        }
        return true
    }

    /** Stops the running sequence (shots already handed to the camera still complete). */
    fun cancel(reason: String) {
        val r = running ?: return
        r.seq.cancel()
        running = null
        main.removeCallbacks(tick)
        Log.i(TAG, "PRO cancel by=${r.by} reason=$reason fired=${r.seq.fired}/${r.seq.plan.count}")
        _state.value = State()
    }

    private fun step() {
        val r = running ?: return
        val now = SystemClock.uptimeMillis()
        if (!r.prewarmed && r.seq.countingDown(now) && r.seq.untilNextMillis(now) <= config.prewarmLeadMillis) {
            r.prewarmed = true
            PhotoCapturer.sharedOrNull()?.prewarm()
        }
        r.seq.poll(now)?.let { i -> fire(r, i, now) }
        if (r.seq.finished) {
            running = null
            main.removeCallbacks(tick)
            _state.value = State()
            return
        }
        _state.value =
            State(
                active = true,
                countdownSeconds = r.seq.countdownSeconds(now),
                countdownProgress = r.seq.countdownProgress(now),
                fired = r.seq.fired,
                count = r.seq.plan.count,
                by = r.by,
            )
    }

    private fun fire(r: Running, index: Int, now: Long) {
        val fresh = latestHead?.takeIf { now - latestHeadAt <= config.headFreshMillis }
        val head = if (index == 0 && r.seq.plan.timerMillis == 0L) r.head else fresh ?: r.head
        val frame = r.liveFrame?.invoke(head) ?: r.frame
        shotSerial++
        val serial = shotSerial
        Log.i(TAG, "PRO shot ${index + 1}/${r.seq.plan.count} #$serial kind=${r.kind} by=${r.by}")
        val capturer = PhotoCapturer.sharedOrNull()
        if (capturer == null) {
            Log.w(TAG, "PRO shot #$serial: camera not started, no photo")
            return
        }
        capturer.capture(frame, head, r.kind, r.hands) { photo ->
            Log.i(TAG, "PHOTO saved=${photo?.file?.name ?: "none (see PHOTO logs)"} shot=#$serial by=${r.by}")
        }
    }
}
