package com.example.gesturecamera.p9b56714c.card

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import com.example.gesturecamera.p9b56714c.AppState
import com.example.gesturecamera.p9b56714c.ProSettings
import com.example.gesturecamera.p9b56714c.WhiteBalance
import com.pico.spatial.ui.design.Button
import com.pico.spatial.ui.design.ButtonDefaults
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.SegmentControl
import com.pico.spatial.ui.design.SegmentItem
import com.pico.spatial.ui.design.Text
import gesturecamera.core.card.CardAnchor
import java.util.Locale
import kotlin.math.abs
import kotlin.math.roundToInt

/** Natural width of the settings panel content (scaled to [CARD_PANEL_WIDTH_M] in the scene). */
internal val CARD_PANEL_WIDTH_DP = 340.dp

/**
 * The focal label at the card's top-left corner (项目构想.md 3.4: equivalent focal outside the
 * frame, digits monospaced; ≈ for a world card, whose focal changes as the viewer moves), plus the
 * self-timer countdown and burst progress while a pro sequence runs ([count] = 0 when idle).
 */
@Composable
internal fun CardLabel(focalMm: Int, inRange: Boolean, anchor: CardAnchor, countdownSeconds: Int, fired: Int, count: Int) {
    val mono = FontFamily.Monospace
    Column(Modifier.padding(horizontal = 12.dp, vertical = 6.dp)) {
        val focal = (if (anchor == CardAnchor.WORLD) "≈" else "") + "${focalMm}mm" + if (inRange) "" else " · 超出 24–70"
        Text(focal, style = PicoTheme.typography.titleMedium.copy(fontFamily = mono))
        when {
            countdownSeconds > 0 ->
                Text("定时 $countdownSeconds", style = PicoTheme.typography.headlineMedium.copy(fontFamily = mono))
            count > 1 ->
                Text("连拍 $fired/$count", style = PicoTheme.typography.titleMedium.copy(fontFamily = mono))
        }
    }
}

/**
 * Small settings panel next to the card: shape, focal preset, anchor, reset and a shutter button
 * (same as the cable button), plus a one-line summary of the active pro settings. Writes go to
 * [CardSettings]; the pro settings themselves are edited in the control window.
 */
@Composable
internal fun CardSettingsPanel() {
    Column(
        modifier = Modifier.width(CARD_PANEL_WIDTH_DP).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Text("卡片", style = PicoTheme.typography.titleSmall)
        CardSettings.shapes.chunked(4).forEach { row ->
            SegmentControl {
                row.forEach { kind ->
                    SegmentItem(
                        selected = CardSettings.shape == kind,
                        onClick = { CardSettings.selectShape(kind) },
                        title = { Text(CardLabels.SHAPES[kind] ?: kind.name) },
                    )
                }
            }
        }
        Text("焦段", style = PicoTheme.typography.labelMedium)
        SegmentControl {
            CardSettings.focalPresetsMm.forEach { mm ->
                SegmentItem(
                    selected = abs(CardSettings.liveFocalMm - mm) < 0.5f,
                    onClick = { CardSettings.selectFocal(mm) },
                    title = { Text("${mm.roundToInt()}") },
                )
            }
        }
        SegmentControl {
            CardAnchor.values().forEach { a ->
                SegmentItem(
                    selected = CardSettings.anchor == a,
                    onClick = { CardSettings.selectAnchor(a) },
                    title = { Text(CardLabels.anchor(a)) },
                )
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
            Button(onClick = { CardSettings.requestReset() }, size = ButtonDefaults.Small) { Text("复位") }
            Button(onClick = { CardSettings.requestShutter() }, size = ButtonDefaults.Small) { Text("拍照") }
        }
        proSummary(AppState.pro)?.let { Text(it, style = PicoTheme.typography.bodySmall) }
        Text(
            "快门线：捏住卡片下方的按钮，它会留在手里，拇指按向食指侧面就拍照；张开手放下按钮。" +
                "也可以直接用拇指按住挂着的按钮。捏住卡片或右上角把手拖动，另一只手也捏住卡片边缘可拉伸缩放。" +
                "捏住面板下方的小圆点可以移动面板。",
            style = PicoTheme.typography.bodySmall,
        )
    }
}

/**
 * Short hint next to the shutter-cable button for the first [CardSettings.CABLE_HINT_SHOTS]
 * cable shots ([held]: the button is in the hand).
 */
@Composable
internal fun CableHint(held: Boolean) {
    Column(Modifier.padding(horizontal = 12.dp, vertical = 6.dp)) {
        Text(if (held) "拇指按向食指侧面拍照" else "捏住按钮，拇指按下拍照", style = PicoTheme.typography.titleSmall)
        Text(
            if (held) "张开手放下按钮" else "也可以用拇指直接按住按钮",
            style = PicoTheme.typography.bodySmall,
            color = PicoTheme.colorScheme.labelSecondary,
        )
    }
}

/** "定时 3 秒 · 连拍 3 张 · 包围曝光 · +0.7 EV · 日光", or null when everything is default. */
internal fun proSummary(p: ProSettings): String? {
    val parts = mutableListOf<String>()
    if (p.timerSeconds > 0) parts += "定时 ${p.timerSeconds} 秒"
    if (p.burstCount > 1) parts += "连拍 ${p.burstCount} 张"
    if (p.bracketing) parts += "包围曝光"
    if (abs(p.exposureEv) >= 0.05f) parts += String.format(Locale.US, "%+.1f EV", p.exposureEv)
    if (p.whiteBalance != WhiteBalance.AUTO) parts += p.whiteBalance.label
    return if (parts.isEmpty()) null else "专业：" + parts.joinToString(" · ")
}
