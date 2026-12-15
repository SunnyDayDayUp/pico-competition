package gesturecamera.core

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.Vec3
import kotlin.random.Random

/** Two-hand L test hands (viewer at the origin looking down -Z). */
internal object TestFrames {
    private fun hand(corner: Vec3, thumbDir: Vec3, indexDir: Vec3, jitter: () -> Vec3) =
        HandJoints(
            thumbProximal = corner + jitter(),
            thumbDistal = corner + thumbDir * 0.03f + jitter(),
            thumbTip = corner + thumbDir * 0.06f + jitter(),
            indexProximal = corner + jitter(),
            indexIntermediate = corner + indexDir * 0.03f + jitter(),
            indexTip = corner + indexDir * 0.06f + jitter(),
        )

    /**
     * Left hand at the bottom-left corner (thumb → right, index → up), right hand at the top-right
     * corner (thumb → left, index → down) of a [halfW]×[halfH] box centred at ([cx], [cy], [z]).
     * [jitter] adds uniform noise of that amplitude (meters) to every joint.
     */
    fun lHands(
        cx: Float = 0f,
        cy: Float = 0f,
        halfW: Float = 0.10f,
        halfH: Float = 0.06f,
        z: Float = -0.4f,
        jitter: Float = 0f,
        random: Random = Random(1),
    ): Pair<HandJoints, HandJoints> {
        val j = {
            if (jitter == 0f) Vec3.ZERO
            else Vec3(
                (random.nextFloat() * 2 - 1) * jitter,
                (random.nextFloat() * 2 - 1) * jitter,
                (random.nextFloat() * 2 - 1) * jitter,
            )
        }
        val left = hand(Vec3(cx - halfW, cy - halfH, z), Vec3(1f, 0f, 0f), Vec3(0f, 1f, 0f), j)
        val right = hand(Vec3(cx + halfW, cy + halfH, z), Vec3(-1f, 0f, 0f), Vec3(0f, -1f, 0f), j)
        return left to right
    }

    /** Sample period used by the tests (≈60 Hz). */
    const val STEP = 16L
}
