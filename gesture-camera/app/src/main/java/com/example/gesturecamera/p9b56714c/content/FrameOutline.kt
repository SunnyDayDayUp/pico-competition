package com.example.gesturecamera.p9b56714c.content

import gesturecamera.core.FrameState
import gesturecamera.core.ShutterOutput
import gesturecamera.core.ShutterPhase
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeOutlines
import gesturecamera.recognition.Vec3
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelComponent
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import kotlin.math.sqrt

/**
 * Thin-line outline of any [ShapeFrame] (rectangle, circle, heart…), drawn as a chain of thin
 * boxes along [ShapeOutlines.path] — the same vector outline the simulator and photo masks use.
 *
 * Visual states follow 项目构想.md 3.4: PREVIEW = translucent white, LOCKED = warm amber.
 * A progress stroke (opaque white, thicker) runs along the outline from its first point:
 * the aim progress while PREVIEW, the countdown while LOCKED (see [show]).
 * Line thickness is fixed in meters so the outline stays thin at arm's length.
 */
class FrameOutline(
    private val lineThickness: Float = 0.002f,
    private val progressThickness: Float = 0.0035f,
    maxSegments: Int = 128,
) {
    val root = Entity()

    // Global (persisted) resources: entities ref-count their ModelComponent resources, so
    // swapping every segment to the locked material released the unused preview material and
    // the next swap back crashed ("closed UnlitMaterial", device test 2026-12-14). Closed in
    // [release].
    private val unitBox = MeshResource.createBox(Vector3(1f, 1f, 1f), 0f).apply { toGlobal() }
    private val previewMaterial =
        UnlitMaterial.create().apply {
            setBaseColor(Color4(1f, 1f, 1f, 0.6f))
            toGlobal()
        }
    private val lockedMaterial =
        UnlitMaterial.create().apply {
            setBaseColor(Color4.fromLinearHex("FFB000FF"))
            toGlobal()
        }
    private val progressMaterial =
        UnlitMaterial.create().apply {
            setBaseColor(Color4(1f, 1f, 1f, 1f))
            toGlobal()
        }

    /** Drops the persistence of the shared resources; call when the scene is disposed. */
    fun release() {
        unitBox.close()
        previewMaterial.close()
        lockedMaterial.close()
        progressMaterial.close()
    }

    private val segments = List(maxSegments) { segment(previewMaterial) }

    /** Material currently set on each segment, so ModelComponent is only replaced on a change. */
    private val segmentMaterial = Array<UnlitMaterial>(maxSegments) { previewMaterial }

    /** The filled part of the edge where the progress ends (its material never changes). */
    private val partial = segment(progressMaterial)

    init {
        segments.forEach {
            it.enabled = false
            root.addChild(it)
        }
        partial.enabled = false
        root.addChild(partial)
        root.enabled = false
    }

    /** Places the outline without a progress stroke. */
    fun show(frame: ShapeFrame?, state: FrameState, space: Entity) = show(frame, state, space, 0f)

    /**
     * Places the outline from a shutter output: aim progress while tracking, countdown progress
     * during the countdown, no progress stroke otherwise.
     */
    fun show(out: ShutterOutput, space: Entity) {
        val progress = when (out.phase) {
            ShutterPhase.TRACKING -> out.aimProgress
            ShutterPhase.COUNTDOWN -> out.countdownProgress
            else -> 0f
        }
        show(out.frame, out.state, space, progress)
    }

    /**
     * Places the outline. [frame] is in world space; [space] is the entity whose local space the
     * outline root lives in (used for world → local conversion). The first [progress] (0..1) of
     * the outline length is drawn with the progress material: pass the aim progress in PREVIEW
     * and the countdown progress when LOCKED.
     */
    fun show(frame: ShapeFrame?, state: FrameState, space: Entity, progress: Float) {
        if (frame == null || state == FrameState.IDLE) {
            root.enabled = false
            return
        }
        val base = if (state == FrameState.LOCKED) lockedMaterial else previewMaterial

        val worldRotation = quatFromBasis(frame.right, frame.up, frame.normal)
        root.components.get<TransformComponent>()?.apply {
            setPosition(space.convertPositionFrom(frame.center.toVector3(), null))
            setQuaternion(space.convertRotationFrom(worldRotation, null))
        }

        // Local outline in the frame plane (x right, y up); one thin box per edge.
        val pts = ShapeOutlines.path(frame.kind, frame.width, frame.height)
        val n = minOf(pts.size, segments.size)
        var total = 0f
        for (i in 0 until n) total += edgeLength(pts, i)
        var filled = total * progress.coerceIn(0f, 1f)
        var partialShown = false

        for ((i, seg) in segments.withIndex()) {
            if (i >= n) {
                seg.enabled = false
                continue
            }
            val (x0, y0) = pts[i]
            val (x1, y1) = pts[(i + 1) % pts.size]
            val len = edgeLength(pts, i)
            when {
                filled >= len -> {
                    setMaterial(i, progressMaterial)
                    place(seg, x0, y0, x1, y1, progressThickness, PROGRESS_Z)
                }
                filled > 0f -> {
                    // Split this edge: progress piece (shared entity) + base remainder.
                    val k = filled / len
                    val xm = x0 + (x1 - x0) * k
                    val ym = y0 + (y1 - y0) * k
                    place(partial, x0, y0, xm, ym, progressThickness, PROGRESS_Z)
                    partialShown = true
                    setMaterial(i, base)
                    place(seg, xm, ym, x1, y1, lineThickness, 0f)
                }
                else -> {
                    setMaterial(i, base)
                    place(seg, x0, y0, x1, y1, lineThickness, 0f)
                }
            }
            filled -= len
            seg.enabled = true
        }
        partial.enabled = partialShown
        root.enabled = true
    }

    private fun setMaterial(i: Int, material: UnlitMaterial) {
        if (segmentMaterial[i] === material) return
        segments[i].components.set(ModelComponent(unitBox, material))
        segmentMaterial[i] = material
    }

    private fun edgeLength(pts: List<Pair<Float, Float>>, i: Int): Float {
        val (x0, y0) = pts[i]
        val (x1, y1) = pts[(i + 1) % pts.size]
        val dx = x1 - x0
        val dy = y1 - y0
        return sqrt(dx * dx + dy * dy)
    }

    /** Stretches the unit box [e] from (x0, y0) to (x1, y1) with thickness [t], [z] towards the viewer. */
    private fun place(e: Entity, x0: Float, y0: Float, x1: Float, y1: Float, t: Float, z: Float) {
        val dx = x1 - x0
        val dy = y1 - y0
        val len = sqrt(dx * dx + dy * dy)
        val dir = if (len > 1e-6f) Vec3(dx / len, dy / len, 0f) else Vec3(1f, 0f, 0f)
        e.components.get<TransformComponent>()?.apply {
            setPosition(Vector3((x0 + x1) / 2f, (y0 + y1) / 2f, z))
            setQuaternion(quatFromBasis(dir, Vec3(-dir.y, dir.x, 0f), Vec3(0f, 0f, 1f)))
            setScaleVector(Vector3(len + t, t, t))
        }
    }

    private fun segment(material: UnlitMaterial) =
        Entity().apply { components.set(ModelComponent(unitBox, material)) }

    private companion object {
        /** Progress boxes sit slightly in front (towards the viewer) so they cover the base line. */
        const val PROGRESS_Z = 0.0005f
    }
}

fun Vec3.toVector3() = Vector3(x, y, z)

fun Vector3.toVec3() = Vec3(x, y, z)

/** Rotation whose local X/Y/Z axes map to the given orthonormal world axes. */
fun quatFromBasis(x: Vec3, y: Vec3, z: Vec3): Quat {
    // Rotation matrix columns are x, y, z: m[row][col].
    val m00 = x.x
    val m10 = x.y
    val m20 = x.z
    val m01 = y.x
    val m11 = y.y
    val m21 = y.z
    val m02 = z.x
    val m12 = z.y
    val m22 = z.z
    val trace = m00 + m11 + m22
    return when {
        trace > 0f -> {
            val s = sqrt(trace + 1f) * 2f
            Quat((m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, 0.25f * s)
        }
        m00 > m11 && m00 > m22 -> {
            val s = sqrt(1f + m00 - m11 - m22) * 2f
            Quat(0.25f * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s)
        }
        m11 > m22 -> {
            val s = sqrt(1f + m11 - m00 - m22) * 2f
            Quat((m01 + m10) / s, 0.25f * s, (m12 + m21) / s, (m02 - m20) / s)
        }
        else -> {
            val s = sqrt(1f + m22 - m00 - m11) * 2f
            Quat((m02 + m20) / s, (m12 + m21) / s, 0.25f * s, (m10 - m01) / s)
        }
    }.normalize()
}
