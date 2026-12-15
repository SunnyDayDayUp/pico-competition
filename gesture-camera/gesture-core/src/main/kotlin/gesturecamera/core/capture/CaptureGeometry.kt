package gesturecamera.core.capture

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.ShapeOutlines
import gesturecamera.recognition.Vec3
import gesturecamera.recognition.ViewBasis
import gesturecamera.recognition.hand.HandClearance
import gesturecamera.recognition.hand.HandClearanceConfig
import gesturecamera.recognition.hand.ImageObstacles
import gesturecamera.recognition.hand.ImageProjector
import gesturecamera.recognition.hand.P2
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * Pinhole intrinsics of the rectified VST image, in pixels of a [width] × [height] image.
 * Image convention (SpatialML docs, uvTo3DInCameraSpace / camera-to-Stage guide): origin at the
 * top-left pixel, u to the right, v downwards; `u = cx + fx·x/d`, `v = cy − fy·y/d` for a
 * camera-space point with +x right, +y up and depth d in front of the camera.
 */
data class CameraIntrinsics(
    val fx: Float,
    val fy: Float,
    val cx: Float,
    val cy: Float,
    val width: Int,
    val height: Int,
) {
    fun isPlausible(): Boolean =
        listOf(fx, fy, cx, cy).all { it.isFinite() } && fx > 1f && fy > 1f &&
            cx > 0f && cx < width && cy > 0f && cy < height

    companion object {
        /**
         * K the headset reported for the left rectified camera at 3248×2464 (PICO OS 6.3.1,
         * 2026-12-14 log). Used before the first readback of a session (e.g. to preview the
         * hands-free crop) and by the offline analysis.
         */
        val HEADSET_3248 = CameraIntrinsics(2065.5898f, 2089.4355f, 1623.5f, 1231.5f, 3248, 2464)

        /**
         * Parses the 3×3 `cameraMatrixResult` of `rectifiedVSTAccess` (9 values). The storage order
         * is not documented, so both layouts are accepted: row-major `[fx 0 cx; 0 fy cy; 0 0 1]`
         * (cx at index 2) or its transpose (cx at index 6). Returns null when neither fits.
         */
        fun fromMatrix(k: FloatArray, width: Int, height: Int): CameraIntrinsics? {
            if (k.size != 9 || k.any { !it.isFinite() }) return null
            val rowMajor = abs(k[6]) < 1e-3f && abs(k[7]) < 1e-3f && abs(k[8] - 1f) < 1e-3f
            val colMajor = abs(k[2]) < 1e-3f && abs(k[5]) < 1e-3f && abs(k[8] - 1f) < 1e-3f
            val intr =
                when {
                    rowMajor -> CameraIntrinsics(k[0], k[4], k[2], k[5], width, height)
                    colMajor -> CameraIntrinsics(k[0], k[4], k[6], k[7], width, height)
                    else -> return null
                }
            return intr.takeIf { it.isPlausible() }
        }
    }
}

/**
 * Pose of the camera whose image we crop (the left rectified VST camera), relative to the head
 * pose that HMD tracking reports (HeadPose: +x right, +y up, forward = −z in head axes).
 *
 * The public SpatialML Kotlin API (6.3.4) exposes the image, its timestamp and intrinsics, but
 * no camera-to-head extrinsic (the FaceLandmarker sample obtains one through a non-public native
 * `CameraSpaceToWorld` adapter). These values are therefore a configurable calibration. The
 * defaults are fitted offline (2026-12-14) to 26 fingertips marked in 8 headset debug frames
 * against the recorded hand joints (LM fit of offset + yaw/pitch/roll with the reported K):
 * reprojection error 245 px → 88 px RMS (full-resolution pixels, ≈ 2.4°; the rest is hand
 * tracking / marking noise). Re-check with `desktop-sim captures` overlays when hardware or OS
 * changes. Rotations are applied
 * yaw (about head +y), then pitch (about +x), then roll (about forward), all in degrees;
 * positive pitch looks up, positive yaw looks left, positive roll turns counter-clockwise.
 */
data class CameraExtrinsics(
    /** Camera optical centre in head axes, meters (x right, y up, z backwards: forward is −z). */
    val offset: Vec3 = Vec3(-0.034f, -0.008f, -0.001f),
    val yawDeg: Float = -0.3f,
    val pitchDeg: Float = 0.7f,
    val rollDeg: Float = -2.6f,
) {
    companion object {
        /**
         * The first, uncalibrated guess (left camera 3.2 cm left and 8 cm in front of the head pose,
         * R-333). Projecting the recorded hand joints with it missed the hands in the 2026-12-14
         * debug frames by ≈ 245 px RMS (hands drawn ≈ 1.3–1.6× too large: the camera is not 8 cm
         * in front of the reported head position).
         */
        val GUESS_2026_12_14 = CameraExtrinsics(Vec3(-0.032f, 0f, -0.08f), 0f, 0f, 0f)
    }
}

/** A camera placed in world (Stage) space: optical centre and orthonormal axes. */
data class CameraPose(val origin: Vec3, val right: Vec3, val up: Vec3, val forward: Vec3) {
    /** Pixel coordinates of a world point, or null when it is not in front of the camera. */
    fun project(p: Vec3, k: CameraIntrinsics): Pair<Float, Float>? {
        val rel = p - origin
        val d = rel dot forward
        if (d < MIN_DEPTH) return null
        return (k.cx + k.fx * (rel dot right) / d) to (k.cy - k.fy * (rel dot up) / d)
    }

    /**
     * Normalised camera coordinates (u = x/d right, v = y/d up, depth d), the camera's image plane
     * without intrinsics: hand clearance is computed here ([HandClearance]); multiply by fx for pixels.
     */
    val normalized: ImageProjector = ImageProjector { p ->
        val rel = p - origin
        val d = rel dot forward
        if (d < MIN_DEPTH) null else Triple((rel dot right) / d, (rel dot up) / d, d)
    }

    companion object {
        const val MIN_DEPTH = 0.05f

        /**
         * [head] with its framing viewpoint ([HeadPose.eye]) moved to the optical centre of the
         * camera mounted with [extrinsics]. Frames are then defined as the camera sees the hands,
         * so "inside the hands" in the frame is also inside the hands in the photo: the eye ↔
         * camera parallax (≈ 150 px for hands at 40 cm with the camera 3.4 cm off the head
         * centre) no longer forces the crop to shrink. The camera sits ≈ at the left eye, which
         * is what the user's left eye sees through the hands. Unchanged for a degenerate head.
         */
        fun framingHead(head: HeadPose, extrinsics: CameraExtrinsics): HeadPose =
            of(head, extrinsics)?.let { head.copy(eyeOffset = it.origin - head.position) } ?: head

        /** World pose of the camera mounted on [head] with [extrinsics]; null for a degenerate head. */
        fun of(head: HeadPose, extrinsics: CameraExtrinsics): CameraPose? {
            val f = head.forward.normalized()
            val u0 = head.up.projectOnPlane(f).normalized()
            if (f == Vec3.ZERO || u0 == Vec3.ZERO) return null
            val r0 = (f cross u0).normalized()
            // Head-local rotation, column vectors in head axes (x = right, y = up, z = back).
            var right = Vec3(1f, 0f, 0f)
            var up = Vec3(0f, 1f, 0f)
            var back = Vec3(0f, 0f, 1f)
            fun rot(axis: Vec3, deg: Float, v: Vec3): Vec3 {
                val a = Math.toRadians(deg.toDouble())
                val c = cos(a).toFloat()
                val s = sin(a).toFloat()
                // Rodrigues' rotation formula.
                return v * c + (axis cross v) * s + axis * ((axis dot v) * (1 - c))
            }
            // Yaw about head up, then pitch about the (yawed) right, then roll about the view axis.
            right = rot(Vec3(0f, 1f, 0f), extrinsics.yawDeg, right)
            back = rot(Vec3(0f, 1f, 0f), extrinsics.yawDeg, back)
            up = rot(right, extrinsics.pitchDeg, up)
            back = rot(right, extrinsics.pitchDeg, back)
            right = rot(back, extrinsics.rollDeg, right)
            up = rot(back, extrinsics.rollDeg, up)
            val b0 = f * -1f
            fun toWorld(v: Vec3) = r0 * v.x + u0 * v.y + b0 * v.z
            return CameraPose(
                origin = head.position + toWorld(extrinsics.offset),
                right = toWorld(right).normalized(),
                up = toWorld(up).normalized(),
                forward = toWorld(back).normalized() * -1f,
            )
        }
    }
}

/**
 * Where to sample the camera image for one photo.
 *
 * [quad] is the frame's bounding rectangle in image pixels, ordered top-left, top-right,
 * bottom-right, bottom-left **of the frame** (its own right/up axes, so a tilted frame comes out
 * upright, like desktop-sim `capture()`). The output bitmap is [outWidth] × [outHeight]; mapping
 * its corners (0,0), (W,0), (W,H), (0,H) onto [quad] is a homography (plane → image). [mask] is
 * the shape outline in output pixels for non-rectangular kinds (transparent outside), else null.
 * [insideFraction] is the share of the frame area that falls inside the camera image.
 */
data class CropPlan(
    val quad: List<Pair<Float, Float>>,
    val outWidth: Int,
    val outHeight: Int,
    val mask: List<Pair<Float, Float>>?,
    val insideFraction: Float,
    /** Factor by which the frame was pushed out along the eye rays (1 = literal outline). */
    val depthScale: Float,
    /** Hand clearance in the camera image; [CaptureClearance.NONE] when no hands were given. */
    val clearance: CaptureClearance = CaptureClearance.NONE,
)

/**
 * How the crop was kept free of the hands as the camera sees them (R-339). The crop is the frame
 * shrunk by [scale] towards [pivotX] / [pivotY] (same shape and aspect); a hand may still reach
 * [CaptureClearanceConfig.intrusionTolerance] into it. [rawScale] is the largest clear
 * scale; when it is below [CaptureClearanceConfig.minScale] the crop is clamped there
 * ([clamped], the photo is still taken). Gaps are signed, in camera pixels (positive = clear,
 * negative = a hand reaches that far into the crop): [gapBeforePx] for the unshrunk frame,
 * [gapAfterPx] for the crop. [eyeGapM] is the gap of the (unshrunk) frame in the viewer's eye
 * view, meters at the frame's distance. Gaps are [Float.MAX_VALUE] without hands.
 */
data class CaptureClearance(
    val hands: Int,
    val rawScale: Float,
    val scale: Float,
    val clamped: Boolean,
    val gapBeforePx: Float,
    val gapAfterPx: Float,
    val eyeGapM: Float,
    /** Point the crop shrank towards, as fractions of the frame's width / height from its centre (0, 0 = centre; ±0.5 = an edge). */
    val pivotX: Float = 0f,
    val pivotY: Float = 0f,
) {
    /** Crop centre offset from the frame centre, as fractions of the (unshrunk) frame's width / height. */
    val offsetX: Float get() = pivotX * (1f - scale)
    val offsetY: Float get() = pivotY * (1f - scale)

    /** One log line (`PHOTO clearance ...`). */
    fun describe(): String =
        "hands=$hands scale=%.3f raw=%.3f clamped=%s pivot=%+.1f,%+.1f gapBefore=%s gapAfter=%s eyeGap=%s".format(
            scale, rawScale, clamped, pivotX, pivotY, px(gapBeforePx), px(gapAfterPx),
            if (eyeGapM == Float.MAX_VALUE) "-" else "%.1fmm".format(eyeGapM * 1000f),
        )

    private fun px(v: Float) = if (v == Float.MAX_VALUE) "-" else "%.0fpx".format(v)

    companion object {
        val NONE = CaptureClearance(0, 1f, 1f, false, Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE)
    }
}

/** Tuning of the camera-view hand clearance. */
data class CaptureClearanceConfig(
    /** Hand model (same as the recognizers use in the eye view). */
    val hand: HandClearanceConfig = HandClearanceConfig.DEFAULT,
    /**
     * The crop never shrinks below this fraction of the frame: a hand in the middle of the frame
     * would otherwise leave a postage stamp. Clamped photos are still taken (and logged).
     */
    val minScale: Float = 0.5f,
    /** Shrinking towards an edge or corner instead of the centre must gain more than this scale. */
    val pivotPreference: Float = 0.02f,
    /**
     * How far the hand model may reach into the crop before it shrinks, as a fraction of the
     * crop's shorter side in the camera image (0.03 = 3 %: ≈ 13 px of a 430 px crop). Size matters
     * more than perfect hand exclusion (user feedback 2026-12-14): the model's edge is ±2–3 mm
     * of tracking noise, so a sliver is allowed rather than shrinking the whole photo for it.
     * 0 = strict (no intrusion at all).
     */
    val intrusionTolerance: Float = 0.03f,
) {
    /**
     * Hand model for a frame of [kind]: loop shapes (circle, triangle, diamond, heart) are made by
     * the thumb–index loop and use it without the curled middle/ring/little fingers, like their
     * recognizers ([HandClearanceConfig.otherFingers]); rectangles use the whole hand.
     */
    fun handFor(kind: ShapeKind): HandClearanceConfig = when (kind) {
        ShapeKind.CIRCLE, ShapeKind.TRIANGLE, ShapeKind.DIAMOND, ShapeKind.HEART -> hand.copy(otherFingers = false)
        else -> hand
    }
}

/**
 * Pure projection / crop / mask math for a photo (no Android, unit-tested on the JVM).
 *
 * Parallax: the user frames the scene from the eye ([HeadPose.position]), but the image comes from
 * a camera a few centimetres away. Projecting the hand-depth outline literally would crop what the
 * *camera* sees behind the hands, which is shifted from what the eye sees by about
 * offset / handDistance (≈ 4–8° at arm's length). Instead the frame is pushed out along the eye's
 * rays to [sceneDepthM] (a similar, larger frame in a parallel plane: same shape, same angular
 * size from the eye) and that is projected through the real camera pose. Phase 1 targets mid/far
 * subjects (项目构想.md; docs/否决与废弃记录.md R-104), so a fixed assumed depth is used; the
 * depth map (phase 2) can replace it. sceneDepthM = null projects the literal outline.
 */
object CaptureGeometry {
    /** Shapes saved as plain rectangles (no transparent mask). */
    fun isRectangular(kind: ShapeKind) = kind == ShapeKind.RECT || kind == ShapeKind.SQUARE

    /**
     * The hands a gesture photo must stay clear of: the hands **at the shutter**, because that is
     * the camera image the photo is cut from. The hands at lock defined the frame (so they are
     * clear of it by construction when the frame is defined from the camera viewpoint,
     * [CameraPose.framingHead]); adding them again only shrank the photo for hands that had
     * already moved away. A hand not tracked at the shutter falls back to its pose at lock.
     */
    fun handsToClear(lock: gesturecamera.core.HandsSnapshot?, left: HandJoints?, right: HandJoints?): List<HandJoints> =
        listOfNotNull(left ?: lock?.left, right ?: lock?.right)

    /**
     * @param head pose at the shutter; [HeadPose.eye] is the viewpoint the frame was defined from
     *   (gesture mode: the camera's optical centre, [CameraPose.framingHead], so the push-out to
     *   [sceneDepthM] changes nothing and the crop is exactly the frame as the camera sees it).
     * @param hands hand joints the crop must stay clear of as the camera sees them (R-339): in
     *   gesture mode the hands at the shutter ([handsToClear]). The frame is shrunk (shape and
     *   aspect kept, towards its centre, an edge or a corner) until no hand model part (see
     *   [HandClearance]) reaches into it deeper than [CaptureClearanceConfig.intrusionTolerance];
     *   see [CaptureClearance].
     */
    fun plan(
        frame: ShapeFrame,
        kind: ShapeKind,
        head: HeadPose,
        k: CameraIntrinsics,
        extrinsics: CameraExtrinsics,
        sceneDepthM: Float?,
        maxOutputPixels: Int = 16_000_000,
        hands: List<HandJoints> = emptyList(),
        clearanceConfig: CaptureClearanceConfig = CaptureClearanceConfig(),
    ): CropPlan? {
        if (frame.width <= 0f || frame.height <= 0f) return null
        val camera = CameraPose.of(head, extrinsics) ?: return null
        val eye = head.eye
        val toward = frame.normal.normalized() * -1f // from the viewer into the frame
        val distance = (frame.center - eye) dot toward
        if (distance < CameraPose.MIN_DEPTH) return null
        val s = if (sceneDepthM == null) 1f else max(1f, sceneDepthM / distance)
        val center = eye + (frame.center - eye) * s
        val right = frame.right.normalized()
        val up = frame.up.normalized()

        val clearance = clearance(frame, kind, head, camera, k.fx, center, frame.width * s, frame.height * s, right, up, hands, clearanceConfig)
        val w = frame.width * s * clearance.scale
        val h = frame.height * s * clearance.scale
        val cropCenter = center + right * (clearance.offsetX * frame.width * s) + up * (clearance.offsetY * frame.height * s)
        fun at(x: Float, y: Float) = cropCenter + right * x + up * y // frame-local meters (scaled)

        val quad =
            listOf(at(-w / 2, h / 2), at(w / 2, h / 2), at(w / 2, -h / 2), at(-w / 2, -h / 2))
                .map { camera.project(it, k) ?: return null }

        // Keep the shape's true aspect (a circle stays round) at the camera's native sampling
        // density, taken where the frame is densest (longest projected edge per meter), so no part
        // of the crop is downsampled.
        val area = polygonArea(quad)
        if (area < 4f) return null
        fun len(a: Pair<Float, Float>, b: Pair<Float, Float>) = hypot(a.first - b.first, a.second - b.second)
        var scale = max(max(len(quad[0], quad[1]), len(quad[3], quad[2])) / w, max(len(quad[0], quad[3]), len(quad[1], quad[2])) / h)
        if (w * h * scale * scale > maxOutputPixels) scale = sqrt(maxOutputPixels / (w * h))
        val outW = max(1, (w * scale).roundToInt())
        val outH = max(1, (h * scale).roundToInt())

        val mask =
            if (isRectangular(kind)) null
            else ShapeOutlines.path(kind, 1f, 1f).map { (x, y) -> (x + 0.5f) * outW to (0.5f - y) * outH }

        val grid = 16
        var inside = 0
        for (i in 0 until grid) for (j in 0 until grid) {
            val p = at(((i + 0.5f) / grid - 0.5f) * w, (0.5f - (j + 0.5f) / grid) * h)
            val uv = camera.project(p, k)
            if (uv != null && uv.first in 0f..k.width.toFloat() && uv.second in 0f..k.height.toFloat()) inside++
        }
        return CropPlan(quad, outW, outH, mask, inside.toFloat() / (grid * grid), s, clearance)
    }

    /**
     * Shrinks the pushed-out frame ([center], [w] × [h] in the plane of [right] / [up]) about its
     * centre until the [hands] model is clear of it in the camera image. The outline is the real
     * shape (a hand in the transparent corner of a heart does not matter).
     */
    private fun clearance(
        frame: ShapeFrame, kind: ShapeKind, head: HeadPose, camera: CameraPose, fx: Float,
        center: Vec3, w: Float, h: Float, right: Vec3, up: Vec3,
        hands: List<HandJoints>, cfg: CaptureClearanceConfig,
    ): CaptureClearance {
        if (hands.isEmpty()) return CaptureClearance.NONE
        val proj = camera.normalized
        val obstacles = HandClearance.obstacles(proj, hands, cfg.handFor(kind))
        val unit = ShapeOutlines.path(kind, w, h)
        // Shape shrunk by sc about the pivot (px, py) given as fractions of w / h from the centre.
        fun outline(sc: Float, px: Float = 0f, py: Float = 0f): List<P2> {
            val ox = px * w * (1f - sc)
            val oy = py * h * (1f - sc)
            return unit.mapNotNull { (x, y) ->
                proj.project(center + right * (ox + x * sc) + up * (oy + y * sc))?.let { P2(it.first, it.second) }
            }
        }
        val full = outline(1f)
        if (full.size != unit.size) return CaptureClearance.NONE // frame not in front of the camera
        // Tolerated intrusion: the hand model thinned by a share of the crop's shorter side.
        val shortSide = minOf(
            (full.maxOf { it.u } - full.minOf { it.u }),
            (full.maxOf { it.v } - full.minOf { it.v }),
        )
        val tolerant = obstacles.inflated(-cfg.intrusionTolerance * shortSide)
        // The crop must stay inside the frame the user made (slightly grown: points on the edge).
        val container = outline(1.002f)
        var best = Triple(HandClearance.maxScale(tolerant, 1f, 16) { outline(it) }, 0f, 0f)
        if (best.first < 1f) {
            for ((px, py) in pivots(kind)) {
                val sc = HandClearance.maxScale(tolerant, 1f, 16, container) { outline(it, px, py) }
                if (sc > best.first + cfg.pivotPreference) best = Triple(sc, px, py)
            }
        }
        val (raw, px, py) = best
        val applied = max(raw, cfg.minScale)
        return CaptureClearance(
            hands = hands.size,
            rawScale = raw,
            scale = applied,
            clamped = raw < cfg.minScale,
            gapBeforePx = gap(full, obstacles) * fx,
            gapAfterPx = gap(outline(applied, px, py), obstacles) * fx,
            eyeGapM = eyeGap(frame, kind, head, hands, cfg.handFor(kind)),
            pivotX = px,
            pivotY = py,
        )
    }

    /**
     * Points the crop may shrink towards besides the centre (fractions of the frame's width /
     * height from its centre): the corners and edge midpoints for rectangles, the edge midpoints
     * for other shapes. The camera sees the hands shifted against the scene (parallax), so a
     * frame hugging one hand clears it by shrinking away from that hand, keeping the open side.
     */
    private fun pivots(kind: ShapeKind): List<Pair<Float, Float>> {
        val mids = listOf(-0.5f to 0f, 0.5f to 0f, 0f to -0.5f, 0f to 0.5f)
        return if (isRectangular(kind)) mids + listOf(-0.5f to -0.5f, 0.5f to -0.5f, -0.5f to 0.5f, 0.5f to 0.5f) else mids
    }

    private fun gap(shape: List<P2>, obstacles: ImageObstacles): Float = HandClearance.clearance(shape, obstacles)

    /** Gap between the frame and the hand model in the viewer's eye view, meters at the frame. */
    fun eyeGap(frame: ShapeFrame, kind: ShapeKind, head: HeadPose, hands: List<HandJoints>, cfg: HandClearanceConfig): Float {
        val view = ViewBasis.of(head) ?: return Float.MAX_VALUE
        val pts = ShapeOutlines.path(kind, frame.width, frame.height)
            .map { (x, y) -> view.project(frame.center + frame.right * x + frame.up * y) ?: return Float.MAX_VALUE }
        val d = pts.map { it.third }.average().toFloat()
        val g = HandClearance.clearance(pts.map { P2(it.first, it.second) }, HandClearance.obstacles(view, hands, cfg))
        return if (g == Float.MAX_VALUE) g else g * d
    }

    /**
     * The eye-view frame the user should see for a photo: [frame] shrunk about its centre by the
     * camera-view hand clearance of [hands] (what the crop will actually contain). Uses the same
     * math as [plan]; null when it cannot be computed.
     */
    fun clearedFrame(
        frame: ShapeFrame,
        head: HeadPose,
        k: CameraIntrinsics,
        extrinsics: CameraExtrinsics,
        sceneDepthM: Float?,
        hands: List<HandJoints>,
        clearanceConfig: CaptureClearanceConfig = CaptureClearanceConfig(),
    ): Pair<ShapeFrame, CaptureClearance>? {
        val p = plan(frame, frame.kind, head, k, extrinsics, sceneDepthM, 1_000_000, hands, clearanceConfig) ?: return null
        val c = p.clearance
        val center = frame.center + frame.right.normalized() * (c.offsetX * frame.width) + frame.up.normalized() * (c.offsetY * frame.height)
        return frame.copy(center = center, width = frame.width * c.scale, height = frame.height * c.scale) to c
    }

    /**
     * Pixel outline of [frame]'s shape (shrunk as [clearance] says) as the camera sees it,
     * pushed out to [sceneDepthM] like [plan]. For debug overlays; null when not in front.
     */
    fun projectedOutline(
        frame: ShapeFrame, head: HeadPose, k: CameraIntrinsics, extrinsics: CameraExtrinsics, sceneDepthM: Float?,
        clearance: CaptureClearance = CaptureClearance.NONE,
    ): List<Pair<Float, Float>>? {
        val scale = clearance.scale
        val camera = CameraPose.of(head, extrinsics) ?: return null
        val eye = head.eye
        val distance = (frame.center - eye) dot (frame.normal.normalized() * -1f)
        if (distance < CameraPose.MIN_DEPTH) return null
        val s = if (sceneDepthM == null) 1f else max(1f, sceneDepthM / distance)
        val center = eye + (frame.center - eye) * s +
            frame.right.normalized() * (clearance.offsetX * frame.width * s) + frame.up.normalized() * (clearance.offsetY * frame.height * s)
        return ShapeOutlines.path(frame.kind, frame.width * s * scale, frame.height * s * scale)
            .map { (x, y) -> camera.project(center + frame.right.normalized() * x + frame.up.normalized() * y, k) ?: return null }
    }

    /** The hand model as the camera sees it, in pixels (debug overlays / calibration of the extrinsics). */
    data class PixelHandModel(
        /** Capsules: end points and radius, pixels. */
        val capsules: List<Triple<Pair<Float, Float>, Pair<Float, Float>, Float>>,
        /** Palm polygons and their thickness, pixels. */
        val palms: List<Pair<List<Pair<Float, Float>>, Float>>,
    )

    fun handModelPixels(
        hands: List<HandJoints>, head: HeadPose, k: CameraIntrinsics, extrinsics: CameraExtrinsics,
        cfg: HandClearanceConfig = HandClearanceConfig.DEFAULT,
    ): PixelHandModel? {
        val camera = CameraPose.of(head, extrinsics) ?: return null
        val obs = HandClearance.obstacles(camera.normalized, hands, cfg)
        fun px(p: P2) = (k.cx + k.fx * p.u) to (k.cy - k.fy * p.v)
        return PixelHandModel(
            obs.capsules.map { Triple(px(it.a), px(it.b), it.r * k.fx) },
            obs.polygons.map { poly -> poly.pts.map { px(it) } to poly.r * k.fx },
        )
    }

    /** Absolute area of a simple polygon (shoelace). */
    fun polygonArea(pts: List<Pair<Float, Float>>): Float {
        var a = 0.0
        for (i in pts.indices) {
            val (x1, y1) = pts[i]
            val (x2, y2) = pts[(i + 1) % pts.size]
            a += x1.toDouble() * y2 - x2.toDouble() * y1
        }
        return abs(a / 2).toFloat()
    }

    /**
     * Pixel → output homography helper for tests and diagnostics: the 3×3 matrix (row-major)
     * mapping output pixel (x, y) to image pixel for [plan]. Android's Matrix.setPolyToPoly
     * computes the same mapping for the actual warp.
     */
    fun outputToImage(plan: CropPlan): FloatArray =
        squareToQuad(plan.quad).let { hq ->
            // Pre-scale output pixels to the unit square.
            val sx = 1f / plan.outWidth
            val sy = 1f / plan.outHeight
            floatArrayOf(
                hq[0] * sx, hq[1] * sy, hq[2],
                hq[3] * sx, hq[4] * sy, hq[5],
                hq[6] * sx, hq[7] * sy, hq[8],
            )
        }

    fun applyHomography(m: FloatArray, x: Float, y: Float): Pair<Float, Float> {
        val wq = m[6] * x + m[7] * y + m[8]
        return (m[0] * x + m[1] * y + m[2]) / wq to (m[3] * x + m[4] * y + m[5]) / wq
    }

    /** Unit square (0,0),(1,0),(1,1),(0,1) → quad (Heckbert's closed form). */
    private fun squareToQuad(q: List<Pair<Float, Float>>): FloatArray {
        val (x0, y0) = q[0]
        val (x1, y1) = q[1]
        val (x2, y2) = q[2]
        val (x3, y3) = q[3]
        val dx1 = x1 - x2
        val dx2 = x3 - x2
        val dy1 = y1 - y2
        val dy2 = y3 - y2
        val sx = x0 - x1 + x2 - x3
        val sy = y0 - y1 + y2 - y3
        val den = dx1 * dy2 - dx2 * dy1
        val g = if (den == 0f) 0f else (sx * dy2 - dx2 * sy) / den
        val hh = if (den == 0f) 0f else (dx1 * sy - sx * dy1) / den
        return floatArrayOf(
            x1 - x0 + g * x1, x3 - x0 + hh * x3, x0,
            y1 - y0 + g * y1, y3 - y0 + hh * y3, y0,
            g, hh, 1f,
        )
    }
}
