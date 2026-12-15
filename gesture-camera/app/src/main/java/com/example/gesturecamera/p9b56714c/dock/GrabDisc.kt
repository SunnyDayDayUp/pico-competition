package com.example.gesturecamera.p9b56714c.dock

import com.pico.spatial.core.coordinate.SpatialCoordinateSpaceConverter
import com.pico.spatial.core.ecs.CollisionComponent
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.HoverEffectComponent
import com.pico.spatial.core.ecs.InteractableComponent
import com.pico.spatial.core.ecs.ModelComponent
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.ViewCoordinateSpace
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.PhysicsMaterialResource
import com.pico.spatial.core.ecs.resource.ShapeResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.ui.geometry.Offset3D

/**
 * The small round grab handle centred under a panel (like the disc under PICO's own windows):
 * pinch it (direct, eye-hand or ray) and drag to move the panel.
 *
 * Built on the documented entity interaction path (spatial-sdk_interaction_spatial-gesture.md,
 * implement-basic-interactions-for-3d-objects.md): the disc entity has [CollisionComponent] +
 * [InteractableComponent] (required to receive gestures) and [HoverEffectComponent] (the system
 * hover highlight). The owning SpatialView listens with `detectSpatialDragGesture(context,
 * TargetEntity.hit(disc.entity), …)` and converts each pixel `dragAmount` with [dragDelta] (the
 * conversion used by app-reference ModelEntityExamples.kt). While dragged the disc is drawn
 * brighter and larger ([setActive]). There is no SDK "ornament / grabber" for Stage attachments:
 * the system caption bar exists only for WindowContainers.
 *
 * [entity] has no parent; the owner adds it to its scene and places it. Call [release] on dispose
 * (the mesh and materials are global, see FrameOutline: swapped ModelComponent resources must be).
 */
internal class GrabDisc(diameter: Float, name: String) {
    private val mesh = MeshResource.createPlane(diameter, diameter, diameter / 2f).apply { toGlobal() }
    private val idle = unlit(Color4(1f, 1f, 1f, 0.6f))
    private val active = unlit(Color4(1f, 1f, 1f, 0.95f))
    private var isActive = false
    private var baseScale = 1f

    val entity =
        Entity().apply {
            setName(name)
            components.set(ModelComponent(mesh, idle))
            // Hit area larger than the visible disc (fingertips and rays are imprecise).
            components.set(
                CollisionComponent(
                    collisionShape = listOf(ShapeResource.createBox(Vector3(diameter * 1.8f, diameter * 1.8f, 0.02f))),
                    physicsMaterial = PhysicsMaterialResource(),
                )
            )
            components.set(InteractableComponent())
            components.set(HoverEffectComponent())
        }

    fun setActive(on: Boolean) {
        if (on == isActive) return
        isActive = on
        entity.components.set(ModelComponent(mesh, if (on) active else idle))
        entity.components.get<TransformComponent>()?.setScaleVector(Vector3(baseScale * if (on) 1.25f else 1f))
    }

    /** Places the disc in its parent's space; [scale] multiplies the built diameter. */
    fun place(position: Vector3, rotation: Quat, scale: Float) {
        baseScale = scale
        entity.components.get<TransformComponent>()?.apply {
            setPosition(position)
            setQuaternion(rotation)
            setScaleVector(Vector3(scale * if (isActive) 1.25f else 1f))
        }
    }

    fun release() {
        mesh.close()
        idle.close()
        active.close()
    }

    companion object {
        private fun unlit(c: Color4) =
            UnlitMaterial.create().apply {
                setBaseColor(c)
                toGlobal()
            }

        /**
         * A drag's pixel delta (view coordinate space) → metres in the SpatialView root entity's
         * space: the difference of two converted points, so the origin offset cancels.
         */
        fun dragDelta(content: SpatialCoordinateSpaceConverter, px: Offset3D): Vector3 {
            val origin = content.convertPosition(Vector3(0f, 0f, 0f), ViewCoordinateSpace.Local, content.localSpatialCoordinateSpace)
            val end = content.convertPosition(Vector3(px.x, px.y, px.z), ViewCoordinateSpace.Local, content.localSpatialCoordinateSpace)
            return Vector3(end.x - origin.x, end.y - origin.y, end.z - origin.z)
        }
    }
}
