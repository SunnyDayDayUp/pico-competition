package com.example.gesturecamera.p9b56714c.help

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.example.gesturecamera.p9b56714c.dock.AppWindow
import com.example.gesturecamera.p9b56714c.dock.TrackWindowOpen
import com.pico.spatial.ui.design.Divider
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.design.TitleBar

/** Help window default / minimum size (dp). */
internal val HELP_WINDOW_WIDTH = 600.dp
internal val HELP_WINDOW_HEIGHT = 760.dp
internal val HELP_WINDOW_MIN_WIDTH = 480.dp
internal val HELP_WINDOW_MIN_HEIGHT = 400.dp

/** One gesture → frame pair (项目构想.md 3.1: every frame is paired with its gesture). */
private class GestureHelp(val frame: String, val gesture: String, val howTo: String)

private val GESTURES =
    listOf(
        GestureHelp("矩形", "双手 L 形", "两只手的拇指和食指各比一个 L，摆成对角。双手一起倾斜时边框也倾斜（可在设置里锁定水平）"),
        GestureHelp("矩形", "单手 L 形", "拇指和食指张成 L，其余手指收起；按设置里的比例补全另外三个角"),
        GestureHelp("小圆", "OK 手势", "拇指和食指围成圈，其余三指伸直。手要侧着对自己，让眼睛看到圆圈"),
        GestureHelp("圆形", "单手 C 形", "拇指和食指张开成 C，不要碰上。同样侧着对自己"),
        GestureHelp("大圆", "双手 C 形", "两只手的 C 形相对，拼成一个圆"),
        GestureHelp("三角形 / 菱形", "双手指尖相碰", "两根食指尖相碰、两根拇指尖相碰。两根拇指连成一条平线是三角形，拇指相接成 V 字是菱形"),
        GestureHelp("宽幅 16:9", "双掌并排", "双手掌心朝前张开，左右并排，两手之间就是取景范围"),
        GestureHelp("爱心", "双手比心", "四指弯曲拼出上面的两个弧，拇指尖相接成下面的尖"),
    )

/**
 * Content of the help window (Planar WindowContainer
 * [com.example.gesturecamera.p9b56714c.HELP_WINDOW_ID]): gestures ↔ frames, the shutter flow,
 * card mode and pro settings. Text only for now; gesture illustrations come with the formal design.
 */
@Composable
internal fun HelpWindow(modifier: Modifier = Modifier) {
    TrackWindowOpen(AppWindow.HELP)
    Column(modifier) {
        TitleBar(modifier = Modifier.fillMaxWidth(), title = { Text("使用说明", fontWeight = FontWeight.Bold) })
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(start = 28.dp, end = 28.dp, bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Section("手势模式：比出手势就是边框")
            GESTURES.forEach { GestureRow(it) }
            Note("照片里最好没有手：边框取的是手围出的内部区域。")

            Divider()
            Section("怎么拍")
            Steps(
                "比出手势，出现白色细线框",
                "稳住手，沿线框的进度走满",
                "线框变成琥珀色，表示已锁定",
                "倒计时走完自动拍照；放下手后才能拍下一张",
            )
            Note("锁定前框的位置或大小还在变，进度会重新开始；倒计时中换了一个明显不同的框会取消这次拍摄。")

            Divider()
            Section("卡片模式")
            Bullet("在缩略栏切到「卡片」，眼前出现一张固定形状的取景卡片")
            Bullet("捏合（拇指尖碰食指尖）卡片或右上角把手：拖动卡片")
            Bullet("一只手捏住后，另一只手在卡片边上也捏合：双手拉开或靠拢来缩放，焦段 24–70mm")
            Bullet("拍照用快门线，像老式相机的快门线一样：捏住卡片下方快门线末端的按钮，按钮就留在这只手里，出现在食指旁边")
            Bullet("拿着按钮时，拇指用力按向食指侧面（食指中间那一节）：咔嚓一声就拍了。抬起拇指后才能再拍")
            Bullet("张开手（手指伸直），按钮回到卡片下方挂着")
            Bullet("不拿起来也可以：用拇指直接按住挂着的按钮约 0.1 秒")
            Bullet("卡片旁的面板里也有「拍照」按钮；「复位」把卡片、按钮和面板都放回原处")

            Divider()
            Section("专业模式（在设置里）")
            Bullet("曝光补偿 −2 到 +2 EV、白平衡、包围曝光：头显相机的曝光不能由应用控制，这几项都是拍完后对照片做的处理")
            Bullet("构图辅助线、水平仪：显示在取景边框上")
            Bullet("延时拍摄：锁定后再等 3 或 10 秒；连拍：每次拍 3 或 5 张")

            Divider()
            Section("窗口和缩略栏")
            Bullet("视野下方的缩略栏一直都在：控制、相册、设置、说明。打开的窗口按钮会亮起")
            Bullet("窗口用下方的系统横条移动或关闭；关掉后随时从缩略栏再打开")
            Bullet("缩略栏、卡片的焦段标签和设置面板下方都有一个小圆点：捏住小圆点拖动就能移动它们，松开就放在那里")
            Bullet("转身后约 1 秒，缩略栏会回到你面前，保持你放的位置（比如左下方）；设置里可以让它回到默认位置")
        }
    }
}

@Composable
private fun Section(text: String) {
    Text(text, style = PicoTheme.typography.titleSmall)
}

@Composable
private fun GestureRow(item: GestureHelp) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(16.dp), verticalAlignment = Alignment.Top) {
        Column(Modifier.width(132.dp)) {
            Text(item.frame, style = PicoTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
            Text(item.gesture, style = PicoTheme.typography.bodySmall, color = PicoTheme.colorScheme.labelSecondary)
        }
        Text(item.howTo, style = PicoTheme.typography.bodySmall, modifier = Modifier.weight(1f))
    }
}

@Composable
private fun Steps(vararg steps: String) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        steps.forEachIndexed { i, step ->
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("${i + 1}", style = PicoTheme.typography.bodyMedium, fontWeight = FontWeight.Bold, modifier = Modifier.width(20.dp))
                Text(step, style = PicoTheme.typography.bodyMedium, modifier = Modifier.weight(1f))
            }
        }
    }
}

@Composable
private fun Bullet(text: String) {
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("·", style = PicoTheme.typography.bodyMedium, modifier = Modifier.width(20.dp))
        Text(text, style = PicoTheme.typography.bodySmall, modifier = Modifier.weight(1f))
    }
}

@Composable
private fun Note(text: String) {
    Text(text, style = PicoTheme.typography.bodySmall, color = PicoTheme.colorScheme.labelSecondary)
}
