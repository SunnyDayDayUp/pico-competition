package com.example.gesturecamera.p9b56714c.dock

import android.util.Log
import com.pico.spatial.core.ecs.Component
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.EntityQueryCondition
import com.pico.spatial.core.ecs.SceneUpdateContext
import com.pico.spatial.core.ecs.System
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.tracking.hmd.HMDTrackingProvider

/**
 * State of the dock's body-follow, set on the dock root entity. Holds the head-pose source, the
 * panel entity it moves and the grab disc under it; [DockFollowSystem] advances it every frame
 * (SpatialView `update` only runs on recomposition, a System runs per frame with a delta time).
 *
 * Dragging (from the disc's `detectSpatialDragGesture` callbacks, main thread): [beginDrag],
 * [dragBy] (world metres, accumulated until the next frame), [endDrag]; see [DockFollower].
 */
internal class DockFollowComponent : Component() {
    var hmd: HMDTrackingProvider? = null
    var panel: Entity? = null
    var disc: Entity? = null
    /** Uniform scale that gives the panel its intended physical width (set from composition). */
    var panelScale: Float = 1f
    /** Unscaled panel height in metres (from its measured size); the disc sits below it. */
    var panelHeightM: Float = 0.06f
    val follower = DockFollower()
    private var appliedScale = Float.NaN
    private var loggedRecenters = -1
    private var pendingBegin = false
    private var pendingEnd = false
    private var dx = 0f
    private var dy = 0f
    private var dz = 0f

    fun beginDrag() {
        pendingBegin = true
        pendingEnd = false
        dx = 0f
        dy = 0f
        dz = 0f
    }

    fun dragBy(world: Vector3) {
        dx += world.x
        dy += world.y
        dz += world.z
    }

    fun endDrag() {
        pendingEnd = true
    }

    /** Back to the default placement (centred below the eye line). */
    fun resetPlacement() {
        follower.resetPlacement()
        Log.i("GestureCam", "DOCK placement reset")
    }

    fun step(root: Entity, dt: Float) {
        val provider = hmd ?: return
        val target = panel ?: return
        val head = provider.latestData.hmdPose
        // No pose yet (provider pending): leave the dock where it is.
        if (head.position == Vector3.ZERO) return
        if (pendingBegin) {
            pendingBegin = false
            follower.beginDrag()
        }
        if (follower.isDragging) follower.dragBy(dx, dy, dz)
        dx = 0f
        dy = 0f
        dz = 0f
        val forward = head.rotation.rotateVector(Vector3(0f, 0f, -1f))
        val p = head.position
        var pose = follower.step(p.x, p.y, p.z, forward.x, forward.y, forward.z, dt)
        if (pendingEnd) {
            pendingEnd = false
            follower.endDrag()
            val (yaw, pitch, dist) = follower.placement
            Log.i("GestureCam", "DOCK user placement yawOffset=%.0f pitchDown=%.0f distance=%.2f".format(yaw, pitch, dist))
            pose = follower.step(p.x, p.y, p.z, forward.x, forward.y, forward.z, 0f)
        }
        val worldRotation = Quat(Vector3.UP, pose.yawRad) * Quat(Vector3(1f, 0f, 0f), pose.tiltRad)
        target.components[TransformComponent::class.java]?.apply {
            setPosition(root.convertPositionFrom(Vector3(pose.x, pose.y, pose.z), null))
            setQuaternion(root.convertRotationFrom(worldRotation, null))
            if (appliedScale != panelScale) {
                setScaleVector(Vector3(panelScale, panelScale, panelScale))
                appliedScale = panelScale
            }
        }
        disc?.components?.get(TransformComponent::class.java)?.apply {
            val below = panelHeightM * panelScale / 2f + DOCK_DISC_GAP_M + DOCK_DISC_DIAMETER_M / 2f
            val offset = worldRotation.rotateVector(Vector3(0f, -below, 0.002f))
            setPosition(root.convertPositionFrom(Vector3(pose.x + offset.x, pose.y + offset.y, pose.z + offset.z), null))
            setQuaternion(root.convertRotationFrom(worldRotation, null))
        }
        if (loggedRecenters != follower.recenters) {
            loggedRecenters = follower.recenters
            Log.i(
                "GestureCam",
                "DOCK placed #${follower.recenters} at %.2f,%.2f,%.2f yaw=%.0f scale=%.2f"
                    .format(pose.x, pose.y, pose.z, Math.toDegrees(pose.yawRad.toDouble()), panelScale),
            )
        }
    }
}

/** Grab disc under the dock: diameter and gap below the panel's bottom edge (metres). */
internal const val DOCK_DISC_DIAMETER_M = 0.024f
internal const val DOCK_DISC_GAP_M = 0.012f

/** Per-frame driver of every [DockFollowComponent] (registered while the dock is composed). */
class DockFollowSystem : System() {
    override fun update(context: SceneUpdateContext) {
        context.scene
            .queryEntity(EntityQueryCondition.hasComponent(DockFollowComponent::class.java))
            .forEach { entity -> entity.components[DockFollowComponent::class.java]?.step(entity, context.deltaTime) }
        super.update(context)
    }
}
