package gesturecamera.sim

import gesturecamera.core.capture.CameraExtrinsics
import gesturecamera.core.capture.CameraPose
import gesturecamera.core.card.CardOutput
import gesturecamera.core.card.Hand
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.core.ShutterOutput
import gesturecamera.recognition.Vec3
import java.util.Locale

/**
 * Plain-text wire format between the browser and the server (also the recording file format,
 * one sample per line, so recordings can be replayed without the browser):
 *
 *     t=<millis>;L=<63 floats>|-;R=<63 floats>|-[;H=<9 floats>][;G=1][;M=card]
 *
 * Each hand is 21 joints × xyz = 63 floats in MediaPipe landmark order (see
 * [HandJoints.toMediaPipeOrder]). Recordings made before 2026-12-12 06:20 have 18 floats (6 joints:
 * thumbProximal, thumbDistal, thumbTip, indexProximal, indexIntermediate, indexTip) and still load,
 * with placeholder values for the other joints. Units: meters, viewer at the origin looking
 * down -Z, +Y up (same convention as the PICO app).
 *
 * `M=card` marks samples recorded in card mode (the server appends it to recordings; the browser
 * does not send it), so `replay` can run them through the card controller.
 *
 * PICO device recordings (app `SessionRecorder`, world coordinates) add the head pose
 * `H=px,py,pz,fx,fy,fz,ux,uy,uz` (position, forward, up); without it the head is
 * [HeadPose.ORIGIN] (webcam = eye). Like the app's gesture scene, a recorded gesture-mode head
 * frames from the photo camera's optical centre ([CameraPose.framingHead] with the default
 * [CameraExtrinsics]); card samples keep the head centre like the card scene, and the environment
 * `GC_FRAMING=head` keeps it everywhere (the rules before 2026-12-15). `G=1` marks device samples
 * taken while the user dragged the control panel (the app does not run the recognizers then, so replay feeds no hands). Lines
 * starting with `#` are comments ([FrameCodec.isSample] is false).
 */
data class Sample(
    val t: Long,
    val left: HandJoints?,
    val right: HandJoints?,
    val card: Boolean = false,
    val head: HeadPose? = null,
    val grab: Boolean = false,
)

object FrameCodec {
    /** `GC_FRAMING=head`: replay device recordings framed from the head centre (rules before 2026-12-15). */
    private val HEAD_CENTRE_FRAMING = System.getenv("GC_FRAMING") == "head"

    /** False for blank and `#` comment lines of a recording. */
    fun isSample(line: String): Boolean = line.isNotBlank() && !line.trimStart().startsWith("#")

    fun parse(line: String): Sample {
        val fields =
            line.trim().split(';').associate {
                val i = it.indexOf('=')
                it.substring(0, i) to it.substring(i + 1)
            }
        val card = fields["M"] == "card"
        return Sample(
            t = fields.getValue("t").toLong(),
            left = parseHand(fields["L"]),
            right = parseHand(fields["R"]),
            card = card,
            head = parseHead(fields["H"], framing = !card),
            grab = fields["G"] == "1",
        )
    }

    private fun parseHead(s: String?, framing: Boolean): HeadPose? {
        if (s == null || s == "-") return null
        val v = s.split(',').map { it.toFloat() }
        require(v.size == 9) { "expected 9 head floats, got ${v.size}" }
        val head = HeadPose(Vec3(v[0], v[1], v[2]), Vec3(v[3], v[4], v[5]), Vec3(v[6], v[7], v[8]))
        return if (HEAD_CENTRE_FRAMING || !framing) head else CameraPose.framingHead(head, CameraExtrinsics())
    }

    private fun parseHand(s: String?): HandJoints? {
        if (s == null || s == "-") return null
        val v = s.split(',').map { it.toFloat() }
        fun p(i: Int) = Vec3(v[i * 3], v[i * 3 + 1], v[i * 3 + 2])
        return when (v.size) {
            63 -> HandJoints.fromMediaPipeOrder((0 until 21).map { p(it) })
            18 -> HandJoints(p(0), p(1), p(2), p(3), p(4), p(5)) // legacy 6-joint recording
            else -> error("expected 63 (or legacy 18) floats, got ${v.size}")
        }
    }

    fun toJson(out: ShutterOutput): String {
        val frame = out.frame?.let { frameJson(it) } ?: "null"
        return """{"mode":"gesture","phase":"${out.phase}","state":"${out.state}",""" +
            """"progress":${fmt(out.countdownProgress)},"aim":${fmt(out.aimProgress)},""" +
            """"cancelled":${out.cancelled},"capture":${out.capture != null},""" +
            """"frame":$frame}"""
    }

    /**
     * Card-mode reply. Keeps the gesture-mode keys the page reads (`phase`, `state`, `progress`,
     * `capture`, `frame`) and adds `card` with everything the page draws (world positions).
     */
    fun cardJson(out: CardOutput): String {
        val state = if (out.grab.name != "NONE") "LOCKED" else "PREVIEW"
        val pinches = Hand.values().joinToString(",") { h ->
            val p = out.pinches[h]
            "\"${h.name}\":" + (p?.let { """{"p":${v(it.point)},"on":${it.pinched}}""" } ?: "null")
        }
        val card = """{"focal":${fmt(out.focalMm.coerceAtMost(9999f))},"inRange":${out.focalInRange},"anchor":"${out.anchor}",""" +
            """"grab":"${out.grab}","grabHands":[${out.grabHands.joinToString(",") { "\"${it.name}\"" }}],""" +
            """"handle":${v(out.handle)},"cableTop":${v(out.cableTop)},"button":${v(out.button)},""" +
            """"buttonR":${fmt(out.buttonRadius)},"press":${fmt(out.pressProgress)},"pressed":${out.pressed},""" +
            """"pinch":{$pinches}}"""
        return """{"mode":"card","phase":"CARD","state":"$state","progress":0,""" +
            """"capture":${out.capture != null},"frame":${frameJson(out.capture ?: out.frame)},"card":$card}"""
    }

    private fun frameJson(f: ShapeFrame) =
        """{"c":${v(f.center)},"r":${v(f.right)},"u":${v(f.up)},"n":${v(f.normal)},""" +
            """"w":${fmt(f.width)},"h":${fmt(f.height)},"tilt":${fmt(f.tiltDeg)},""" +
            """"kind":"${f.kind}","pts":[${f.outline().joinToString(",") { v(it) }}]}"""

    private fun v(p: Vec3) = "[${fmt(p.x)},${fmt(p.y)},${fmt(p.z)}]"

    private fun fmt(f: Float) = String.format(Locale.US, "%.5f", f)
}
