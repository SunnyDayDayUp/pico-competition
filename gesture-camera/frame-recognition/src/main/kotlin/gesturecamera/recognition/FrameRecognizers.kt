package gesturecamera.recognition

import gesturecamera.recognition.cshape.CShapeConfig
import gesturecamera.recognition.cshape.CShapeRecognizer
import gesturecamera.recognition.hand.HandClearanceConfig
import gesturecamera.recognition.ok.OkRecognizerConfig
import gesturecamera.recognition.twoC.TwoHandCConfig
import gesturecamera.recognition.wide.WideConfig
import gesturecamera.recognition.heart.HeartRecognizer
import gesturecamera.recognition.oneL.OneHandLConfig
import gesturecamera.recognition.rect.RectRecognizerConfig
import gesturecamera.recognition.triangle.TriangleConfig
import gesturecamera.recognition.heart.HeartConfig
import gesturecamera.recognition.ok.OkRecognizer
import gesturecamera.recognition.oneL.OneHandLRecognizer
import gesturecamera.recognition.rect.RectRecognizer
import gesturecamera.recognition.triangle.TriangleRecognizer
import gesturecamera.recognition.twoC.TwoHandCRecognizer
import gesturecamera.recognition.wide.WideRecognizer

/**
 * Combines one recognizer per gesture into one. When several gestures match the same hands:
 * - the gesture recognised on the previous sample keeps priority while it still matches
 *   (prevents the frame flipping between shapes), otherwise
 * - the first match in [recognizers] wins, so list two-hand gestures before one-hand ones
 *   (a two-hand gesture usually contains a one-hand gesture while it is being formed).
 *
 * Each recognizer is responsible for setting [ShapeFrame.kind].
 */
class FrameRecognizers(val recognizers: List<Pair<String, FrameRecognizer>>) : FrameRecognizer {
    /** Name of the recognizer that produced the last result (for logs / debugging). */
    var lastMatch: String? = null
        private set

    private var lastRecognizer: FrameRecognizer? = null

    override fun recognize(left: HandJoints?, right: HandJoints?, head: HeadPose, previous: ShapeFrame?): ShapeFrame? {
        if (previous != null) {
            lastRecognizer?.recognize(left, right, head, previous)?.let { return it }
        }
        for ((name, r) in recognizers) {
            // Only the recognizer that produced [previous] gets it (hysteresis is per gesture).
            val result = r.recognize(left, right, head, if (r === lastRecognizer) previous else null)
            if (result != null) {
                lastRecognizer = r
                lastMatch = name
                return result
            }
        }
        lastRecognizer = null
        lastMatch = null
        return null
    }

    companion object {
        /**
         * Every gesture of 项目构想.md 3.1 that is implemented. Order (first match wins when nothing
         * was recognised before):
         * 1. Two-hand gestures before one-hand ones: while forming a two-hand gesture, each hand
         *    often already looks like a one-hand gesture (L, C).
         * 2. Among two-hand gestures, those that need fingertip contact between the hands (heart,
         *    triangle) first: they are the most specific, and their hands may half-satisfy the
         *    looser gestures (each triangle hand is an L, each heart hand a C).
         * 3. Then the two-hand L (the main gesture), the two-hand C and the wide frame.
         * 4. Among one-hand gestures, OK (needs a contact) before L and C.
         * One-hand L and C additionally stay silent while the other hand forms an L / a C, because
         * the arbiter keeps the previous gesture while it still matches and would otherwise block
         * the two-hand gesture being formed.
         */
        /**
         * @param allowTilt false = the user's "lock level" setting: every tiltable shape (two-hand
         *   L, one-hand L, triangle, heart) stays level.
         * @param rectAspect long side / short side of the L-gesture rectangles (two-hand and one-hand
         *   L; the user's aspect setting, R-338). The hands still choose landscape or portrait.
         * @param clearance hand model every frame stays clear of (R-339). Loop gestures (heart,
         *   triangle, OK, C, two-hand C) use it without the middle/ring/little fingers
         *   ([HandClearanceConfig.otherFingers]).
         */
        fun default(
            allowTilt: Boolean = true,
            rectAspect: Float = 1.5f,
            clearance: HandClearanceConfig = HandClearanceConfig.DEFAULT,
        ): FrameRecognizers {
            require(rectAspect >= 1f) { "rectAspect is long / short, got $rectAspect" }
            val tilt = RectRecognizerConfig.TiltPolicy(allowTilt = allowTilt)
            val loop = clearance.copy(otherFingers = false)
            return FrameRecognizers(
                listOf(
                    "heart" to HeartRecognizer(HeartConfig.DEFAULT.copy(tilt = tilt, clearance = loop)),
                    "triangle" to TriangleRecognizer(TriangleConfig.DEFAULT.copy(tilt = tilt, clearance = loop)),
                    "twoHandL" to RectRecognizer(
                        RectRecognizerConfig.DEFAULT.copy(tilt = tilt, aspect = rectAspect, clearance = clearance),
                    ),
                    "twoHandC" to TwoHandCRecognizer(TwoHandCConfig.DEFAULT.copy(clearance = loop)),
                    "wide" to WideRecognizer(WideConfig.DEFAULT.copy(clearance = clearance)),
                    "ok" to OkRecognizer(OkRecognizerConfig.DEFAULT.copy(clearance = loop)),
                    "oneHandL" to OneHandLRecognizer(
                        OneHandLConfig.DEFAULT.copy(tilt = tilt, aspect = rectAspect, clearance = clearance),
                    ),
                    "cShape" to CShapeRecognizer(CShapeConfig.DEFAULT.copy(clearance = loop)),
                ),
            )
        }
    }
}
