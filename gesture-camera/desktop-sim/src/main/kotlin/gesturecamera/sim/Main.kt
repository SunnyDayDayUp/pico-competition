package gesturecamera.sim

import com.sun.net.httpserver.HttpExchange
import com.sun.net.httpserver.HttpServer
import gesturecamera.core.FrameTracker
import gesturecamera.core.GestureShutter
import gesturecamera.recognition.FrameRecognizers
import gesturecamera.recognition.rect.RectRecognizer
import gesturecamera.recognition.rect.RectRecognizerConfig
import gesturecamera.core.ShutterOutput
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeKind
import gesturecamera.core.card.CARD_SHAPES
import gesturecamera.core.card.CardAnchor
import gesturecamera.core.card.CardConfig
import gesturecamera.core.card.CardController
import gesturecamera.core.card.CardOutput
import gesturecamera.core.card.PinchConfig
import java.io.File
import java.net.InetSocketAddress
import java.text.SimpleDateFormat
import java.util.Date

// The webcam stands in for the viewer's eye: origin, looking down -Z.
private val HEAD = HeadPose.ORIGIN

/**
 * Desktop gesture simulator.
 *
 *   serve (default)       HTTP server on :8765 serving web/ and running gesture-core per sample.
 *   replay <file>         Replays a recording through gesture-core and prints state changes —
 *                         lets agents reproduce a user's gesture session without a webcam.
 *                         Samples marked `M=card` go through the card controller (default card).
 *
 *   captures <recording> [log] [debugDir] [outDir] [aspect]
 *                         Hands-free framing check of a device session (see [captureAnalysis]).
 *
 * Modes: gesture (FrameTracker + GestureShutter) and card (CardController, gesture recognizers
 * not run). Switch with /api/mode?m=gesture|card; card settings via /api/card.
 *
 * Outputs (agent-readable): out/sim.log, out/photos/ (PNG), out/recordings/ (TXT)
 */
fun main(args: Array<String>) {
    when (args.firstOrNull()) {
        "replay" -> replay(File(args.getOrNull(1) ?: error("usage: replay <file>")))
        "probe" -> probe(File(args[1]), args[2].split(',').map { it.trim().toLong() })
        "captures" -> captureAnalysis(args.drop(1))
        "recog" -> recognizerProbe(File(args[1]), args[2].split(',').map { it.trim().toLong() })
        else -> serve(port = args.getOrNull(1)?.toInt() ?: 8765)
    }
}

private class SimState {
    var lockLevel = false
    var shutter = newShutter(false)
    var mode = "gesture"
    var card = newCard()
    var lastCardSummary = ""
    var lastSummary = ""
    var recording: File? = null
    var session: File? = null
}

private fun serve(port: Int) {
    val out = File("out").apply { mkdirs() }
    val photos = File(out, "photos").apply { mkdirs() }
    val recordings = File(out, "recordings").apply { mkdirs() }
    val log = File(out, "sim.log")
    val web = File("web")
    val st = SimState()
    // Changes on every server start; the page compares it to detect a stale (unrefreshed) tab.
    val boot = System.currentTimeMillis().toString()
    // Every session is recorded automatically, so an agent can replay any test the user ran.
    st.session = File(recordings, "session-${fileStamp()}.txt")

    fun logLine(msg: String) {
        val line = "${stamp()} $msg"
        println(line)
        log.appendText(line + "\n")
    }

    val server = HttpServer.create(InetSocketAddress("127.0.0.1", port), 0)

    server.createContext("/api/frame") { ex ->
        val body = ex.requestBody.readBytes().decodeToString()
        val sample = FrameCodec.parse(body)
        val line = body.trim() + if (st.mode == "card") ";M=card" else ""
        st.session?.appendText(line + "\n")
        st.recording?.appendText(line + "\n")
        if (st.mode == "card") {
            val out = st.card.update(sample.left, sample.right, sample.head ?: HEAD, sample.t)
            for (e in out.events) logLine("CARD ${e.describe()}")
            val summary = cardSummary(sample.left != null, sample.right != null, out)
            if (summary != st.lastCardSummary) {
                logLine(summary)
                st.lastCardSummary = summary
            }
            val json = FrameCodec.cardJson(out).dropLast(1) + ""","boot":"$boot"}"""
            ex.reply(200, "application/json", json.toByteArray())
            return@createContext
        }
        val result = st.shutter.update(sample.left, sample.right, sample.head ?: HEAD, sample.t)
        val summary = summarize(sample.left != null, sample.right != null, result)
        if (summary != st.lastSummary) {
            logLine(summary)
            st.lastSummary = summary
        }
        if (result.capture != null) logLine("CAPTURE fired")
        val json = FrameCodec.toJson(result).dropLast(1) + ""","boot":"$boot"}"""
        ex.reply(200, "application/json", json.toByteArray())
    }

    server.createContext("/api/photo") { ex ->
        val file = File(photos, "photo-${fileStamp()}.png")
        file.writeBytes(ex.requestBody.readBytes())
        logLine("PHOTO saved ${file.path} (${file.length()} bytes)")
        ex.reply(200, "application/json", """{"path":"${file.path}"}""".toByteArray())
    }

    val snapshots = File(out, "snapshots").apply { mkdirs() }
    server.createContext("/api/snapshot") { ex ->
        // kind=card: snapshot at a card-mode capture; otherwise at a gesture-mode lock.
        val prefix = if (ex.requestURI.query?.contains("kind=card") == true) "card" else "lock"
        val file = File(snapshots, "$prefix-${fileStamp()}.png")
        file.writeBytes(ex.requestBody.readBytes())
        logLine("SNAPSHOT saved ${file.path}")
        ex.reply(200, "application/json", "{}".toByteArray())
    }

    server.createContext("/api/record") { ex ->
        val on = ex.requestURI.query?.contains("on=1") == true
        st.recording =
            if (on) File(recordings, "rec-${fileStamp()}.txt").also { logLine("RECORD start ${it.path}") }
            else st.recording?.let { logLine("RECORD stop ${it.path}"); null }
        val path = st.recording?.path ?: ""
        ex.reply(200, "application/json", """{"recording":${st.recording != null},"path":"$path"}""".toByteArray())
    }

    server.createContext("/api/hello") { ex ->
        logLine("PAGE loaded ${ex.requestURI.query ?: ""} ua=${ex.requestHeaders.getFirst("User-Agent")?.take(60)}")
        ex.reply(200, "application/json", """{"boot":"$boot"}""".toByteArray())
    }

    // "锁定水平" setting: frames never tilt (TiltPolicy.allowTilt = false). Default off (tilt allowed).
    server.createContext("/api/settings") { ex ->
        val lock = ex.requestURI.query?.contains("lockLevel=1") == true
        if (lock != st.lockLevel) {
            st.lockLevel = lock
            st.shutter = newShutter(lock)
            logLine("SETTINGS lockLevel=$lock")
        }
        ex.reply(200, "application/json", """{"lockLevel":$lock}""".toByteArray())
    }

    // Mode switch: gesture | card. In card mode the gesture recognizers are not run.
    server.createContext("/api/mode") { ex ->
        val m = query(ex)["m"]
        if (m == "gesture" || m == "card") {
            if (m != st.mode) {
                st.mode = m
                st.shutter = newShutter(st.lockLevel)
                st.lastSummary = ""
                st.lastCardSummary = ""
                logLine("MODE $m")
            }
        }
        ex.reply(200, "application/json", """{"mode":"${st.mode}"}""".toByteArray())
    }

    // Card settings: shape=<ShapeKind> focal=<mm> anchor=HEAD|WORLD shutter=1 (Space key) reset=1.
    // Events are logged as CARD lines by the next /api/frame. Replies with the current settings.
    server.createContext("/api/card") { ex ->
        val q = query(ex)
        val c = st.card
        try {
            q["reset"]?.let { c.resetPlacement(); logLine("CARD reset placement") }
            q["shape"]?.let { name -> ShapeKind.valueOf(name).let { if (it in CARD_SHAPES) c.setShape(it) } }
            q["anchor"]?.let { c.setAnchor(CardAnchor.valueOf(it)) }
            q["focal"]?.let { c.setFocal(it.toFloat()) }
            if (q["shutter"] == "1") c.requestShutter()
            ex.reply(200, "application/json", cardSettingsJson(c).toByteArray())
        } catch (e: IllegalArgumentException) {
            ex.reply(400, "application/json", """{"error":"${e.message?.replace("\"", "'")}"}""".toByteArray())
        }
    }

    server.createContext("/api/reset") { ex ->
        st.shutter = newShutter(st.lockLevel)
        st.card.resetPlacement()
        logLine("RESET")
        ex.reply(200, "application/json", "{}".toByteArray())
    }

    server.createContext("/") { ex ->
        val path = ex.requestURI.path.let { if (it == "/") "/index.html" else it }
        val file = File(web, path.removePrefix("/")).canonicalFile
        if (!file.path.startsWith(web.canonicalPath) || !file.isFile) {
            ex.reply(404, "text/plain", "not found".toByteArray())
        } else {
            ex.reply(200, contentType(file.name), file.readBytes())
        }
    }

    server.start()
    logLine("Simulator running: http://localhost:$port  (outputs in ${out.absolutePath})")
    logLine("Session recording: ${st.session?.path}")
}

private fun replay(file: File) {
    // Same recognizer set as the app / serve (kept for lastMatch, printed as by=).
    val recognizers = FrameRecognizers.default()
    val shutter = GestureShutter(FrameTracker(recognizers))
    val card = newCard()
    var last = ""
    var captures = 0
    var deviceHead = false
    file.readLines().filter { FrameCodec.isSample(it) }.forEach { line ->
        val s = FrameCodec.parse(line)
        val head = s.head ?: HEAD
        if (s.head != null) deviceHead = true
        if (s.card) {
            val out = card.update(s.left, s.right, head, s.t)
            for (e in out.events) println("t=${s.t} CARD ${e.describe()}")
            val summary = cardSummary(s.left != null, s.right != null, out)
            if (summary != last) {
                println("t=${s.t} $summary")
                last = summary
            }
            if (out.capture != null) captures++
            return@forEach
        }
        // G=1: the app was dragging its panel and fed no hands to the shutter.
        val left = if (s.grab) null else s.left
        val right = if (s.grab) null else s.right
        val r = shutter.update(left, right, head, s.t)
        val summary = summarize(s.left != null, s.right != null, r) +
            (if (r.frame != null) " kind=${r.frame?.kind} by=${recognizers.lastMatch ?: "-"}" else "") +
            (if (s.grab) " panel-drag" else "")
        if (summary != last) {
            println("t=${s.t} $summary")
            last = summary
        }
        if (r.capture != null) {
            captures++
            println("t=${s.t} CAPTURE fired kind=${r.capture?.kind} by=${recognizers.lastMatch ?: "-"}")
        }
    }
    println("Replay done: ${file.name}, captures=$captures${if (deviceHead) " (device recording, head pose from H=)" else ""}")
}

/**
 * For each timestamp, runs the raw detector on the nearest recorded sample and prints the frame
 * as JSON (or null). Lets an agent re-run a new algorithm on the exact moments a user tested.
 */
private fun probe(file: File, times: List<Long>) {
    // Replays the whole recording through the tracker (so hysteresis matches the live session)
    // and reports the tracked frame at each requested time.
    val samples = file.readLines().filter { FrameCodec.isSample(it) }.map { FrameCodec.parse(it) }
    val tracker = gesturecamera.core.FrameTracker()
    val pending = times.sorted().toMutableList()
    for (s in samples) {
        if (s.grab) tracker.update(null, null, s.head ?: HEAD, s.t)
        else tracker.update(s.left, s.right, s.head ?: HEAD, s.t)
        while (pending.isNotEmpty() && s.t >= pending.first()) {
            val t = pending.removeAt(0)
            val out = ShutterOutput(gesturecamera.core.ShutterPhase.TRACKING, tracker.frame, tracker.state, 0f, null)
            println("t=$t sample=${s.t} ${FrameCodec.toJson(out)}")
        }
    }
}

private fun newShutter(lockLevel: Boolean): GestureShutter {
    // All registered gestures, not just the two-hand L.
    return GestureShutter(FrameTracker(FrameRecognizers.default(allowTilt = !lockLevel)))
}

/** Card defaults for the simulator: webcam depth is an estimate, so pinch leans on image distance. */
private fun newCard() = CardController(CardConfig(pinch = PinchConfig(depthWeight = 0.5f)))

private fun cardSettingsJson(c: CardController) =
    """{"shape":"${c.kind}","anchor":"${c.anchor}","focal":${"%.1f".format(java.util.Locale.US, c.focalNow(HEAD).coerceAtMost(9999f))}}"""

private fun cardSummary(left: Boolean, right: Boolean, o: CardOutput): String {
    val pinch = o.pinches.entries.joinToString("") { (h, p) -> if (p.pinched) " pinch${h.name.first()}" else "" }
    // Focal / size are not in the summary (they change every sample while scaling); the CARD
    // events carry them.
    return "card hands L=${if (left) "Y" else "-"} R=${if (right) "Y" else "-"}$pinch grab=${o.grab} " +
        "kind=${o.frame.kind} anchor=${o.anchor}${if (o.focalInRange) "" else " focal-out-of-range"} " +
        "button=${if (o.pressed) "down" else "up"}"
}

private fun query(ex: HttpExchange): Map<String, String> =
    (ex.requestURI.query ?: "").split('&').filter { '=' in it }.associate {
        it.substringBefore('=') to java.net.URLDecoder.decode(it.substringAfter('='), "UTF-8")
    }

private fun summarize(left: Boolean, right: Boolean, r: ShutterOutput): String {
    val size = r.frame?.let { " size=%.3fx%.3fm".format(it.width, it.height) } ?: ""
    val tilt = r.frame?.let { if (it.tiltDeg != 0f) " tilt=%.0f°".format(it.tiltDeg) else " level" } ?: ""
    return "hands L=${if (left) "Y" else "-"} R=${if (right) "Y" else "-"} " +
        "phase=${r.phase} state=${r.state}$size$tilt"
}

private fun HttpExchange.reply(code: Int, type: String, bytes: ByteArray) {
    responseHeaders.add("Content-Type", type)
    responseHeaders.add("Cache-Control", "no-store")
    sendResponseHeaders(code, bytes.size.toLong())
    responseBody.use { it.write(bytes) }
}

private fun contentType(name: String) =
    when (name.substringAfterLast('.')) {
        "html" -> "text/html; charset=utf-8"
        "js", "mjs" -> "text/javascript; charset=utf-8"
        "wasm" -> "application/wasm"
        "css" -> "text/css; charset=utf-8"
        else -> "application/octet-stream"
    }

private fun stamp() = SimpleDateFormat("HH:mm:ss.SSS").format(Date())

private fun fileStamp() = SimpleDateFormat("yyyyMMdd-HHmmss-SSS").format(Date())
