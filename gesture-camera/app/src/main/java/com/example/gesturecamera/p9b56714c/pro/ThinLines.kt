package com.example.gesturecamera.p9b56714c.pro

import com.example.gesturecamera.p9b56714c.content.quatFromBasis
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelComponent
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.Vector3
import gesturecamera.recognition.Vec3
import kotlin.math.sqrt

/**
 * A pool of thin line segments in the local XY plane of [parent], drawn as stretched unit boxes
 * (the same technique as FrameOutline). Per draw: [begin], any number of [line] calls, [end];
 * unused entities are disabled.
 *
 * [unitBox] and every material passed to [line] must be global (`toGlobal()`) and owned by the
 * caller, who closes them on dispose: entities ref-count their ModelComponent resources, and a
 * material swapped out of every entity would otherwise be released (device crash 2026-12-14,
 * see FrameOutline). ModelComponent is only replaced when a segment's material changes, and
 * `enabled` is only written on a change.
 */
class ThinLines(private val parent: Entity, private val unitBox: MeshResource, private val capacity: Int) {
    private val entities = ArrayList<Entity>(capacity)
    private val materials = arrayOfNulls<UnlitMaterial>(capacity)
    private val shown = BooleanArray(capacity)
    private var used = 0

    fun begin() {
        used = 0
    }

    /** Adds a segment (x0, y0) → (x1, y1) with [thickness], [z] towards the viewer. */
    fun line(x0: Float, y0: Float, x1: Float, y1: Float, thickness: Float, z: Float, material: UnlitMaterial) {
        if (used >= capacity) return
        val i = used++
        if (i >= entities.size) entities += Entity().also { parent.addChild(it) }
        val e = entities[i]
        if (materials[i] !== material) {
            e.components.set(ModelComponent(unitBox, material))
            materials[i] = material
        }
        val dx = x1 - x0
        val dy = y1 - y0
        val len = sqrt(dx * dx + dy * dy)
        val dir = if (len > 1e-6f) Vec3(dx / len, dy / len, 0f) else Vec3(1f, 0f, 0f)
        e.components.get<TransformComponent>()?.apply {
            setPosition(Vector3((x0 + x1) / 2f, (y0 + y1) / 2f, z))
            setQuaternion(quatFromBasis(dir, Vec3(-dir.y, dir.x, 0f), Vec3(0f, 0f, 1f)))
            setScaleVector(Vector3(len + thickness, thickness, thickness))
        }
        if (!shown[i]) {
            e.enabled = true
            shown[i] = true
        }
    }

    /** Adds a segment between two points in [parent]'s local 3D space (square cross-section). */
    fun line3(a: Vec3, b: Vec3, thickness: Float, material: UnlitMaterial) {
        if (used >= capacity) return
        val i = used++
        if (i >= entities.size) entities += Entity().also { parent.addChild(it) }
        val e = entities[i]
        if (materials[i] !== material) {
            e.components.set(ModelComponent(unitBox, material))
            materials[i] = material
        }
        val d = b - a
        val len = d.length()
        val dir = if (len > 1e-6f) d / len else Vec3(1f, 0f, 0f)
        var side = Vec3(0f, 0f, 1f) cross dir
        if (side.length() < 1e-3f) side = Vec3(0f, 1f, 0f) cross dir
        side = side.normalized()
        val third = dir cross side
        e.components.get<TransformComponent>()?.apply {
            setPosition(Vector3((a.x + b.x) / 2f, (a.y + b.y) / 2f, (a.z + b.z) / 2f))
            setQuaternion(quatFromBasis(dir, side, third))
            setScaleVector(Vector3(len + thickness, thickness, thickness))
        }
        if (!shown[i]) {
            e.enabled = true
            shown[i] = true
        }
    }

    fun end() {
        for (i in used until entities.size) {
            if (shown[i]) {
                entities[i].enabled = false
                shown[i] = false
            }
        }
    }

    /** Disables every segment. */
    fun clear() {
        begin()
        end()
    }
}
