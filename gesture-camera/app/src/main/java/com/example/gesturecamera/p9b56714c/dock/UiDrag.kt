package com.example.gesturecamera.p9b56714c.dock

import android.os.SystemClock
import android.util.Log

/**
 * "A 2D panel is being moved" flag, shared by every Stage scene (main thread only).
 *
 * The dock and the card's panels are moved with their grab discs through the system drag
 * gesture ([GrabDisc]); the pinch that drives it is also seen by our own hand tracking. Scenes
 * that interpret pinches or hand shapes (card grabs, gesture-mode frame recognition) must not act
 * on it: check [blocking] every sample and ignore hands while it is true.
 *
 * [begin] / [end] are called from the drag callbacks with an id per handle; [blocking] stays true
 * for [GRACE_MILLIS] after the last drag ends, so the release motion is not read as a gesture.
 */
object UiDrag {
    /** Grace after a drag ends (the hand is still opening from the pinch). */
    const val GRACE_MILLIS = 300L

    private val active = LinkedHashSet<String>()
    private var lastEndUptime = Long.MIN_VALUE

    /** True while any handle is being dragged. */
    val inProgress: Boolean
        get() = active.isNotEmpty()

    /** True while dragging and for [GRACE_MILLIS] after the last drag ended. */
    fun blocking(): Boolean =
        active.isNotEmpty() ||
            (lastEndUptime != Long.MIN_VALUE && SystemClock.uptimeMillis() - lastEndUptime < GRACE_MILLIS)

    fun begin(id: String) {
        if (active.add(id)) Log.i("GestureCam", "UIDRAG begin $id")
    }

    fun end(id: String) {
        if (active.remove(id)) {
            lastEndUptime = SystemClock.uptimeMillis()
            Log.i("GestureCam", "UIDRAG end $id")
        }
    }
}
