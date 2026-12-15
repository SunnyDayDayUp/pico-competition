package com.example.gesturecamera.p9b56714c

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/** Ids and tags of the app's Planar WindowContainers (declared in [mainApp]). */
const val CONTROL_WINDOW_ID = "control-window"
const val CONTROL_WINDOW_TAG = "control"
const val ALBUM_WINDOW_ID = "album-window"
const val ALBUM_WINDOW_TAG = "album"
const val SETTINGS_WINDOW_ID = "settings-window"
const val SETTINGS_WINDOW_TAG = "settings"
const val HELP_WINDOW_ID = "help-window"
const val HELP_WINDOW_TAG = "help"

/**
 * App-scoped state shared by the Stage (frame tracking, shutter) and the control window. They are
 * separate composition roots, so the state lives here instead of in `remember`. Compose snapshot
 * state is process-wide; all reads and writes happen on the main thread.
 *
 * The photo count is not here: it comes from `PhotoStore.photos`.
 */
object AppState {
    /** Shutter / tracking status line, written by the Stage update loop. */
    var status by mutableStateOf("正在启动手部追踪…")

    /** Lock-level switch in the control window; the Stage rebuilds its recognizers on change. */
    var lockLevel by mutableStateOf(false)

    /**
     * Ids of the Planar windows whose content is currently composed (opened and not closed), in
     * the order they were opened. Written by each window's `TrackWindowOpen`; the dock shows these
     * as active and window placement anchors new windows to them.
     */
    var openWindows by mutableStateOf(listOf<String>())

    /** Gesture mode (hands make the frame) or card mode (a fixed frame you place). */
    var mode by mutableStateOf(CaptureMode.GESTURE)

    /** Aspect ratio used by the rectangular gesture frames (two-hand L, one-hand L). */
    var rectAspect by mutableStateOf(RectAspect.R3_2)

    /** Pro-mode settings, applied in both modes. */
    var pro by mutableStateOf(ProSettings())
}

enum class CaptureMode(val label: String) { GESTURE("手势"), CARD("卡片") }

/** Fixed aspect ratios for rectangular gesture frames; long side / short side. */
enum class RectAspect(val label: String, val ratio: Float) {
    R3_2("3:2", 1.5f),
    R4_3("4:3", 4f / 3f),
    R16_9("16:9", 16f / 9f),
    R1_1("1:1", 1f),
}

enum class WhiteBalance(val label: String) { AUTO("自动"), DAYLIGHT("日光"), CLOUDY("阴天"), INCANDESCENT("白炽灯"), FLUORESCENT("荧光灯") }

enum class GridOverlay(val label: String) { NONE("无"), THIRDS("三分线"), CENTER("中心十字") }

/**
 * Pro-mode parameters (项目构想.md 9, pulled forward on user request 2026-12-14). The VST camera
 * exposure cannot be controlled from the app, so exposure / white balance / bracketing are
 * applied as post-processing to the captured image.
 */
data class ProSettings(
    /** Exposure compensation in EV, -2..+2 in 1/3 steps. */
    val exposureEv: Float = 0f,
    val whiteBalance: WhiteBalance = WhiteBalance.AUTO,
    val grid: GridOverlay = GridOverlay.NONE,
    /** Show a level (horizon) indicator on the frame. */
    val levelIndicator: Boolean = false,
    /** Self-timer delay after lock: 0, 3 or 10 s. */
    val timerSeconds: Int = 0,
    /** Photos per shutter: 1, 3 or 5. */
    val burstCount: Int = 1,
    /** Exposure bracketing: also save -1 EV and +1 EV versions. */
    val bracketing: Boolean = false,
)

