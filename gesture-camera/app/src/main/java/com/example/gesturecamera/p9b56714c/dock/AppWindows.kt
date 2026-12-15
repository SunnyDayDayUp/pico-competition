package com.example.gesturecamera.p9b56714c.dock

import android.util.Log
import androidx.annotation.DrawableRes
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import com.example.gesturecamera.p9b56714c.ALBUM_WINDOW_ID
import com.example.gesturecamera.p9b56714c.ALBUM_WINDOW_TAG
import com.example.gesturecamera.p9b56714c.AppState
import com.example.gesturecamera.p9b56714c.CONTROL_WINDOW_ID
import com.example.gesturecamera.p9b56714c.CONTROL_WINDOW_TAG
import com.example.gesturecamera.p9b56714c.HELP_WINDOW_ID
import com.example.gesturecamera.p9b56714c.HELP_WINDOW_TAG
import com.example.gesturecamera.p9b56714c.R
import com.example.gesturecamera.p9b56714c.SETTINGS_WINDOW_ID
import com.example.gesturecamera.p9b56714c.SETTINGS_WINDOW_TAG
import com.pico.spatial.ui.foundation.dsl.Placement
import com.pico.spatial.ui.foundation.dsl.PlacementContext
import com.pico.spatial.ui.platform.containers.SpatialNavigator

private const val TAG = "GestureCam"

/** Which side of the control window a window prefers when it opens. */
internal enum class WindowSide { CENTER, LEFT, RIGHT }

/**
 * The app's Planar windows (declared in `mainApp`), in dock order. All are opened in tag "reuse"
 * mode, so opening an open window only brings it to the front.
 */
internal enum class AppWindow(
    val id: String,
    val tag: String,
    val label: String,
    @DrawableRes val icon: Int,
    val side: WindowSide,
) {
    CONTROL(CONTROL_WINDOW_ID, CONTROL_WINDOW_TAG, "控制", R.drawable.ic_dock_camera, WindowSide.CENTER),
    ALBUM(ALBUM_WINDOW_ID, ALBUM_WINDOW_TAG, "相册", R.drawable.ic_dock_picture, WindowSide.RIGHT),
    SETTINGS(SETTINGS_WINDOW_ID, SETTINGS_WINDOW_TAG, "设置", R.drawable.ic_dock_settings, WindowSide.LEFT),
    HELP(HELP_WINDOW_ID, HELP_WINDOW_TAG, "说明", R.drawable.ic_dock_help, WindowSide.LEFT);

    /** Snapshot read: recomposes callers when the window opens or closes. */
    val isOpen: Boolean
        get() = id in AppState.openWindows
}

/** Opens [window], or brings it to the front if it is already open (reuse mode). */
internal fun SpatialNavigator.openAppWindow(window: AppWindow) {
    Log.i(TAG, "WINDOW open ${window.id} (wasOpen=${window.isOpen})")
    openWindowContainer(window.id, window.tag, null)
}

/**
 * Marks [window] as open while the calling window content is composed. Closing a window with
 * the caption bar X destroys its container, which disposes the content and clears the flag, so
 * the dock button goes back to inactive and can reopen it.
 */
@Composable
internal fun TrackWindowOpen(window: AppWindow) {
    DisposableEffect(window) {
        AppState.openWindows = AppState.openWindows - window.id + window.id
        Log.i(TAG, "WINDOW ${window.name.lowercase()} composed open=${AppState.openWindows}")
        onDispose {
            AppState.openWindows = AppState.openWindows - window.id
            Log.i(TAG, "WINDOW ${window.name.lowercase()} disposed open=${AppState.openWindows}")
        }
    }
}

/**
 * Where [window] appears when it opens. The SDK only places a window relative to another open
 * window, so the layout is a row grown outward from the control window:
 * `[left windows …] [control] [album]`. A side window goes next to the most recently opened
 * window on its own side (so two left windows do not stack on each other), else next to the
 * control window, else next to whatever is open; the first window gets the system default
 * (in front of the user).
 */
internal fun PlacementContext.placementFor(window: AppWindow): Placement {
    val open = containers.filter { it.id != window.id }
    fun proxy(id: String) = open.firstOrNull { it.id == id }
    // Open order from AppState (containers carries no order); fall back to the container list.
    val ordered =
        AppState.openWindows.mapNotNull { id -> proxy(id) } +
            open.filter { c -> c.id !in AppState.openWindows }
    fun sideOf(id: String) = AppWindow.entries.firstOrNull { it.id == id }?.side
    val control = proxy(CONTROL_WINDOW_ID)
    val placement =
        when (window.side) {
            WindowSide.CENTER -> {
                // Control between the left windows and the album.
                ordered.lastOrNull { sideOf(it.id) == WindowSide.LEFT }?.let { Placement.right(it) }
                    ?: ordered.lastOrNull { sideOf(it.id) == WindowSide.RIGHT }?.let { Placement.left(it) }
            }
            WindowSide.LEFT ->
                ordered.lastOrNull { sideOf(it.id) == WindowSide.LEFT }?.let { Placement.left(it) }
                    ?: control?.let { Placement.left(it) }
                    ?: ordered.lastOrNull()?.let { Placement.left(it) }
            WindowSide.RIGHT ->
                ordered.lastOrNull { sideOf(it.id) == WindowSide.RIGHT }?.let { Placement.right(it) }
                    ?: control?.let { Placement.right(it) }
                    ?: ordered.lastOrNull()?.let { Placement.right(it) }
        }
    Log.i(TAG, "WINDOW place ${window.id} open=${ordered.map { it.id }} anchored=${placement != null}")
    return placement ?: Placement.none()
}
