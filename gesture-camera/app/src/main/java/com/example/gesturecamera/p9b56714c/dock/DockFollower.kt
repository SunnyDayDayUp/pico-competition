package com.example.gesturecamera.p9b56714c.dock

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.hypot
import kotlin.math.sin

/** Tunables of the dock's lazy body-follow; all distances in metres, angles in degrees. */
internal data class DockFollowConfig(
    /** Distance from the eye to the dock centre. */
    val distance: Float = 0.85f,
    /** How far below the horizontal eye line the dock sits (independent of head pitch). */
    val pitchDownDeg: Float = 30f,
    /** Re-centre when the head yaw is this far from the dock's yaw … */
    val yawThresholdDeg: Float = 35f,
    /** … or the head moved this far horizontally / vertically from where the dock was placed … */
    val moveThreshold: Float = 0.5f,
    val heightThreshold: Float = 0.25f,
    /** … for at least this long (seconds), so a quick glance sideways does not drag the dock. */
    val dwellSeconds: Float = 1.0f,
    /** Exponential smoothing time constant of the re-centre motion (seconds). */
    val smoothingSeconds: Float = 0.25f,
    /** The motion stops once the dock is this close to the target. */
    val settleYawDeg: Float = 1.5f,
    val settleDistance: Float = 0.02f,
    /** Limits of a user placement (drag with the grab disc): distance from the eye … */
    val minDistance: Float = 0.35f,
    val maxDistance: Float = 1.6f,
    /** … angle below the horizontal (negative = above) … */
    val minPitchDownDeg: Float = -40f,
    val maxPitchDownDeg: Float = 75f,
    /** … and sideways offset from the body heading. */
    val maxYawOffsetDeg: Float = 100f,
)

/** Pose of the dock centre in world (Stage) space; the panel faces the eye (+Z towards it). */
internal data class DockPose(
    val x: Float,
    val y: Float,
    val z: Float,
    /** Yaw (radians, about +Y): 0 = in front along -Z. */
    val yawRad: Float,
    /** Tilt about the panel's X axis (radians, negative = top leans away so it faces up to the eye). */
    val tiltRad: Float,
)

/**
 * Lazy body-follow for the dock (pure logic, unit-tested). The dock anchor (head position + yaw)
 * stays put while the user frames; only when the head has turned more than
 * [DockFollowConfig.yawThresholdDeg] (or walked away) for longer than
 * [DockFollowConfig.dwellSeconds] does it glide back in front. Pitch never moves it: it always
 * sits [DockFollowConfig.pitchDownDeg] below the horizontal, so looking down brings it into view
 * and looking at the scene keeps it out of the framing area.
 *
 * **User placement** (drag with the grab disc, [beginDrag] / [dragTo] / [endDrag]): while dragged
 * the dock sits where the hand puts it and turns to face the eye; on release the drop point is
 * stored as an offset from the body heading — yaw offset, angle below the horizontal and distance
 * — and the follow keeps that offset: after a re-centre the dock comes back to the same spot
 * relative to the new heading (e.g. low-left stays low-left). The yaw test then treats looking at
 * the dock as "inside" too, so turning towards a dock placed off to the side does not chase it
 * further away. Offsets are clamped to the config limits. [resetPlacement] restores the default.
 */
internal class DockFollower(private val config: DockFollowConfig = DockFollowConfig()) {
    private var initialized = false
    private var anchorX = 0f
    private var anchorY = 0f
    private var anchorZ = 0f
    private var anchorYaw = 0f
    private var outsideFor = 0f

    // User placement relative to the anchor (defaults: centred, config pitch / distance).
    private var yawOffset = 0f
    private var pitchDown = rad(config.pitchDownDeg)
    private var distance = config.distance
    private var dragging = false
    private var dragX = 0f
    private var dragY = 0f
    private var dragZ = 0f
    private var lastHx = 0f
    private var lastHy = 0f
    private var lastHz = 0f

    /** True once the user has moved the dock (until [resetPlacement]). */
    var userPlaced = false
        private set

    /** Placement offset now (for logs): yaw offset / pitch below horizontal (degrees), distance (m). */
    val placement: Triple<Float, Float, Float>
        get() = Triple(deg(yawOffset), deg(pitchDown), distance)

    /** True while the dock is gliding to a new place. */
    var moving = false
        private set

    /** Count of completed re-centres (for logs). */
    var recenters = 0
        private set

    /**
     * Advances by [dt] seconds with the head at ([hx], [hy], [hz]) looking along ([fx], [fy], [fz])
     * and returns the dock pose to show.
     */
    fun step(hx: Float, hy: Float, hz: Float, fx: Float, fy: Float, fz: Float, dt: Float): DockPose {
        // Looking almost straight up / down gives no usable heading: keep the last yaw.
        val horizontal = hypot(fx, fz)
        val headYaw = if (horizontal > 0.2f) atan2(-fx, -fz) else anchorYaw
        lastHx = hx
        lastHy = hy
        lastHz = hz
        if (!initialized) {
            snap(hx, hy, hz, headYaw)
            initialized = true
            if (!dragging) return pose()
        }
        if (dragging) {
            outsideFor = 0f
            return facing(dragX, dragY, dragZ, hx, hy, hz)
        }
        val dYaw = wrap(headYaw - anchorYaw)
        val dMove = hypot(hx - anchorX, hz - anchorZ)
        val dHeight = abs(hy - anchorY)
        if (moving) {
            val a = 1f - exp(-dt.coerceAtLeast(0f) / config.smoothingSeconds)
            anchorYaw = wrap(anchorYaw + dYaw * a)
            anchorX += (hx - anchorX) * a
            anchorY += (hy - anchorY) * a
            anchorZ += (hz - anchorZ) * a
            if (abs(dYaw) < rad(config.settleYawDeg) && dMove < config.settleDistance && dHeight < config.settleDistance) {
                moving = false
                recenters++
            }
        } else {
            val threshold = rad(config.yawThresholdDeg)
            val awayFromDock = abs(wrap(headYaw - (anchorYaw + yawOffset))) > threshold
            val outside =
                (abs(dYaw) > threshold && awayFromDock) || dMove > config.moveThreshold || dHeight > config.heightThreshold
            outsideFor = if (outside) outsideFor + dt else 0f
            if (outsideFor >= config.dwellSeconds) {
                moving = true
                outsideFor = 0f
            }
        }
        return pose()
    }

    /** Starts a user drag from the dock's current pose. */
    fun beginDrag() {
        val p = pose()
        dragX = p.x
        dragY = p.y
        dragZ = p.z
        dragging = true
        moving = false
        outsideFor = 0f
    }

    /** Moves the dragged dock centre by a world-space delta (metres). */
    fun dragBy(dx: Float, dy: Float, dz: Float) {
        if (!dragging) return
        dragX += dx
        dragY += dy
        dragZ += dz
    }

    /**
     * Ends the drag: re-anchors at the current head position (keeping the body heading) and
     * stores the drop point as the placement offset (clamped).
     */
    fun endDrag() {
        if (!dragging) return
        dragging = false
        anchorX = lastHx
        anchorY = lastHy
        anchorZ = lastHz
        val vx = dragX - anchorX
        val vy = dragY - anchorY
        val vz = dragZ - anchorZ
        val flat = hypot(vx, vz)
        distance = hypot(flat, vy).coerceIn(config.minDistance, config.maxDistance)
        pitchDown = atan2(-vy, flat).coerceIn(rad(config.minPitchDownDeg), rad(config.maxPitchDownDeg))
        if (flat > 1e-3f) {
            val maxOff = rad(config.maxYawOffsetDeg)
            yawOffset = wrap(atan2(-vx, -vz) - anchorYaw).coerceIn(-maxOff, maxOff)
        }
        userPlaced = true
        outsideFor = 0f
    }

    /** Back to the default placement (centred below the eye line). */
    fun resetPlacement() {
        yawOffset = 0f
        pitchDown = rad(config.pitchDownDeg)
        distance = config.distance
        userPlaced = false
    }

    val isDragging: Boolean
        get() = dragging

    /** Pose at ([x], [y], [z]) facing the eye at ([hx], [hy], [hz]). */
    private fun facing(x: Float, y: Float, z: Float, hx: Float, hy: Float, hz: Float): DockPose {
        val vx = hx - x
        val vy = hy - y
        val vz = hz - z
        // The panel's +Z points at the eye: yaw θ has +Z = (sin θ, 0, cos θ).
        val yaw = atan2(vx, vz)
        val tilt = -atan2(vy, hypot(vx, vz))
        return DockPose(x, y, z, yaw, tilt)
    }

    private fun snap(hx: Float, hy: Float, hz: Float, yaw: Float) {
        anchorX = hx
        anchorY = hy
        anchorZ = hz
        anchorYaw = yaw
        outsideFor = 0f
        moving = false
    }

    private fun pose(): DockPose {
        val pitch = pitchDown
        val yaw = anchorYaw + yawOffset
        val ahead = distance * cos(pitch)
        // Forward for yaw θ is (-sin θ, 0, -cos θ).
        return DockPose(
            x = anchorX - sin(yaw) * ahead,
            y = anchorY - distance * sin(pitch),
            z = anchorZ - cos(yaw) * ahead,
            yawRad = yaw,
            tiltRad = -pitch,
        )
    }

    private fun rad(deg: Float) = (deg * PI / 180.0).toFloat()

    private fun deg(rad: Float) = (rad * 180.0 / PI).toFloat()

    private fun wrap(a: Float): Float {
        var r = a
        val twoPi = (2 * PI).toFloat()
        while (r > PI) r -= twoPi
        while (r < -PI) r += twoPi
        return r
    }
}
