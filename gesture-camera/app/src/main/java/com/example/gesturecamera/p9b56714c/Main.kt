package com.example.gesturecamera.p9b56714c

import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.Dp
import com.example.gesturecamera.p9b56714c.album.ALBUM_WINDOW_HEIGHT
import com.example.gesturecamera.p9b56714c.album.ALBUM_WINDOW_MIN_HEIGHT
import com.example.gesturecamera.p9b56714c.album.ALBUM_WINDOW_MIN_WIDTH
import com.example.gesturecamera.p9b56714c.album.ALBUM_WINDOW_WIDTH
import com.example.gesturecamera.p9b56714c.album.AlbumWindow
import com.example.gesturecamera.p9b56714c.content.CONTROL_WINDOW_HEIGHT
import com.example.gesturecamera.p9b56714c.content.CONTROL_WINDOW_MIN_HEIGHT
import com.example.gesturecamera.p9b56714c.content.CONTROL_WINDOW_MIN_WIDTH
import com.example.gesturecamera.p9b56714c.content.CONTROL_WINDOW_WIDTH
import com.example.gesturecamera.p9b56714c.content.ControlPanel
import com.example.gesturecamera.p9b56714c.content.HomeStage
import com.example.gesturecamera.p9b56714c.dock.AppWindow
import com.example.gesturecamera.p9b56714c.dock.placementFor
import com.example.gesturecamera.p9b56714c.help.HELP_WINDOW_HEIGHT
import com.example.gesturecamera.p9b56714c.help.HELP_WINDOW_MIN_HEIGHT
import com.example.gesturecamera.p9b56714c.help.HELP_WINDOW_MIN_WIDTH
import com.example.gesturecamera.p9b56714c.help.HELP_WINDOW_WIDTH
import com.example.gesturecamera.p9b56714c.help.HelpWindow
import com.example.gesturecamera.p9b56714c.settings.SETTINGS_WINDOW_HEIGHT
import com.example.gesturecamera.p9b56714c.settings.SETTINGS_WINDOW_MIN_HEIGHT
import com.example.gesturecamera.p9b56714c.settings.SETTINGS_WINDOW_MIN_WIDTH
import com.example.gesturecamera.p9b56714c.settings.SETTINGS_WINDOW_WIDTH
import com.example.gesturecamera.p9b56714c.settings.SettingsAutoSave
import com.example.gesturecamera.p9b56714c.settings.SettingsWindow
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.foundation.dsl.DefaultStage
import com.pico.spatial.ui.foundation.dsl.Form
import com.pico.spatial.ui.foundation.dsl.SpatialAppScope
import com.pico.spatial.ui.foundation.dsl.WindowContainer
import com.pico.spatial.ui.foundation.dsl.WindowContainerSize
import com.pico.spatial.ui.platform.containers.WindowContainerScope
import com.pico.spatial.ui.platform.resize.CaptionBarType
import com.pico.spatial.ui.platform.resize.ContainerResizeType

/**
 * The Stage is the default container (launch enters Full Space, required for hand tracking). In
 * Full Space the app may show its own Planar WindowContainers next to the Stage; they get system
 * window management (caption bar: move / close). The Stage hosts the dock (缩略栏), which opens
 * every window; windows open next to each other ([placementFor]), because the SDK only places a
 * window relative to another window, not relative to the Stage or the head.
 */
fun mainApp(scope: SpatialAppScope) =
    with(scope) {
        DefaultStage {
            PicoTheme {
                HomeStage()
                SettingsAutoSave()
            }
        }
        AppPlanarWindow(AppWindow.CONTROL, CONTROL_WINDOW_WIDTH, CONTROL_WINDOW_HEIGHT) {
            ControlPanel(
                Modifier.windowConstraints(minWidth = CONTROL_WINDOW_MIN_WIDTH, minHeight = CONTROL_WINDOW_MIN_HEIGHT)
                    .fillMaxSize()
            )
        }
        AppPlanarWindow(AppWindow.ALBUM, ALBUM_WINDOW_WIDTH, ALBUM_WINDOW_HEIGHT) {
            AlbumWindow(
                Modifier.windowConstraints(minWidth = ALBUM_WINDOW_MIN_WIDTH, minHeight = ALBUM_WINDOW_MIN_HEIGHT)
                    .fillMaxSize()
            )
        }
        AppPlanarWindow(AppWindow.SETTINGS, SETTINGS_WINDOW_WIDTH, SETTINGS_WINDOW_HEIGHT) {
            SettingsWindow(
                Modifier.windowConstraints(minWidth = SETTINGS_WINDOW_MIN_WIDTH, minHeight = SETTINGS_WINDOW_MIN_HEIGHT)
                    .fillMaxSize()
            )
        }
        AppPlanarWindow(AppWindow.HELP, HELP_WINDOW_WIDTH, HELP_WINDOW_HEIGHT) {
            HelpWindow(
                Modifier.windowConstraints(minWidth = HELP_WINDOW_MIN_WIDTH, minHeight = HELP_WINDOW_MIN_HEIGHT)
                    .fillMaxSize()
            )
        }
    }

/** A Planar window with glass, the system caption bar (move / close) and dock-aware placement. */
private fun SpatialAppScope.AppPlanarWindow(
    window: AppWindow,
    width: Dp,
    height: Dp,
    content: @Composable WindowContainerScope.() -> Unit,
) {
    WindowContainer(
        window.id,
        form = Form.Planar,
        properties = {
            defaultSize = WindowContainerSize(width = width, height = height)
            resizeType = ContainerResizeType.ContentMinSize
            defaultCaptionBarType = CaptionBarType.Default
            enableMaterialBackground = true
            placement = { placementFor(window) }
        },
    ) {
        PicoTheme { content() }
    }
}
