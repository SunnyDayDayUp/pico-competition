package com.example.gesturecamera.p9b56714c.pro

import com.example.gesturecamera.p9b56714c.GridOverlay
import com.example.gesturecamera.p9b56714c.content.quatFromBasis
import com.example.gesturecamera.p9b56714c.content.toVector3
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Vector3
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeOutlines
import gesturecamera.recognition.Vec3
import kotlin.math.abs
import kotlin.math.roundToInt

/**
 * Composition aids drawn inside any [ShapeFrame] (pro mode, 项目构想.md 9): a grid (三分线 /
 * 中心十字) and a level indicator (水平仪), as thin lines clipped to the frame's outline.
 *
 * Level indicator: a line through the centre that stays level with gravity, plus two short ticks
 * fixed to the frame's horizontal; it turns amber when the frame is within ±1° of level (the
 * photo's horizon is then straight). Card frames are always gravity-level by construction, so
 * there it always reads level; it matters for tilted gesture frames.
 *
 * Usage (like FrameOutline): add [root] as a direct child of the scene entity `space`, call
 * [show] every sample (null frame hides), [release] on dispose. Segment transforms are only
 * rewritten when the frame size / shape / settings / rounded roll change.
 */
class FrameOverlay(
    private val lineThickness: Float = 0.0012f,
    maxSegments: Int = 16,
) {
    val root = Entity()

    // Global resources (see FrameOutline / ThinLines for why), closed in [release].
    private val unitBox = MeshResource.createBox(Vector3(1f, 1f, 1f), 0f).apply { toGlobal() }
    private val gridMaterial =
        UnlitMaterial.create().apply {
            setBaseColor(Color4(1f, 1f, 1f, 0.45f))
            toGlobal()
        }
    private val levelMaterial =
        UnlitMaterial.create().apply {
            setBaseColor(Color4(1f, 1f, 1f, 0.85f))
            toGlobal()
        }
    private val levelOkMaterial =
        UnlitMaterial.create().apply {
            setBaseColor(Color4.fromLinearHex("FFB000FF"))
            toGlobal()
        }

    private val lines = ThinLines(root, unitBox, maxSegments)
    private var lastKey: String? = null
    private var rootShown = false

    init {
        root.enabled = false
    }

    /**
     * Places the overlay on [frame] (world space; null hides it). [space] is the entity whose local
     * space [root] lives in; [worldUp] is gravity's up (HeadPose.worldUp).
     */
    fun show(frame: ShapeFrame?, grid: GridOverlay, level: Boolean, worldUp: Vec3, space: Entity) {
        if (frame == null || (grid == GridOverlay.NONE && !level)) {
            setShown(false)
            return
        }
        root.components.get<TransformComponent>()?.apply {
            setPosition(space.convertPositionFrom(frame.center.toVector3(), null))
            setQuaternion(space.convertRotationFrom(quatFromBasis(frame.right, frame.up, frame.normal), null))
        }
        val up = if (level) OverlayGeometry.gravityUpLocal(frame, worldUp) else null
        val roll = if (level) OverlayGeometry.rollDeg(frame, worldUp) else null
        // Rebuild only on a visible change (0.2° steps for the level line).
        val key = "${frame.kind}/${mm(frame.width)}/${mm(frame.height)}/$grid/$level/${roll?.let { (it * 5f).roundToInt() }}"
        if (key != lastKey) {
            lastKey = key
            rebuild(frame, grid, up, roll)
        }
        setShown(true)
    }

    private fun rebuild(frame: ShapeFrame, grid: GridOverlay, up: Pair<Float, Float>?, roll: Float?) {
        val poly = ShapeOutlines.path(frame.kind, frame.width, frame.height)
        lines.begin()
        for (s in OverlayGeometry.gridLines(grid, frame.width, frame.height)) {
            for (c in OverlayGeometry.clip(s, poly)) lines.line(c.x0, c.y0, c.x1, c.y1, lineThickness, Z, gridMaterial)
        }
        if (up != null) {
            val ok = OverlayGeometry.isLevel(roll)
            val m = if (ok) levelOkMaterial else levelMaterial
            val (horizon, ticks) = OverlayGeometry.levelLines(frame.width, frame.height, up)
            for (c in OverlayGeometry.clip(horizon, poly)) lines.line(c.x0, c.y0, c.x1, c.y1, lineThickness * 1.5f, Z, m)
            for (t in ticks) for (c in OverlayGeometry.clip(t, poly)) lines.line(c.x0, c.y0, c.x1, c.y1, lineThickness * 1.5f, Z, m)
        }
        lines.end()
    }

    private fun setShown(v: Boolean) {
        if (v == rootShown) return
        root.enabled = v
        rootShown = v
    }

    /** Drops the persistence of the shared resources; call when the scene is disposed. */
    fun release() {
        unitBox.close()
        gridMaterial.close()
        levelMaterial.close()
        levelOkMaterial.close()
    }

    private companion object {
        /** Slightly in front of the outline plane so crossings with the outline do not z-fight. */
        const val Z = 0.0003f

        fun mm(v: Float) = (abs(v) * 1000f).roundToInt()
    }
}
