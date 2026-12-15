package com.example.gesturecamera.p9b56714c.dock

import android.util.Log
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.setValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.example.gesturecamera.p9b56714c.AppState
import com.example.gesturecamera.p9b56714c.CaptureMode
import com.pico.spatial.core.ecs.AttachmentPanelComponent
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.coordinate.SpatialCoordinateSpaceConverter
import com.pico.spatial.core.ecs.System
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.tracking.hmd.HMDTrackingProvider
import com.pico.spatial.ui.design.Icon
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.SegmentControl
import com.pico.spatial.ui.design.SegmentControlDefaults
import com.pico.spatial.ui.design.SegmentItem
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.design.ToggleButton
import com.pico.spatial.ui.design.ToggleButtonDefaults
import com.pico.spatial.ui.design.containerCornerRadius
import com.pico.spatial.ui.design.itemContentPadding
import com.pico.spatial.ui.design.textStyle
import com.pico.spatial.ui.foundation.content.SpatialView
import com.pico.spatial.ui.foundation.gesture.TargetEntity
import com.pico.spatial.ui.foundation.gesture.detectSpatialDragGesture
import com.pico.spatial.ui.foundation.material.backgroundMaterial
import com.pico.spatial.ui.platform.LengthUnit
import com.pico.spatial.ui.platform.LocalPhysicalLengthConverter
import com.pico.spatial.ui.platform.Material
import com.pico.spatial.ui.platform.containers.LocalSpatialNavigator

private const val TAG = "GestureCam"
private const val DOCK_PANEL_ID = "dock"
private const val DOCK_DRAG_ID = "dock"

/**
 * Physical width the dock is scaled to (metres). At [DockFollowConfig.distance] 0.85 m this is
 * about 28° of view: large enough to hit with a hand ray, small enough to stay out of the way.
 */
private const val DOCK_TARGET_WIDTH_M = 0.42f

/**
 * The dock (缩略栏): an always-present glass bar in the Stage, low in the field of view, with one
 * button per window (active while that window is open) and the 手势 / 卡片 mode switch. It cannot
 * be closed, so a window closed with its caption-bar X can always be reopened here.
 *
 * Placement: below the horizontal eye line ([DockFollowConfig.pitchDownDeg]), centred on the
 * heading, lazily re-centred by [DockFollowSystem] when the user turns away for a while. Framing
 * happens at eye level (and mostly landscape), so the bottom keeps the dock out of the frames;
 * looking down brings it into view.
 *
 * Moving it: the round grab disc centred under the bar ([GrabDisc], system drag gesture). The drop
 * point is kept as an offset from the body heading and the lazy follow keeps that offset
 * ([DockFollower]); while dragging, [UiDrag] is set so other scenes ignore the pinch.
 *
 * Also owns the window lifecycle tied to the Stage: opens the control window on the first resume
 * and closes every window when the Stage goes away.
 */
/** Dock requests from other composition roots (windows). Main thread only. */
internal object DockControls {
    var placementResetSerial by mutableIntStateOf(0)
        private set

    fun requestPlacementReset() {
        placementResetSerial++
    }
}

@Composable
internal fun DockLayer() {
    val navigator = LocalSpatialNavigator.current
    StageWindowLifecycle()

    val hmd = remember { HMDTrackingProvider() }
    DisposableEffect(hmd) {
        Log.i(TAG, "DOCK HMD start: ${hmd.start()}")
        onDispose { hmd.stop() }
    }
    DisposableEffect(Unit) {
        System.register(DockFollowSystem::class.java)
        onDispose { System.unregister(DockFollowSystem::class.java) }
    }
    val follow = remember { DockFollowComponent().also { it.hmd = hmd } }
    val resetSerial = DockControls.placementResetSerial
    LaunchedEffect(resetSerial) { if (resetSerial > 0) follow.resetPlacement() }
    // Read in the Stage composition (documented home of panelSize / the converter), not inside the
    // attachment, whose composition may not provide LocalPhysicalLengthConverter.
    val density = LocalDensity.current
    val converter = LocalPhysicalLengthConverter.current
    val root = remember { Entity() }
    val disc = remember { GrabDisc(DOCK_DISC_DIAMETER_M, "dock-grab-disc") }
    DisposableEffect(root) {
        onDispose {
            UiDrag.end(DOCK_DRAG_ID)
            follow.panel = null
            follow.disc = null
            root.destroy()
            disc.release()
        }
    }
    val context = LocalContext.current
    // The SpatialView content (a coordinate converter), captured when the content is built.
    val space = remember { arrayOfNulls<SpatialCoordinateSpaceConverter>(1) }

    SpatialView(
        modifier =
            Modifier.pointerInput(disc) {
                detectSpatialDragGesture(
                    context,
                    TargetEntity.hit(disc.entity),
                    onDragStart = { _, _ ->
                        UiDrag.begin(DOCK_DRAG_ID)
                        disc.setActive(true)
                        follow.beginDrag()
                    },
                    onDragEnd = { _ ->
                        follow.endDrag()
                        disc.setActive(false)
                        UiDrag.end(DOCK_DRAG_ID)
                    },
                    onDragCancel = { _ ->
                        follow.endDrag()
                        disc.setActive(false)
                        UiDrag.end(DOCK_DRAG_ID)
                    },
                ) { value ->
                    val converter = space[0] ?: return@detectSpatialDragGesture
                    val local = GrabDisc.dragDelta(converter, value.dragAmount)
                    // Root-relative metres → Stage (container) metres, where the follower works.
                    val a = root.convertPositionTo(Vector3(0f, 0f, 0f), null)
                    val b = root.convertPositionTo(local, null)
                    follow.dragBy(Vector3(b.x - a.x, b.y - a.y, b.z - a.z))
                }
            },
        attachments = {
            AttachmentPanel(DOCK_PANEL_ID, alignment = AttachmentPanelComponent.Alignment.CENTER) {
                PicoTheme {
                    DockBar(
                        onOpen = { navigator.openAppWindow(it) },
                        onSizePx = { px, heightPx ->
                            val meters = converter.dpToLength(with(density) { px.toDp() }, LengthUnit.Meters)
                            if (meters > 0f) {
                                follow.panelScale = (DOCK_TARGET_WIDTH_M / meters).coerceIn(0.2f, 5f)
                                follow.panelHeightM = converter.dpToLength(with(density) { heightPx.toDp() }, LengthUnit.Meters)
                                Log.i(TAG, "DOCK width=${px}px=%.3fm scale=%.2f".format(meters, follow.panelScale))
                            }
                        },
                    )
                }
            }
        },
    ) { content, attachments ->
        space[0] = content
        root.components.set(follow)
        root.addChild(disc.entity)
        follow.disc = disc.entity
        attachments.entity(DOCK_PANEL_ID)?.let { panel ->
            follow.panel = panel
            root.addChild(panel)
        } ?: Log.w(TAG, "DOCK attachment entity missing")
        content.addEntity(root)
    }
}

/**
 * Opens the control window on the Stage's first resume (later resumes leave the user's choice
 * alone: closed windows come back from the dock), and closes all windows with the Stage.
 */
@Composable
private fun StageWindowLifecycle() {
    val navigator = LocalSpatialNavigator.current
    val lifecycleOwner = LocalLifecycleOwner.current
    DisposableEffect(navigator, lifecycleOwner) {
        var openedOnce = false
        val observer = LifecycleEventObserver { _, event ->
            Log.i(TAG, "STAGE lifecycle $event open=${AppState.openWindows}")
            if (event == Lifecycle.Event.ON_RESUME && !openedOnce) {
                openedOnce = true
                if (!AppWindow.CONTROL.isOpen) navigator.openAppWindow(AppWindow.CONTROL)
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose {
            lifecycleOwner.lifecycle.removeObserver(observer)
            AppWindow.entries.forEach { navigator.closeWindowContainer(it.id, it.tag) }
        }
    }
}

@Composable
private fun DockBar(onOpen: (AppWindow) -> Unit, onSizePx: (Int, Int) -> Unit) {
    Row(
        modifier =
            Modifier.onSizeChanged { size -> if (size.width > 0) onSizePx(size.width, size.height) }
                .clip(RoundedCornerShape(40.dp))
                .backgroundMaterial(enable = true, style = Material.Regular)
                .padding(horizontal = 16.dp, vertical = 12.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        AppWindow.entries.forEach { window ->
            // Active (checked) while the window is open; tapping always opens / brings it forward.
            ToggleButton(
                checked = window.isOpen,
                onCheckedChange = { onOpen(window) },
                size = ToggleButtonDefaults.Max,
                leadingIcon = {
                    Icon(painterResource(window.icon), contentDescription = null, modifier = Modifier.size(24.dp))
                },
            ) {
                Text(window.label)
            }
        }
        Spacer(Modifier.width(8.dp))
        ModeSwitch(Modifier.width(180.dp))
    }
}

/** 手势 / 卡片 segmented switch writing [AppState.mode]; used by the dock and the control window. */
@Composable
internal fun ModeSwitch(modifier: Modifier = Modifier) {
    val size = SegmentControlDefaults.Regular
    SegmentControl(modifier = modifier.height(size.height), cornerRadius = size.containerCornerRadius()) {
        CaptureMode.entries.forEach { mode ->
            SegmentItem(
                selected = AppState.mode == mode,
                onClick = {
                    if (AppState.mode != mode) {
                        Log.i(TAG, "SETTINGS mode=$mode")
                        AppState.mode = mode
                    }
                },
                title = { Text(mode.label) },
                contentPadding = size.itemContentPadding(),
                textStyle = size.textStyle(),
            )
        }
    }
}
