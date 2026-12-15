package com.example.gesturecamera.p9b56714c.content

import android.media.MediaActionSound
import android.util.Log
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.example.gesturecamera.p9b56714c.AppState
import com.example.gesturecamera.p9b56714c.camera.CameraPermission
import com.example.gesturecamera.p9b56714c.camera.PhotoCapturer
import com.example.gesturecamera.p9b56714c.card.CARD_PANEL_WIDTH_DP
import com.example.gesturecamera.p9b56714c.card.CableHint
import com.example.gesturecamera.p9b56714c.card.CardLabel
import com.example.gesturecamera.p9b56714c.card.CardSettings
import com.example.gesturecamera.p9b56714c.card.CardSettingsPanel
import com.example.gesturecamera.p9b56714c.card.CardVisuals
import com.example.gesturecamera.p9b56714c.dock.GrabDisc
import com.example.gesturecamera.p9b56714c.dock.UiDrag
import com.example.gesturecamera.p9b56714c.pro.FrameOverlay
import com.example.gesturecamera.p9b56714c.pro.ProCapture
import com.example.gesturecamera.p9b56714c.record.SessionRecorder
import com.example.gesturecamera.p9b56714c.settings.SettingsStore
import com.pico.spatial.core.coordinate.SpatialCoordinateSpaceConverter
import com.pico.spatial.core.ecs.AttachmentPanelComponent
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.tracking.hand.HandTrackingProvider
import com.pico.spatial.tracking.hmd.HMDTrackingProvider
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.foundation.content.AttachmentPanelStyle
import com.pico.spatial.ui.foundation.content.SpatialView
import com.pico.spatial.ui.foundation.gesture.TargetEntity
import com.pico.spatial.ui.foundation.gesture.detectSpatialDragGesture
import com.pico.spatial.ui.platform.LengthUnit
import com.pico.spatial.ui.platform.LocalPhysicalLengthConverter
import com.pico.spatial.ui.platform.Material
import gesturecamera.core.FrameState
import gesturecamera.core.card.CardConfig
import gesturecamera.core.card.CardController
import gesturecamera.core.card.CardGrab
import gesturecamera.core.card.CardEvent
import gesturecamera.core.card.CardOutput
import gesturecamera.core.card.UiZone
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.Vec3
import java.io.File
import kotlin.math.atan2
import kotlin.math.roundToInt

private const val TAG = "GestureCam"
private const val LABEL_ID = "card-label"
private const val PANEL_ID = "card-panel"
private const val HINT_ID = "card-cable-hint"

/** Physical size of the 2D attachments at [ATTACHMENT_REF_DEPTH_M]; they scale with card distance. */
private const val LABEL_TEXT_HEIGHT_M = 0.012f
private const val CARD_PANEL_WIDTH_M = 0.15f
private const val ATTACHMENT_REF_DEPTH_M = 0.5f
/**
 * Gaps between the card's bounding box and its label / panel, meters at the reference depth. The
 * label gap leaves room for its grab disc between the label and the card's top edge.
 */
private const val LABEL_GAP_M = 0.026f
private const val PANEL_GAP_M = 0.05f
/** Grab discs under the label and the panel: diameter and gap below the panel, at the reference depth. */
private const val DISC_DIAMETER_M = 0.016f
private const val DISC_GAP_M = 0.005f
/** Pinches starting this close to a disc (beyond its hit box) never grab the card / button. */
private const val DISC_ZONE_MARGIN_M = 0.012f
/** Natural line height of the label text (titleMedium), for the scale factor. */
private const val LABEL_TEXT_HEIGHT_DP = 24f

/** Mutable bits kept between samples. */
private class CardSceneState {
    var lastRecordedHands: Any? = null
    var captureCount = 0
    var appliedFocalSerial = 0
    var appliedResetSerial = 0
    var appliedShutterSerial = 0
    var lastSupport = ""
    var lastHands = ""
    val label = PanelLayout(PanelLayout.Kind.LABEL)
    val panel = PanelLayout(PanelLayout.Kind.PANEL)
    var panelShown = true
    var hint: Entity? = null
    var hintShown = true
    var hintKey = ""
    var lastFrame: ShapeFrame? = null
    /** True after the first controller update (the controller then knows the head pose). */
    var updated = false
}

/**
 * Placement of one of the card's 2D attachments (focal label, settings panel) and its grab disc.
 *
 * Default: laid out next to the card, scaled with the card's distance (constant angular size).
 * Once the user drags its disc it is **detached**: it keeps the position where it was dropped
 * *relative to the card* (card-local), a fixed scale, and turns (yaw) to face the viewer. Card-
 * relative rather than world-fixed because a head-locked card follows the head — a world-fixed
 * panel would be left behind when the user turns; for a world card the two are the same until the
 * card itself is moved. 复位 re-attaches it.
 */
private class PanelLayout(val kind: Kind) {
    enum class Kind { LABEL, PANEL }

    var entity: Entity? = null
    var disc: GrabDisc? = null
    /** Unscaled (natural) size in metres, from the measured layout size. */
    var naturalW = 0f
    var naturalH = 0f
    var detached = false
    /** Card-local origin when detached, and the distance scale frozen at the drag start. */
    var offset = Vec3.ZERO
    var frozenK = 1f
    var dragging = false
    /** World-space drag delta accumulated since the last sample. */
    var pendingDelta = Vec3.ZERO
    var lastKey = ""
    /** World position of the disc (for UI zones), null while hidden. */
    var discWorld: Vec3? = null
    var discScale = 1f
}

/**
 * Card mode (项目构想.md 3.1 模式二, 3.2 快门线, 3.4 卡片模式的元素): a fixed-shape viewfinder card the
 * user drags with a pinch (card or its top-right handle), scales with two pinches and fires with a
 * thumb press on the shutter-cable button — held in the hand like a cable release, or poked where
 * it hangs. All rules live in gesture-core [CardController] (thresholds in
 * [CardConfig], real PICO tracking → PinchConfig.depthWeight = 1, the default); this scene feeds
 * it the PICO hand and head samples and draws the result: outline ([FrameOutline]), handle / cable
 * / button / pinch dots ([CardVisuals]), grid and level ([FrameOverlay], from AppState.pro), the
 * focal label and a small settings panel ([CardSettings]) as attachments, each movable with a grab
 * disc under it ([GrabDisc], system drag gesture, see [PanelLayout]); a first-use hint next to the
 * cable button ([CableHint], until [CardSettings.CABLE_HINT_SHOTS] cable shots).
 *
 * UI drags: while a disc is dragged ([UiDrag]) the controller gets `uiBusy` (no card grabs, no
 * shutter), and pinches starting at a disc are excluded via [UiZone]s.
 *
 * Shutter → [ProCapture.shoot] (self-timer / burst from AppState.pro; exposure, white balance and
 * bracketing happen when the photo is saved). Pressing again during the self-timer cancels it.
 *
 * Logs: `CARD <event> t=…` for grab / release / scale / focal / shape / anchor / cable grab / drop /
 * thumb down-up / press (with source and measurements) / capture,
 * then `CAPTURE #n kind=… by=card t=…` (same format as gesture mode). Samples are recorded like
 * gesture mode, marked `;M=card`.
 */
@Composable
fun CardScene() {
    val context = LocalContext.current
    val handProvider = remember { HandTrackingProvider() }
    val hmdProvider = remember { HMDTrackingProvider() }
    DisposableEffect(handProvider, hmdProvider) {
        Log.i(TAG, "CARD scene start: hand tracking ${handProvider.start()}, HMD ${hmdProvider.start()}")
        onDispose {
            handProvider.stop()
            hmdProvider.stop()
            Log.i(TAG, "CARD scene stop")
        }
    }

    // Camera: same lifecycle as gesture mode (one scene at a time owns the shared capturer).
    val capturer = remember { PhotoCapturer.shared(context) }
    DisposableEffect(capturer) {
        capturer.start()
        onDispose {
            ProCapture.cancel("card scene closed")
            capturer.close()
        }
    }
    CameraPermission.Request(capturer, enabled = true)

    val recorder = remember {
        SessionRecorder(File(context.getExternalFilesDir(null), "recordings")).also {
            Log.i(TAG, "RECORDING file=${it.file.absolutePath} mode=card")
        }
    }
    DisposableEffect(recorder) { onDispose { recorder.close() } }
    val lifecycleOwner = LocalLifecycleOwner.current
    DisposableEffect(lifecycleOwner, recorder) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_PAUSE || event == Lifecycle.Event.ON_STOP) recorder.flush()
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }

    // Collected as state so SpatialView.update runs for every hand / head sample (see HomeStage).
    val handData by handProvider.dataFlow.collectAsState(initial = handProvider.latestData)
    val hmdData by hmdProvider.dataFlow.collectAsState(initial = hmdProvider.latestData)
    val proState by ProCapture.state.collectAsState()
    // Only what the label shows, so the scheduler's progress ticks do not recompose it.
    val countdownSeconds = proState.countdownSeconds
    val burstFired = proState.fired
    val burstCount = if (proState.active) proState.count else 0

    val controller = remember {
        CardController(CardConfig()).also {
            // Start from the current settings (they survive mode switches). The anchor is applied
            // after the first sample: switching to WORLD places the card from the current head pose.
            it.setShape(CardSettings.shape)
            it.setFocal(CardSettings.focalPresetMm)
        }
    }
    val root = remember { Entity() }
    val outline = remember { FrameOutline() }
    val visuals = remember { CardVisuals() }
    val overlay = remember { FrameOverlay() }
    val scene = remember { CardSceneState().apply {
        appliedFocalSerial = CardSettings.focalSerial
        appliedResetSerial = CardSettings.resetSerial
        appliedShutterSerial = CardSettings.shutterSerial
    } }
    DisposableEffect(outline, visuals, overlay) {
        onDispose {
            outline.release()
            visuals.release()
            overlay.release()
        }
    }

    // Shutter click on a cable press (Android MediaActionSound: the system camera sound).
    val click = remember { MediaActionSound().apply { load(MediaActionSound.SHUTTER_CLICK) } }
    DisposableEffect(click) { onDispose { click.release() } }

    // Grab discs of the label and the panel.
    val labelDisc = remember { GrabDisc(DISC_DIAMETER_M, "card-label-disc") }
    val panelDisc = remember { GrabDisc(DISC_DIAMETER_M, "card-panel-disc") }
    DisposableEffect(labelDisc, panelDisc) {
        scene.label.disc = labelDisc
        scene.panel.disc = panelDisc
        onDispose {
            UiDrag.end(LABEL_ID)
            UiDrag.end(PANEL_ID)
            labelDisc.release()
            panelDisc.release()
        }
    }
    val space = remember { arrayOfNulls<SpatialCoordinateSpaceConverter>(1) }
    fun dragModifier(layout: PanelLayout, disc: GrabDisc, id: String) =
        Modifier.pointerInput(disc) {
            detectSpatialDragGesture(
                context,
                TargetEntity.hit(disc.entity),
                onDragStart = { _, _ ->
                    UiDrag.begin(id)
                    disc.setActive(true)
                    layout.dragging = true
                },
                onDragEnd = { _ ->
                    layout.dragging = false
                    disc.setActive(false)
                    UiDrag.end(id)
                    Log.i(TAG, "CARD panel moved $id offset=${layout.offset}")
                },
                onDragCancel = { _ ->
                    layout.dragging = false
                    disc.setActive(false)
                    UiDrag.end(id)
                },
            ) { value ->
                val converter = space[0] ?: return@detectSpatialDragGesture
                val local = GrabDisc.dragDelta(converter, value.dragAmount)
                val a = root.convertPositionTo(Vector3(0f, 0f, 0f), null)
                val b = root.convertPositionTo(local, null)
                layout.pendingDelta = layout.pendingDelta + Vec3(b.x - a.x, b.y - a.y, b.z - a.z)
            }
        }

    // Attachment scale: natural dp size → wanted physical size at the reference depth.
    val lengthConverter = LocalPhysicalLengthConverter.current
    val density = LocalDensity.current
    fun pxToMeters(px: Int) = lengthConverter.dpToLength(with(density) { px.toDp() }, LengthUnit.Meters)
    val metersPerDp = lengthConverter.dpToLength(1.dp, LengthUnit.Meters)
    val labelScale = LABEL_TEXT_HEIGHT_M / (LABEL_TEXT_HEIGHT_DP * metersPerDp)
    val panelScale = CARD_PANEL_WIDTH_M / (CARD_PANEL_WIDTH_DP.value * metersPerDp)

    var labelFocal by remember { mutableIntStateOf(CardSettings.liveFocalMm) }
    var labelInRange by remember { mutableStateOf(true) }
    var hintHeld by remember { mutableStateOf(false) }

    SpatialView(
        modifier = dragModifier(scene.label, labelDisc, LABEL_ID).then(dragModifier(scene.panel, panelDisc, PANEL_ID)),
        attachments = {
            AttachmentPanel(
                LABEL_ID,
                style = AttachmentPanelStyle(backgroundMaterial = Material.Regular, cornerRadius = 12.dp),
                alignment = AttachmentPanelComponent.Alignment.BOTTOM_LEFT,
            ) {
                PicoTheme {
                    androidx.compose.foundation.layout.Box(
                        Modifier.onSizeChanged {
                            scene.label.naturalW = pxToMeters(it.width)
                            scene.label.naturalH = pxToMeters(it.height)
                        }
                    ) {
                        CardLabel(labelFocal, labelInRange, CardSettings.anchor, countdownSeconds, burstFired, burstCount)
                    }
                }
            }
            AttachmentPanel(
                PANEL_ID,
                style = AttachmentPanelStyle(backgroundMaterial = Material.Regular, cornerRadius = 20.dp),
                alignment = AttachmentPanelComponent.Alignment.CENTER_RIGHT,
            ) {
                PicoTheme {
                    androidx.compose.foundation.layout.Box(
                        Modifier.onSizeChanged {
                            scene.panel.naturalW = pxToMeters(it.width)
                            scene.panel.naturalH = pxToMeters(it.height)
                        }
                    ) {
                        CardSettingsPanel()
                    }
                }
            }
            AttachmentPanel(
                HINT_ID,
                style = AttachmentPanelStyle(backgroundMaterial = Material.Regular, cornerRadius = 12.dp),
                alignment = AttachmentPanelComponent.Alignment.CENTER_LEFT,
            ) {
                PicoTheme { CableHint(hintHeld) }
            }
        },
        update = { _, _ ->
            val support = "${handProvider.state}/${handProvider.supportState}"
            if (support != scene.lastSupport) {
                Log.i(TAG, "Hand tracking state: $support")
                scene.lastSupport = support
            }

            val hands = handData
            val hmd = hmdData.hmdPose
            val head =
                HeadPose(
                    position = hmd.position.toVec3(),
                    forward = hmd.rotation.rotateVector(Vector3(0f, 0f, -1f)).toVec3(),
                    up = hmd.rotation.rotateVector(Vector3.UP).toVec3(),
                )
            val now = recorder.sessionMillis()
            ProCapture.onHeadPose(head)

            val left = hands.left?.toHandJoints()
            val right = hands.right?.toHandJoints()
            if (hands !== scene.lastRecordedHands) {
                recorder.record(now, left, right, head, card = true)
                scene.lastRecordedHands = hands
            }
            val handsSummary = "left=${if (left != null) "seen" else "none"} right=${if (right != null) "seen" else "none"}"
            if (handsSummary != scene.lastHands) {
                Log.i(TAG, "Hands $handsSummary")
                scene.lastHands = handsSummary
            }

            applySettings(controller, scene)
            val zones = listOfNotNull(scene.label, scene.panel.takeIf { scene.panelShown }).mapNotNull { l ->
                l.discWorld?.let { UiZone(it, DISC_DIAMETER_M * l.discScale * 0.9f + DISC_ZONE_MARGIN_M) }
            }
            val out = controller.update(left, right, head, now, uiBusy = UiDrag.blocking(), uiZones = zones)
            scene.updated = true
            scene.lastFrame = out.frame
            for (e in out.events) Log.i(TAG, "CARD ${e.describe()} t=$now")
            val cablePress = out.events.any { it is CardEvent.Press && (it.source == "cable" || it.source == "thumb") }
            if (cablePress) {
                click.play(MediaActionSound.SHUTTER_CLICK)
                SettingsStore.countCableShot()
            }
            out.capture?.let { frame ->
                if (ProCapture.isCountingDown) {
                    ProCapture.cancel("card shutter pressed again")
                } else if (!ProCapture.isActive) {
                    scene.captureCount++
                    Log.i(TAG, "CAPTURE #${scene.captureCount} kind=${frame.kind} by=card t=$now")
                    ProCapture.shoot(frame, head, frame.kind, by = "card", liveFrame = { h -> controller.frameNow(h) })
                } else {
                    Log.i(TAG, "CARD press ignored: burst running t=$now")
                }
            }

            val pro = ProCapture.state.value
            val highlight = out.grab != CardGrab.NONE || out.pressed || pro.active
            outline.show(
                out.frame,
                if (highlight) FrameState.LOCKED else FrameState.PREVIEW,
                root,
                if (pro.countingDown) pro.countdownProgress else 0f,
            )
            visuals.show(out, root, now)
            val settings = AppState.pro
            overlay.show(out.frame, settings.grid, settings.levelIndicator, head.worldUp, root)
            placeAttachments(out, head, scene, labelScale, panelScale)
            hintHeld = out.buttonHeldBy != null
            placeHint(out, head, scene, labelScale)

            // Label / readouts: snapshot state ignores equal writes, so these only recompose on change.
            val focal = out.focalMm.takeIf { it.isFinite() }?.roundToInt() ?: 0
            labelFocal = focal
            labelInRange = out.focalInRange
            CardSettings.liveFocalMm = focal
            CardSettings.liveFocalInRange = out.focalInRange
            AppState.status = cardStatus(out, pro, left != null || right != null)
        },
    ) { content, attachments ->
        root.addChild(outline.root)
        root.addChild(overlay.root)
        root.addChild(visuals.root)
        root.addChild(visuals.pinchRoot)
        space[0] = content
        attachments.entity(LABEL_ID)?.let {
            visuals.attach(it)
            scene.label.entity = it
        }
        attachments.entity(PANEL_ID)?.let {
            visuals.attach(it)
            scene.panel.entity = it
        }
        attachments.entity(HINT_ID)?.let {
            visuals.attach(it)
            scene.hint = it
        }
        visuals.attach(labelDisc.entity)
        visuals.attach(panelDisc.entity)
        content.addEntity(root)
    }
}

/** Applies UI changes from [CardSettings] to the controller (events are logged on the next update). */
private fun applySettings(c: CardController, s: CardSceneState) {
    if (CardSettings.shape != c.kind) c.setShape(CardSettings.shape)
    if (s.updated && CardSettings.anchor != c.anchor) c.setAnchor(CardSettings.anchor)
    if (CardSettings.focalSerial != s.appliedFocalSerial) {
        s.appliedFocalSerial = CardSettings.focalSerial
        c.setFocal(CardSettings.focalPresetMm)
    }
    if (CardSettings.resetSerial != s.appliedResetSerial) {
        s.appliedResetSerial = CardSettings.resetSerial
        c.resetPlacement()
        s.label.detached = false
        s.panel.detached = false
        Log.i(TAG, "CARD reset placement (panels re-attached)")
    }
    if (CardSettings.shutterSerial != s.appliedShutterSerial) {
        s.appliedShutterSerial = CardSettings.shutterSerial
        c.requestShutter()
    }
}

/**
 * Places the label (above the card's top-left corner) and the panel (left of the card) with their
 * grab discs centred below them. Attached panels keep a constant angular size (scaled with the
 * card's distance); detached ones keep their drop point and scale and face the viewer
 * ([PanelLayout]). Transforms are only written on a visible change.
 */
private fun placeAttachments(out: CardOutput, head: HeadPose, s: CardSceneState, labelScale: Float, panelScale: Float) {
    val f = out.frame
    val k = (f.center - head.position).length().coerceIn(0.2f, 5f) / ATTACHMENT_REF_DEPTH_M
    val hw = f.width / 2f
    val hh = f.height / 2f
    val show = CardSettings.showPanel
    s.panel.entity?.let { p ->
        if (s.panelShown != show) {
            p.enabled = show
            s.panel.disc?.entity?.enabled = show
            s.panelShown = show
        }
    }
    val headLocal = local3(f, head.position)
    placePanel(s.label, f, Vec3(-hw, hh + LABEL_GAP_M * k, 0f), k, labelScale, headLocal)
    if (show) placePanel(s.panel, f, Vec3(-hw - PANEL_GAP_M * k, 0f, 0f), k, panelScale, headLocal) else s.panel.discWorld = null
}

private fun placePanel(l: PanelLayout, f: ShapeFrame, defaultOrigin: Vec3, k: Float, baseScale: Float, headLocal: Vec3) {
    if (l.dragging && !l.detached) {
        l.detached = true
        l.offset = defaultOrigin
        l.frozenK = k
    }
    if (l.pendingDelta != Vec3.ZERO) {
        val d = l.pendingDelta
        l.pendingDelta = Vec3.ZERO
        if (l.detached) l.offset = l.offset + Vec3(d dot f.right, d dot f.up, d dot f.normal)
    }
    val kk = if (l.detached) l.frozenK else k
    val origin = if (l.detached) l.offset else defaultOrigin
    val scale = baseScale * kk
    // Detached: turn about the card's up axis so the panel's +Z points at the eye.
    val yaw = if (l.detached) atan2(headLocal.x - origin.x, headLocal.z - origin.z) else 0f
    val w = l.naturalW * scale
    val h = l.naturalH * scale
    val below = (DISC_GAP_M + DISC_DIAMETER_M / 2f) * kk
    val discOffset = when (l.kind) {
        PanelLayout.Kind.LABEL -> Vec3(w / 2f, -below, 0.002f) // origin = bottom-left
        PanelLayout.Kind.PANEL -> Vec3(-w / 2f, -h / 2f - below, 0.002f) // origin = right-centre
    }
    val c = kotlin.math.cos(yaw)
    val sn = kotlin.math.sin(yaw)
    val disc = origin + Vec3(discOffset.x * c + discOffset.z * sn, discOffset.y, -discOffset.x * sn + discOffset.z * c)
    l.discWorld = f.center + f.right * disc.x + f.up * disc.y + f.normal * disc.z
    l.discScale = kk
    val key = "${mm(origin)}/${mm(disc)}/${(scale * 1e4f).roundToInt()}/${(yaw * 200f).roundToInt()}"
    if (key == l.lastKey) return
    l.lastKey = key
    val rotation = Quat(Vector3.UP, yaw)
    l.entity?.components?.get<TransformComponent>()?.apply {
        setPosition(origin.toVector3())
        setQuaternion(rotation)
        setScaleVector(Vector3(scale))
    }
    l.disc?.place(disc.toVector3(), rotation, kk)
}

/** Places (or hides) the first-use hint to the right of the cable button. */
private fun placeHint(out: CardOutput, head: HeadPose, s: CardSceneState, labelScale: Float) {
    val e = s.hint ?: return
    val show = CardSettings.cableShots < CardSettings.CABLE_HINT_SHOTS
    if (show != s.hintShown) {
        e.enabled = show
        s.hintShown = show
    }
    if (!show) return
    val f = out.frame
    val k = (out.button - head.position).length().coerceIn(0.2f, 5f) / ATTACHMENT_REF_DEPTH_M
    val b = local3(f, out.button)
    val p = b + Vec3(out.buttonRadius * 1.8f + 0.01f * k, 0f, 0.004f)
    val key = "${mm(p)}/${(k * 100).roundToInt()}"
    if (key == s.hintKey) return
    s.hintKey = key
    e.components.get<TransformComponent>()?.apply {
        setPosition(p.toVector3())
        setScaleVector(Vector3(labelScale * 0.9f * k))
    }
}

private fun local3(f: ShapeFrame, p: Vec3): Vec3 {
    val d = p - f.center
    return Vec3(d dot f.right, d dot f.up, d dot f.normal)
}

private fun mm(v: Vec3) = "${(v.x * 1000).roundToInt()},${(v.y * 1000).roundToInt()},${(v.z * 1000).roundToInt()}"

private fun cardStatus(out: CardOutput, pro: ProCapture.State, handsSeen: Boolean): String =
    when {
        pro.countingDown -> "卡片 · 定时 ${pro.countdownSeconds} 秒后拍摄（再按一次快门取消）"
        pro.active && pro.count > 1 -> "卡片 · 连拍 ${pro.fired}/${pro.count}"
        out.grab == CardGrab.SCALE -> "卡片 · 双手拉伸缩放中"
        out.grab == CardGrab.DRAG -> "卡片 · 拖动中，松开捏合放下"
        out.pressed -> "卡片 · 快门按下"
        out.buttonHeldBy != null -> "卡片 · 快门线在手里：拇指按向食指侧面拍照，张开手放下"
        !handsSeen -> "卡片 · 请把手举到眼前"
        else -> "卡片 · 捏住下方的快门线按钮，拇指按下拍照"
    }
