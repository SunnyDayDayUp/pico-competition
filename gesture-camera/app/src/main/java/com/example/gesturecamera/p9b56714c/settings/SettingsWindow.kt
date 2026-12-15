package com.example.gesturecamera.p9b56714c.settings

import android.util.Log
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.example.gesturecamera.p9b56714c.AppState
import com.example.gesturecamera.p9b56714c.GridOverlay
import com.example.gesturecamera.p9b56714c.ProSettings
import com.example.gesturecamera.p9b56714c.RectAspect
import com.example.gesturecamera.p9b56714c.WhiteBalance
import com.example.gesturecamera.p9b56714c.dock.AppWindow
import com.example.gesturecamera.p9b56714c.dock.DockControls
import com.example.gesturecamera.p9b56714c.dock.TrackWindowOpen
import com.pico.spatial.ui.design.Button
import com.pico.spatial.ui.design.ButtonDefaults
import com.pico.spatial.ui.design.Divider
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.SegmentControl
import com.pico.spatial.ui.design.SegmentControlDefaults
import com.pico.spatial.ui.design.SegmentItem
import com.pico.spatial.ui.design.SegmentSlider
import com.pico.spatial.ui.design.Switch
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.design.TitleBar
import com.pico.spatial.ui.design.containerCornerRadius
import com.pico.spatial.ui.design.itemContentPadding
import com.pico.spatial.ui.design.textStyle
import kotlin.math.abs
import kotlin.math.roundToInt

/** Settings window default / minimum size (dp). */
internal val SETTINGS_WINDOW_WIDTH = 520.dp
internal val SETTINGS_WINDOW_HEIGHT = 760.dp
internal val SETTINGS_WINDOW_MIN_WIDTH = 440.dp
internal val SETTINGS_WINDOW_MIN_HEIGHT = 400.dp

/** Exposure compensation: -2..+2 EV in 1/3 EV steps → 12 slider intervals. */
private const val EV_STEPS_PER_EV = 3
private const val EV_SEGMENTS = 4 * EV_STEPS_PER_EV

/**
 * Content of the settings window (Planar WindowContainer
 * [com.example.gesturecamera.p9b56714c.SETTINGS_WINDOW_ID]). Edits [AppState] directly;
 * [SettingsAutoSave] persists every change.
 */
@Composable
internal fun SettingsWindow(modifier: Modifier = Modifier) {
    TrackWindowOpen(AppWindow.SETTINGS)
    // Bumped by 恢复默认 so the SegmentSlider (which only reads its initial step) restarts.
    var resetGeneration by remember { mutableIntStateOf(0) }
    Column(modifier) {
        TitleBar(modifier = Modifier.fillMaxWidth(), title = { Text("设置", fontWeight = FontWeight.Bold) })
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(start = 28.dp, end = 28.dp, bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            SectionTitle("取景")
            SwitchRow(
                title = "锁定水平",
                caption = "打开后边框始终横平竖直，不跟着手倾斜",
                checked = AppState.lockLevel,
                onCheckedChange = { AppState.lockLevel = it },
            )
            Setting("矩形比例", "双手 L 和单手 L 的矩形用这个比例，横竖由手势决定") {
                Choice(RectAspect.entries, AppState.rectAspect, { it.label }) { AppState.rectAspect = it }
            }

            Divider()
            SectionTitle("专业模式")
            Text(
                "头显相机的曝光不能由应用控制，曝光补偿、白平衡和包围曝光都是拍完后对照片做的处理。",
                style = PicoTheme.typography.bodySmall,
                color = PicoTheme.colorScheme.labelSecondary,
            )
            val pro = AppState.pro
            Setting("曝光补偿", evLabel(pro.exposureEv)) {
                key(resetGeneration) {
                    SegmentSlider(
                        initialStep = ((pro.exposureEv + 2f) * EV_STEPS_PER_EV).roundToInt().coerceIn(0, EV_SEGMENTS),
                        segmentCount = EV_SEGMENTS,
                        onStepChange = { step -> updatePro { it.copy(exposureEv = step.toFloat() / EV_STEPS_PER_EV - 2f) } },
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            }
            Setting("白平衡") {
                Choice(WhiteBalance.entries, pro.whiteBalance, { it.label }) { wb -> updatePro { it.copy(whiteBalance = wb) } }
            }
            Setting("构图辅助线") {
                Choice(GridOverlay.entries, pro.grid, { it.label }) { g -> updatePro { it.copy(grid = g) } }
            }
            SwitchRow(
                title = "水平仪",
                caption = "在边框上显示是否水平",
                checked = pro.levelIndicator,
                onCheckedChange = { on -> updatePro { it.copy(levelIndicator = on) } },
            )
            Setting("延时拍摄", "锁定后再等几秒才拍") {
                Choice(TIMER_OPTIONS, pro.timerSeconds, { if (it == 0) "关" else "$it 秒" }) { s ->
                    updatePro { it.copy(timerSeconds = s) }
                }
            }
            Setting("连拍", "每次快门拍几张") {
                Choice(BURST_OPTIONS, pro.burstCount, { "$it 张" }) { n -> updatePro { it.copy(burstCount = n) } }
            }
            SwitchRow(
                title = "包围曝光",
                caption = "另外保存 −1 EV 和 +1 EV 两张",
                checked = pro.bracketing,
                onCheckedChange = { on -> updatePro { it.copy(bracketing = on) } },
            )
            Button(
                onClick = {
                    Log.i("GestureCam", "SETTINGS pro reset")
                    AppState.pro = ProSettings()
                    resetGeneration++
                },
                size = ButtonDefaults.Small,
            ) {
                Text("专业模式恢复默认")
            }

            Divider()
            SectionTitle("缩略栏")
            Setting("位置", "拖动缩略栏下方的小圆点可以移动它；转身后它会按你放的位置跟过来") {
                Button(
                    onClick = {
                        Log.i("GestureCam", "SETTINGS dock placement reset")
                        DockControls.requestPlacementReset()
                    },
                    size = ButtonDefaults.Small,
                ) {
                    Text("缩略栏回到默认位置")
                }
            }
        }
    }
}

private fun updatePro(change: (ProSettings) -> ProSettings) {
    val next = change(AppState.pro)
    if (next != AppState.pro) {
        Log.i("GestureCam", "SETTINGS pro=$next")
        AppState.pro = next
    }
}

/** "0 EV", "+0.3 EV", "−1.7 EV" (1/3 steps shown with one decimal, as cameras do). */
private fun evLabel(ev: Float): String {
    val thirds = (ev * EV_STEPS_PER_EV).roundToInt()
    if (thirds == 0) return "0 EV"
    val sign = if (thirds > 0) "+" else "−"
    return "$sign%.1f EV".format(abs(thirds) / EV_STEPS_PER_EV.toFloat())
}

@Composable
private fun SectionTitle(text: String) {
    Text(text, style = PicoTheme.typography.titleSmall)
}

/** A titled setting with an optional one-line caption and its control below. */
@Composable
private fun Setting(title: String, caption: String? = null, control: @Composable ColumnScope.() -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text(title, style = PicoTheme.typography.bodyMedium)
        caption?.let { Text(it, style = PicoTheme.typography.bodySmall, color = PicoTheme.colorScheme.labelSecondary) }
        control()
    }
}

@Composable
private fun SwitchRow(title: String, caption: String, checked: Boolean, onCheckedChange: (Boolean) -> Unit) {
    Row(
        Modifier.fillMaxWidth().heightIn(min = 40.dp),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f)) {
            Text(title, style = PicoTheme.typography.bodyMedium)
            Text(caption, style = PicoTheme.typography.bodySmall, color = PicoTheme.colorScheme.labelSecondary)
        }
        Switch(
            checked = checked,
            onCheckedChange = {
                Log.i("GestureCam", "SETTINGS $title=$it")
                onCheckedChange(it)
            },
            modifier = Modifier.semantics { contentDescription = title },
        )
    }
}

/** Single-choice segmented control over [options]. */
@Composable
private fun <T> Choice(options: List<T>, selected: T, label: (T) -> String, onSelect: (T) -> Unit) {
    val size = SegmentControlDefaults.Small
    SegmentControl(
        modifier = Modifier.fillMaxWidth().height(size.height),
        cornerRadius = size.containerCornerRadius(),
    ) {
        options.forEach { option ->
            SegmentItem(
                selected = option == selected,
                onClick = {
                    if (option != selected) {
                        Log.i("GestureCam", "SETTINGS choice=$option")
                        onSelect(option)
                    }
                },
                title = { Text(label(option), maxLines = 1) },
                contentPadding = size.itemContentPadding(),
                textStyle = size.textStyle(),
            )
        }
    }
}
