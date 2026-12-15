package com.example.gesturecamera.p9b56714c.card

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import gesturecamera.core.card.CARD_FOCAL_PRESETS_MM
import gesturecamera.core.card.CARD_SHAPES
import gesturecamera.core.card.CardAnchor
import gesturecamera.core.card.CardConfig
import gesturecamera.recognition.ShapeKind

/**
 * Card-mode settings and live readouts, shared by the card scene (Stage) and any 2D UI (the small
 * panel next to the card, and the control window if it shows card settings). Separate composition
 * roots, so the state lives in this singleton (like AppState). Main thread only.
 *
 * UI writes go through the `select…` / `request…` functions; the card scene applies them to its
 * CardController on the next sample. One-shot requests (focal preset, reset, shutter) are serial
 * counters, so choosing the same preset again after scaling still applies it.
 */
object CardSettings {
    private val defaults = CardConfig()

    /** Shapes and focal presets offered (phase 1: 8 shapes, 24–70 mm, docs R-105). */
    val shapes: List<ShapeKind> = CARD_SHAPES
    val focalPresetsMm: List<Float> = CARD_FOCAL_PRESETS_MM

    var shape by mutableStateOf(defaults.defaultShape)
        private set

    var anchor by mutableStateOf(defaults.defaultAnchor)
        private set

    /** Last chosen preset (the live focal changes with scaling / walking, see [liveFocalMm]). */
    var focalPresetMm by mutableFloatStateOf(defaults.defaultFocalMm)
        private set

    var focalSerial by mutableIntStateOf(0)
        private set

    var resetSerial by mutableIntStateOf(0)
        private set

    var shutterSerial by mutableIntStateOf(0)
        private set

    /** Show the settings panel next to the card (the control window may offer the same settings). */
    var showPanel by mutableStateOf(true)

    /**
     * Shots taken with the cable release (held or poked). The hint next to the button is shown
     * while this is below [CABLE_HINT_SHOTS]; persisted by SettingsStore.
     */
    var cableShots by mutableIntStateOf(0)
        internal set

    const val CABLE_HINT_SHOTS = 3

    /** Equivalent focal now, rounded to 1 mm (written by the card scene). */
    var liveFocalMm by mutableIntStateOf(defaults.defaultFocalMm.toInt())
        internal set

    /** False when a world card is seen outside 24–70 mm (written by the card scene). */
    var liveFocalInRange by mutableStateOf(true)
        internal set

    fun selectShape(kind: ShapeKind) {
        require(kind in shapes) { "$kind is not a card shape" }
        shape = kind
    }

    fun selectAnchor(a: CardAnchor) {
        anchor = a
    }

    fun selectFocal(mm: Float) {
        focalPresetMm = mm
        focalSerial++
    }

    /**
     * Puts the card back in front of the eyes at the default size (keeps shape and anchor), drops
     * a held cable button and puts moved card panels back next to the card.
     */
    fun requestReset() {
        resetSerial++
    }

    /** Fires the shutter from the UI (same as the cable button). */
    fun requestShutter() {
        shutterSerial++
    }
}

/** Chinese labels for card UI. */
internal object CardLabels {
    val SHAPES =
        mapOf(
            ShapeKind.RECT to "3:2",
            ShapeKind.SQUARE to "方",
            ShapeKind.ROUNDED_RECT to "圆角",
            ShapeKind.CIRCLE to "圆",
            ShapeKind.HEART to "爱心",
            ShapeKind.STAR to "星",
            ShapeKind.HEXAGON to "六边",
            ShapeKind.TREE to "树",
        )

    fun anchor(a: CardAnchor) =
        when (a) {
            CardAnchor.HEAD -> "跟着头走"
            CardAnchor.WORLD -> "摆在空间里"
        }
}
