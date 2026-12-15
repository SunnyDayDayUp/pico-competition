package com.example.gesturecamera.p9b56714c.content

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.example.gesturecamera.p9b56714c.AppState
import com.example.gesturecamera.p9b56714c.dock.AppWindow
import com.example.gesturecamera.p9b56714c.dock.ModeSwitch
import com.example.gesturecamera.p9b56714c.dock.TrackWindowOpen
import com.example.gesturecamera.p9b56714c.dock.openAppWindow
import com.example.gesturecamera.p9b56714c.photos.PhotoStore
import com.pico.spatial.ui.design.Button
import com.pico.spatial.ui.design.ButtonDefaults
import com.pico.spatial.ui.design.Divider
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.platform.containers.LocalSpatialNavigator
import gesturecamera.recognition.ShapeKind

/** Control window default size (dp); the content scrolls if the window is made smaller. */
internal val CONTROL_WINDOW_WIDTH = 420.dp
internal val CONTROL_WINDOW_HEIGHT = 440.dp
internal val CONTROL_WINDOW_MIN_WIDTH = 360.dp
internal val CONTROL_WINDOW_MIN_HEIGHT = 300.dp

internal val SHAPE_NAMES =
    mapOf(
        ShapeKind.RECT to "矩形",
        ShapeKind.SQUARE to "正方形",
        ShapeKind.ROUNDED_RECT to "圆角矩形",
        ShapeKind.CIRCLE to "圆形",
        ShapeKind.TRIANGLE to "三角形",
        ShapeKind.DIAMOND to "菱形",
        ShapeKind.HEART to "爱心",
        ShapeKind.STAR to "星形",
        ShapeKind.HEXAGON to "六边形",
        ShapeKind.TREE to "圣诞树",
    )

/**
 * Content of the control window (Planar WindowContainer [com.example.gesturecamera.p9b56714c.CONTROL_WINDOW_ID]):
 * capture status, photo count and the 手势 / 卡片 switch. Settings live in the settings window and
 * the gesture list in the help window (both opened from the dock). The window supplies the glass
 * background and the system caption bar (move / close), so this draws no background of its own.
 */
@Composable
internal fun ControlPanel(modifier: Modifier = Modifier) {
    TrackWindowOpen(AppWindow.CONTROL)
    val photos by PhotoStore.photos.collectAsState()
    val navigator = LocalSpatialNavigator.current
    Column(
        modifier = modifier.verticalScroll(rememberScrollState()).padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Text("手势相机", style = PicoTheme.typography.titleMedium)
        ModeSwitch(Modifier.fillMaxWidth())
        Text(AppState.status, style = PicoTheme.typography.bodyLarge)
        Divider()
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("相册 ${photos.size} 张", style = PicoTheme.typography.bodyMedium, modifier = Modifier.weight(1f))
            Button(onClick = { navigator.openAppWindow(AppWindow.ALBUM) }, size = ButtonDefaults.Small) {
                Text("打开相册")
            }
        }
        Text(
            "设置、使用说明在视野下方的缩略栏里；关掉的窗口也从那里重新打开。",
            style = PicoTheme.typography.bodySmall,
            color = PicoTheme.colorScheme.labelSecondary,
        )
    }
}
