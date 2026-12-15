package gesturecamera.recognition

/**
 * One hand's joints (world space, meters). Names follow PICO `HandJoint.Index` (OpenXR);
 * [toMediaPipeOrder] gives MediaPipe's 21-landmark order, which the desktop simulator sends.
 *
 * | field              | PICO HandJoint.Index | MediaPipe |
 * | ------------------ | -------------------- | --------- |
 * | wrist              | WRIST                | 0         |
 * | thumbMetacarpal    | THUMB_METACARPAL     | 1 (CMC)   |
 * | thumbProximal      | THUMB_PROXIMAL       | 2 (MCP)   |
 * | thumbDistal        | THUMB_DISTAL         | 3 (IP)    |
 * | thumbTip           | THUMB_TIP            | 4         |
 * | <finger>Proximal   | <FINGER>_PROXIMAL    | knuckle (MCP): 5 / 9 / 13 / 17 |
 * | <finger>Intermediate | <FINGER>_INTERMEDIATE | PIP: 6 / 10 / 14 / 18 |
 * | <finger>Distal     | <FINGER>_DISTAL      | DIP: 7 / 11 / 15 / 19 |
 * | <finger>Tip        | <FINGER>_TIP         | 8 / 12 / 16 / 20 |
 *
 * The first six fields are the original L-shape joints. The others have placeholder defaults
 * **only** so old 6-joint recordings and small unit-test hands still load; real producers (the
 * PICO app, the simulator) must fill every joint. Recognizers that need the extra joints must
 * be tested with full hands.
 */
data class HandJoints(
    val thumbProximal: Vec3,
    val thumbDistal: Vec3,
    val thumbTip: Vec3,
    val indexProximal: Vec3,
    val indexIntermediate: Vec3,
    val indexTip: Vec3,
    val wrist: Vec3 = thumbProximal,
    val thumbMetacarpal: Vec3 = thumbProximal,
    val indexDistal: Vec3 = (indexIntermediate + indexTip) / 2f,
    val middleProximal: Vec3 = indexProximal,
    val middleIntermediate: Vec3 = indexProximal,
    val middleDistal: Vec3 = indexProximal,
    val middleTip: Vec3 = indexProximal,
    val ringProximal: Vec3 = indexProximal,
    val ringIntermediate: Vec3 = indexProximal,
    val ringDistal: Vec3 = indexProximal,
    val ringTip: Vec3 = indexProximal,
    val littleProximal: Vec3 = indexProximal,
    val littleIntermediate: Vec3 = indexProximal,
    val littleDistal: Vec3 = indexProximal,
    val littleTip: Vec3 = indexProximal,
) {
    /** All 21 joints in MediaPipe landmark order (0 = wrist … 20 = little tip). */
    fun toMediaPipeOrder(): List<Vec3> = listOf(
        wrist, thumbMetacarpal, thumbProximal, thumbDistal, thumbTip,
        indexProximal, indexIntermediate, indexDistal, indexTip,
        middleProximal, middleIntermediate, middleDistal, middleTip,
        ringProximal, ringIntermediate, ringDistal, ringTip,
        littleProximal, littleIntermediate, littleDistal, littleTip,
    )

    /** Palm centre: mean of the wrist and the four knuckles. */
    val palm: Vec3
        get() = (wrist + indexProximal + middleProximal + ringProximal + littleProximal) / 5f

    companion object {
        /** Builds a hand from 21 joints in MediaPipe landmark order. */
        fun fromMediaPipeOrder(p: List<Vec3>): HandJoints {
            require(p.size == 21) { "expected 21 joints, got ${p.size}" }
            return HandJoints(
                thumbProximal = p[2], thumbDistal = p[3], thumbTip = p[4],
                indexProximal = p[5], indexIntermediate = p[6], indexTip = p[8],
                wrist = p[0], thumbMetacarpal = p[1], indexDistal = p[7],
                middleProximal = p[9], middleIntermediate = p[10], middleDistal = p[11], middleTip = p[12],
                ringProximal = p[13], ringIntermediate = p[14], ringDistal = p[15], ringTip = p[16],
                littleProximal = p[17], littleIntermediate = p[18], littleDistal = p[19], littleTip = p[20],
            )
        }
    }
}

/**
 * The viewer's head pose. [position] is the tracked head (HMD) position; [forward] is the view
 * direction; [up] is the head's up. [worldUp] (gravity) defines "level": a level frame stays
 * level when the head is rolled, like a camera with a horizon level.
 *
 * [eye] (= [position] + [eyeOffset], world space) is the viewpoint frames are defined from
 * ([ViewBasis] origin): "inside the hands" is judged as seen from here. It defaults to [position];
 * the gesture scene moves it to the photo camera's optical centre (≈ the left eye), so the region
 * the hands enclose from that point is exactly what the camera can photograph without the hands
 * (no eye ↔ camera parallax). An offset rather than a point, so `copy(position = …)` moves both.
 */
data class HeadPose(
    val position: Vec3,
    val forward: Vec3,
    val up: Vec3,
    val worldUp: Vec3 = Vec3.UP,
    val eyeOffset: Vec3 = Vec3.ZERO,
) {
    /** The framing viewpoint, world space. */
    val eye: Vec3 get() = position + eyeOffset

    companion object {
        /** Desktop simulator / tests: eye at the origin looking down -Z, head level. */
        val ORIGIN = HeadPose(Vec3.ZERO, Vec3(0f, 0f, -1f), Vec3.UP)
    }
}

/** The standard shapes a frame can take. Each has a unit outline in [ShapeOutlines]. */
enum class ShapeKind {
    RECT,
    SQUARE,
    ROUNDED_RECT,
    CIRCLE,
    TRIANGLE,
    DIAMOND,
    HEART,
    STAR,
    HEXAGON,
    TREE,
}

/**
 * A standard frame shape placed in space: [kind], centre, orthonormal in-plane axes and the size
 * of its bounding box. The outline is [ShapeOutlines.path] for a [width] × [height] box in the
 * ([right], [up]) plane — always an exact geometric shape; hands only provide placement
 * (项目构想.md 3.1).
 *
 * [normal] points from the frame towards the viewer. [tiltDeg] is the rotation from level
 * (counter-clockwise as seen by the viewer); exactly 0 when snapped to level.
 */
data class ShapeFrame(
    val center: Vec3,
    val right: Vec3,
    val up: Vec3,
    val normal: Vec3,
    val width: Float,
    val height: Float,
    val tiltDeg: Float = 0f,
    val kind: ShapeKind = ShapeKind.RECT,
) {
    /** World-space outline points (closed polygon, last point ≠ first). */
    fun outline(): List<Vec3> =
        ShapeOutlines.path(kind, width, height).map { (x, y) -> center + right * x + up * y }
}

/**
 * Turns the hands into a standard frame shape, or null when they do not form this recognizer's
 * gesture. One recognizer per gesture (see the table in 项目构想.md 3.1); [FrameRecognizers]
 * combines them.
 *
 * Recognizers are stateless; [previous] is the frame recognised on the last sample (null when
 * nothing was recognised) and lets them apply hysteresis so the result does not flicker.
 */
interface FrameRecognizer {
    fun recognize(left: HandJoints?, right: HandJoints?, head: HeadPose, previous: ShapeFrame?): ShapeFrame?
}

/**
 * The viewer's image plane: normalised image coordinates u = x/z, v = y/z (z along [forward]).
 * Defining frames here — what the eye sees — keeps them exact shapes regardless of hand depth.
 * [right]/[up] are level (aligned with gravity when possible).
 */
class ViewBasis private constructor(
    val origin: Vec3,
    val forward: Vec3,
    val right: Vec3,
    val up: Vec3,
) : gesturecamera.recognition.hand.ImageProjector {
    /** (u, v, depth) of a world point, or null when it is behind / too close to the eye. */
    override fun project(p: Vec3): Triple<Float, Float, Float>? {
        val rel = p - origin
        val z = rel dot forward
        if (z < 0.05f) return null
        return Triple((rel dot right) / z, (rel dot up) / z, z)
    }

    /** World point at image coordinates (u, v) and [depth]. */
    fun unproject(u: Float, v: Float, depth: Float): Vec3 =
        origin + forward * depth + right * (u * depth) + up * (v * depth)

    companion object {
        fun of(head: HeadPose): ViewBasis? {
            val forward = head.forward.normalized()
            if (forward == Vec3.ZERO) return null
            // Level reference: gravity projected into the image; head-up when looking straight
            // up or down (gravity then has no in-image direction).
            var up = head.worldUp.projectOnPlane(forward)
            if (up.length() < 0.2f) up = head.up.projectOnPlane(forward)
            up = up.normalized()
            if (up == Vec3.ZERO) return null
            return ViewBasis(head.eye, forward, (forward cross up).normalized(), up)
        }
    }
}
