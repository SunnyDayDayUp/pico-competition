package gesturecamera.sim

import gesturecamera.core.FrameTracker
import gesturecamera.core.GestureShutter
import gesturecamera.core.HandsSnapshot
import gesturecamera.core.capture.CameraExtrinsics
import gesturecamera.core.capture.CameraIntrinsics
import gesturecamera.core.capture.CameraPose
import gesturecamera.core.capture.CaptureClearance
import gesturecamera.core.capture.CaptureClearanceConfig
import gesturecamera.core.capture.CaptureGeometry
import gesturecamera.core.capture.CropPlan
import gesturecamera.recognition.FrameRecognizers
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.ShapeOutlines
import gesturecamera.recognition.Vec3
import gesturecamera.recognition.ViewBasis
import gesturecamera.recognition.hand.HandClearance
import gesturecamera.recognition.hand.P2
import gesturecamera.recognition.rect.RectOpening
import gesturecamera.recognition.rect.RectRecognizer
import java.awt.BasicStroke
import java.awt.Color
import java.awt.Font
import java.awt.RenderingHints
import java.awt.geom.Path2D
import java.awt.image.BufferedImage
import java.io.File
import javax.imageio.ImageIO
import kotlin.math.abs
import kotlin.math.max

/**
 * `captures <recording> [log] [debugDir] [outDir] [aspect]`: checks the hands-free framing (R-339)
 * offline against a device session, comparing the **current** rules with the rules the device ran
 * before 2026-12-15 ("old": frames defined from the head centre, rectangle centred in the opening,
 * crop clear of the hands at lock *and* at the shutter with no tolerance).
 *
 * - Replays the recording through both pipelines (recognizers + shutter) and reports every
 *   capture: shape, eye-view size, its share of the theoretical maximum (two-hand L: the largest
 *   rectangle of the set aspect in the box between the four finger edges, see [RectOpening]),
 *   the camera-view crop clearance (scale, gap before/after in camera pixels) with the default
 *   extrinsics, exactly as `PhotoCapturer` computes it, and the photo area as a share of the
 *   theoretical maximum seen from the camera (the most a hand-free photo can hold).
 * - Draws each capture as the camera sees it at the shutter (`cam-<t>-<by>.png` in outDir): hand
 *   model (cyan), joints (white), finger-edge box (thin yellow), theoretical maximum (dashed
 *   yellow), new frame (dashed white), new photo (green), old photo (amber, nearest old capture).
 * - For every `CAPTURE` line of that session in `watch.log`: the old crop's gap to the hands (from
 *   the logged quad and K) next to the new frame at the same moment, and on each debug frame
 *   (`capture-debug/frame-<stamp>-<KIND>.jpg`, half resolution) the hand model (cyan; it should
 *   cover the real hands, otherwise the extrinsics are off), the new frame (white) and crop
 *   (green) next to the old amber crop already in the image; saved to outDir.
 */
fun captureAnalysis(args: List<String>) {
    val rec = File(args[0])
    val log = File(args.getOrNull(1) ?: "${rec.parentFile.parentFile}/watch.log")
    val debugDir = File(args.getOrNull(2) ?: "${rec.parentFile.parentFile}/capture-debug")
    val outDir = File(args.getOrNull(3) ?: "${rec.parentFile.parentFile}/analysis").apply { mkdirs() }
    val aspect = args.getOrNull(4)?.toFloat() ?: 1.5f
    System.setProperty("java.awt.headless", "true")

    // Recorded heads already frame from the camera (FrameCodec); the old pipeline undoes that.
    val samples = rec.readLines().filter { FrameCodec.isSample(it) }.map { FrameCodec.parse(it) }
        .filter { it.head != null && !it.card }
        .map { s -> s.copy(left = s.left?.takeIf { valid(it) }, right = s.right?.takeIf { valid(it) }) }
    val extr = CameraExtrinsics()
    val sceneDepth = 3f
    val defaultK = CameraIntrinsics.HEADSET_3248

    val newP = Pipeline.current(aspect)
    val oldP = Pipeline.before20261215(aspect)
    var t0 = System.nanoTime()
    val newShots = newP.replay(samples, defaultK, extr, sceneDepth)
    val newMs = (System.nanoTime() - t0) / 1e6
    t0 = System.nanoTime()
    val oldShots = oldP.replay(samples, defaultK, extr, sceneDepth)
    val oldMs = (System.nanoTime() - t0) / 1e6
    println(
        "replay cost per sample (JVM, this machine): new %.3f ms (worst %.1f), old %.3f ms (worst %.1f), ${samples.size} samples".format(
            newMs / samples.size, newP.worstMs, oldMs / samples.size, oldP.worstMs,
        ),
    )
    // Theoretical maximum as the camera sees it (the most a hand-free photo can hold).
    val camRect = newP.rect
    fun camOpening(s: Shot): RectOpening? =
        if (s.by != "twoHandL" || s.lock == null) null
        else camRect.opening(s.lock.left, s.lock.right, CameraPose.framingHead(s.lock.head.copy(eyeOffset = Vec3.ZERO), extr), s.frame)

    println("== Captures in ${rec.name} (aspect=$aspect, K=${defaultK.width}x${defaultK.height}, scene depth ${sceneDepth}m)")
    println("eye/max = eye-view frame area / theoretical max in the same view; photo/max = photo area / theoretical max seen from the camera")
    println("pipe t        by        kind    size(cm)     eye/max  camScale  gapBefore  gapAfter  photo(kpx)  photo/max  image")
    val stats = HashMap<String, MutableList<Triple<Float?, Float, Float?>>>()
    for ((p, shots) in listOf(oldP to oldShots, newP to newShots)) {
        for (s in shots) {
            val c = s.plan?.clearance
            val eyeRatio = s.opening?.let { o -> frameImageArea(s.frame, s.lock?.head ?: s.head) / (o.w * o.h) }
            val photoPx = s.plan?.let { CaptureGeometry.polygonArea(it.quad) }
            val maxPx = camOpening(s)?.let { o -> o.w * o.h * defaultK.fx * defaultK.fy }
            val photoRatio = if (photoPx != null && maxPx != null) photoPx / maxPx else null
            var image = "-"
            if (p === newP) {
                val old = oldShots.minByOrNull { abs(it.t - s.t) }?.takeIf { abs(it.t - s.t) < 1500 }
                val file = File(outDir, "cam-${s.t}-${s.by}.png")
                drawCameraView(file, s, old, camOpening(s), defaultK, extr, sceneDepth)
                image = file.name
            }
            stats.getOrPut(p.name) { ArrayList() } += Triple(eyeRatio, c?.scale ?: 1f, photoRatio)
            println(
                "%-4s %-8d %-9s %-7s %5.1fx%-5.1f   %6s   %6s   %8s  %8s  %9s   %8s  %s".format(
                    p.name, s.t, s.by, s.frame.kind, s.frame.width * 100, s.frame.height * 100,
                    eyeRatio?.let { "%.2f".format(it) } ?: "-", c?.let { "%.2f".format(it.scale) } ?: "-",
                    c?.let { px(it.gapBeforePx) } ?: "-", c?.let { px(it.gapAfterPx) } ?: "-",
                    photoPx?.let { "%.0f".format(it / 1000f) } ?: "-", photoRatio?.let { "%.2f".format(it) } ?: "-", image,
                ),
            )
        }
    }
    for ((name, l) in stats) {
        fun avg(xs: List<Float>) = if (xs.isEmpty()) "-" else "%.2f".format(xs.average())
        println(
            "$name: captures=${l.size}  mean eye/max=${avg(l.mapNotNull { it.first })}  mean camScale=${avg(l.map { it.second })}  " +
                "min camScale=${l.minOfOrNull { it.second }?.let { "%.2f".format(it) } ?: "-"}  mean photo/max=${avg(l.mapNotNull { it.third })}",
        )
    }

    // --- logged captures of this session (what the device did) -------------------------------------
    val old = parseLog(log, rec.name)
    if (old.isEmpty()) {
        println("(no CAPTURE lines for ${rec.name} in ${log.path})")
        return
    }
    val tracker = FrameTracker(Pipeline.current(aspect).recognizers)
    val byT = old.associateBy { it.t }
    val pending = old.map { it.t }.sorted().toMutableList()
    val lockTimes = old.mapNotNull { it.lockT }.toSet()
    val atLock = HashMap<Long, HandsSnapshot>()
    val result = ArrayList<Pair<OldCapture, Pair<ShapeFrame?, HandsSnapshot>>>()
    for (s in samples) {
        tracker.update(s.left, s.right, s.head!!, s.t)
        for (lt in lockTimes) if (s.t >= lt && lt !in atLock) atLock[lt] = HandsSnapshot(s.left, s.right, s.head)
        while (pending.isNotEmpty() && s.t >= pending.first()) {
            val t = pending.removeAt(0)
            result += byT.getValue(t) to (tracker.frame to HandsSnapshot(s.left, s.right, s.head))
        }
    }
    println()
    println("== Logged captures (device) vs current frame at the same t")
    println("#  t       by        kind   oldCamGap   new: kind size(cm)    eyeGap(mm) camScale camGapBefore camGapAfter  overlay")
    for ((o, pair) in result) {
        val (f, now) = pair
        val k = o.k ?: defaultK
        val lock = o.lockT?.let { atLock[it] }
        // The old crop is judged against the hands at lock + shutter (what it tried to avoid).
        val oldHands = (lock?.hands ?: emptyList()) + now.hands
        val hands = CaptureGeometry.handsToClear(lock, now.left, now.right)
        val oldGap = o.quad?.let { oldGapPx(it, o.kind, now.head, k, extr, oldHands) }
        val plan = f?.let { CaptureGeometry.plan(it, it.kind, now.head, k, extr, sceneDepth, 1_000_000, hands) }
        val eyeGap = f?.let { CaptureGeometry.eyeGap(it, it.kind, lock?.head ?: now.head, lock?.hands ?: now.hands, CaptureClearanceConfig().handFor(it.kind)) }
        val image = File(debugDir, "frame-${o.stamp}-${o.kind}.jpg")
        val overlay = if (image.exists()) {
            val outFile = File(outDir, "overlay-${o.stamp}-${o.kind}.png")
            drawOverlay(image, outFile, f, plan?.clearance ?: CaptureClearance.NONE, now.head, k, extr, sceneDepth, hands, o)
            outFile.name
        } else "-"
        val c = plan?.clearance
        println(
            "%-2d %-7d %-9s %-6s %9s   %-8s %-12s %8s   %6s   %10s  %10s  %s".format(
                o.n, o.t, o.by, o.kind, oldGap?.let { px(it) } ?: "-",
                f?.kind ?: "none", f?.let { "%.1fx%.1f".format(it.width * 100, it.height * 100) } ?: "-",
                eyeGap?.let { mm(it) } ?: "-", c?.let { "%.2f".format(it.scale) } ?: "-",
                c?.let { px(it.gapBeforePx) } ?: "-", c?.let { px(it.gapAfterPx) } ?: "-", overlay,
            ),
        )
    }
    println("gaps: positive = clear by that much, negative = the hand model reaches that far into the frame")
}

/** One photo of a replay: the frozen frame, hands/head at lock and at the shutter, and the crop plan. */
private class Shot(
    val t: Long,
    val by: String,
    val frame: ShapeFrame,
    val lock: HandsSnapshot?,
    val head: HeadPose,
    val hands: List<HandJoints>,
    val plan: CropPlan?,
    val clearanceConfig: CaptureClearanceConfig,
    /** Two-hand L only: the opening at lock in the pipeline's own view. */
    val opening: RectOpening?,
)

/** A set of framing rules: recognizers, framing viewpoint, which hands the crop avoids, tolerance. */
private class Pipeline(
    val name: String,
    val recognizers: FrameRecognizers,
    val cameraViewpoint: Boolean,
    val shutterHandsOnly: Boolean,
    val clearance: CaptureClearanceConfig,
) {
    val rect: RectRecognizer = recognizers.recognizers.first { it.first == "twoHandL" }.second as RectRecognizer

    /** Recorded heads frame from the camera ([FrameCodec]); the old rules framed from the head centre. */
    fun head(h: HeadPose) = if (cameraViewpoint) h else h.copy(eyeOffset = Vec3.ZERO)

    /** Slowest single sample of the last [replay], milliseconds (recognizers + shutter). */
    var worstMs = 0.0
        private set

    fun replay(samples: List<Sample>, k: CameraIntrinsics, extr: CameraExtrinsics, sceneDepth: Float): List<Shot> {
        val shutter = GestureShutter(FrameTracker(recognizers))
        val out = ArrayList<Shot>()
        worstMs = 0.0
        for (s in samples) {
            val head = head(s.head!!)
            val t0 = System.nanoTime()
            val r = shutter.update(s.left, s.right, head, s.t)
            worstMs = max(worstMs, (System.nanoTime() - t0) / 1e6)
            val f = r.capture ?: continue
            val lock = r.lockHands
            val hands =
                if (shutterHandsOnly) CaptureGeometry.handsToClear(lock, s.left, s.right)
                else (lock?.hands ?: emptyList()) + listOfNotNull(s.left, s.right)
            val plan = CaptureGeometry.plan(f, f.kind, head, k, extr, sceneDepth, 1_000_000, hands, clearance)
            val by = recognizers.lastMatch ?: "-"
            val opening = if (by == "twoHandL" && lock != null) rect.opening(lock.left, lock.right, lock.head, f) else null
            out += Shot(s.t, by, f, lock, head, hands, plan, clearance, opening)
        }
        return out
    }

    companion object {
        fun current(aspect: Float) = Pipeline("new", FrameRecognizers.default(rectAspect = aspect), true, true, CaptureClearanceConfig())

        /** The rules the device ran until 2026-12-15 (head-centre framing, centred rectangle, strict crop). */
        fun before20261215(aspect: Float): Pipeline {
            val d = FrameRecognizers.default(rectAspect = aspect)
            val recognizers = FrameRecognizers(
                d.recognizers.map { (n, r) -> if (r is RectRecognizer) n to RectRecognizer(r.config.copy(centred = true)) else n to r },
            )
            return Pipeline("old", recognizers, false, false, CaptureClearanceConfig(intrusionTolerance = 0f))
        }
    }
}

/** Area of [f] in the image of [head]'s view (tan² units). */
private fun frameImageArea(f: ShapeFrame, head: HeadPose): Float {
    val view = ViewBasis.of(head) ?: return Float.NaN
    val pts = ShapeOutlines.path(ShapeKind.RECT, f.width, f.height).map { (x, y) ->
        view.project(f.center + f.right * x + f.up * y)?.let { P2(it.first, it.second) } ?: return Float.NaN
    }
    var a = 0f
    for (i in pts.indices) a += pts[i] cross pts[(i + 1) % pts.size]
    return abs(a / 2f)
}

/**
 * World outline of the photo crop: [frame] pushed out along the rays from [head]'s framing eye to
 * [sceneDepth] (like [CaptureGeometry.plan]) and shrunk / shifted as [c] says.
 */
private fun cropWorld(frame: ShapeFrame, head: HeadPose, c: CaptureClearance, sceneDepth: Float): List<Vec3>? {
    val eye = head.eye
    val toward = frame.normal.normalized() * -1f
    val distance = (frame.center - eye) dot toward
    if (distance < CameraPose.MIN_DEPTH) return null
    val s = max(1f, sceneDepth / distance)
    val r = frame.right.normalized()
    val u = frame.up.normalized()
    val center = eye + (frame.center - eye) * s + r * (c.offsetX * frame.width * s) + u * (c.offsetY * frame.height * s)
    return ShapeOutlines.path(frame.kind, frame.width * s * c.scale, frame.height * s * c.scale).map { (x, y) -> center + r * x + u * y }
}

/**
 * The camera's view at the shutter of [shot] (normalised camera image): what the photo is cut
 * from. Hand model at the shutter (cyan) and joints (white), the finger-edge box and theoretical
 * maximum of a two-hand L ([opening], yellow), the new frame (dashed white) and photo (green), and
 * the photo of the nearest [old] capture (amber).
 */
private fun drawCameraView(
    out: File, shot: Shot, old: Shot?, opening: RectOpening?, k: CameraIntrinsics, extr: CameraExtrinsics, sceneDepth: Float,
) {
    val cam = CameraPose.of(shot.head, extr) ?: return
    val proj = cam.normalized
    fun p2(w: Vec3) = proj.project(w)?.let { P2(it.first, it.second) }
    val obs = HandClearance.obstacles(proj, shot.hands, shot.clearanceConfig.handFor(shot.frame.kind))
    val c = p2(shot.frame.center) ?: return
    val size = 1000
    val scale = size / 0.8f // ±0.4 (tan) around the frame centre
    val img = BufferedImage(size, size, BufferedImage.TYPE_INT_RGB)
    val g = img.createGraphics()
    g.color = Color(40, 40, 40)
    g.fillRect(0, 0, size, size)
    g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON)
    fun x(p: P2) = (p.u - c.u) * scale + size / 2f
    fun y(p: P2) = size / 2f - (p.v - c.v) * scale
    fun path(pts: List<P2>, close: Boolean = true) = Path2D.Float().apply {
        pts.forEachIndexed { i, p -> if (i == 0) moveTo(x(p), y(p)) else lineTo(x(p), y(p)) }
        if (close) closePath()
    }
    fun world(pts: List<Vec3>?) = pts?.map { p2(it) ?: return null }
    g.color = Color(0, 220, 255, 90)
    for (cap in obs.capsules) {
        g.stroke = BasicStroke(2 * cap.r * scale, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND)
        g.draw(path(listOf(cap.a, cap.b), close = false))
    }
    for (poly in obs.polygons) {
        g.stroke = BasicStroke(2 * poly.r * scale, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND)
        val p = path(poly.pts)
        g.fill(p)
        g.draw(p)
    }
    g.color = Color.WHITE
    g.stroke = BasicStroke(1.5f)
    for (h in shot.hands) {
        val pts = h.toMediaPipeOrder().map { p2(it) }
        if (pts.any { it == null }) continue
        for (chain in listOf(listOf(0, 1, 2, 3, 4), listOf(5, 6, 7, 8), listOf(9, 10, 11, 12), listOf(13, 14, 15, 16), listOf(17, 18, 19, 20), listOf(0, 5, 9, 13, 17, 0))) {
            g.draw(path(chain.map { pts[it]!! }, close = false))
        }
    }
    if (opening != null) {
        val v = opening.view
        fun fromView(pts: List<P2>) = world(pts.map { v.unproject(it.u, it.v, opening.depth) })
        fromView(opening.box())?.let {
            g.color = Color(255, 220, 0)
            g.stroke = BasicStroke(1.5f)
            g.draw(path(it))
        }
        fromView(HandClearance.outline(ShapeKind.RECT, opening.center, opening.w, opening.h, opening.rotDeg))?.let {
            g.color = Color(255, 220, 0)
            g.stroke = BasicStroke(3f, BasicStroke.CAP_BUTT, BasicStroke.JOIN_MITER, 10f, floatArrayOf(10f, 7f), 0f)
            g.draw(path(it))
        }
    }
    old?.plan?.let { plan -> world(cropWorld(old.frame, old.head, plan.clearance, sceneDepth)) }?.let {
        g.color = Color(255, 160, 0)
        g.stroke = BasicStroke(3f)
        g.draw(path(it))
    }
    world(shot.frame.outline())?.let {
        g.color = Color.WHITE
        g.stroke = BasicStroke(2f, BasicStroke.CAP_BUTT, BasicStroke.JOIN_MITER, 10f, floatArrayOf(6f, 6f), 0f)
        g.draw(path(it))
    }
    val cl = shot.plan?.clearance ?: CaptureClearance.NONE
    world(cropWorld(shot.frame, shot.head, cl, sceneDepth))?.let {
        g.color = Color(40, 230, 80)
        g.stroke = BasicStroke(3f)
        g.draw(path(it))
    }
    g.font = Font(Font.SANS_SERIF, Font.BOLD, 17)
    val lines = listOf(
        "camera view at the shutter t=${shot.t} ${shot.by}: new ${shot.frame.kind} %.1fx%.1f cm, photo x%.2f (green)".format(
            shot.frame.width * 100, shot.frame.height * 100, cl.scale,
        ),
        old?.let { o ->
            "old (amber, t=${o.t}): %.1fx%.1f cm, photo x%.2f".format(o.frame.width * 100, o.frame.height * 100, o.plan?.clearance?.scale ?: 1f)
        } ?: "old: no capture within 1.5 s",
        "yellow: finger-edge box (thin), theoretical max of the aspect (dashed); white dashed: new frame; cyan: hand model",
    )
    lines.forEachIndexed { i, s ->
        g.color = Color.BLACK
        g.drawString(s, 11, 25 + i * 22)
        g.color = Color.WHITE
        g.drawString(s, 10, 24 + i * 22)
    }
    g.dispose()
    ImageIO.write(img, "png", out)
}

/** Device recordings fill untracked hands with zeros. */
private fun valid(h: HandJoints) = (h.indexTip - h.wrist).length() > 0.02f

private fun mm(v: Float) = if (v == Float.MAX_VALUE) "-" else "%.1f".format(v * 1000f)

private fun px(v: Float) = if (v == Float.MAX_VALUE) "-" else "%.0f".format(v)

private data class OldCapture(
    val n: Int, val t: Long, val by: String, val kind: ShapeKind, val stamp: String, val lockT: Long?,
    val quad: List<Pair<Float, Float>>?, val k: CameraIntrinsics?,
)

/** CAPTURE lines (and their PHOTO quad / K) of the session recorded to [recName]. */
private fun parseLog(log: File, recName: String): List<OldCapture> {
    if (!log.exists()) return emptyList()
    val lines = log.readLines()
    val start = lines.indexOfFirst { it.contains("RECORDING file=") && it.contains(recName) }
    if (start < 0) return emptyList()
    val end = (start + 1 until lines.size).firstOrNull { lines[it].contains("RECORDING file=") } ?: lines.size
    val year = Regex("session-(\\d{4})").find(recName)?.groupValues?.get(1) ?: "2026"
    val cap = Regex("^(\\d\\d)-(\\d\\d) (\\d\\d):(\\d\\d):(\\d\\d)\\.(\\d{3}).*CAPTURE #(\\d+) kind=(\\w+) by=(\\S+) t=(\\d+)")
    val lockRe = Regex("phase=COUNTDOWN .* t=(\\d+)")
    val photo = Regex("PHOTO saved=photo-(\\S+)-\\w+\\.png .*quad=(.*) K=CameraIntrinsics\\(fx=([\\d.]+), fy=([\\d.]+), cx=([\\d.]+), cy=([\\d.]+), width=(\\d+), height=(\\d+)")
    val photos = HashMap<String, Pair<List<Pair<Float, Float>>, CameraIntrinsics>>()
    for (i in start until end) {
        val m = photo.find(lines[i]) ?: continue
        val g = m.groupValues
        val quad = Regex("\\((-?[\\d.]+),(-?[\\d.]+)\\)").findAll(g[2]).map { it.groupValues[1].toFloat() to it.groupValues[2].toFloat() }.toList()
        photos[g[1]] = quad to CameraIntrinsics(g[3].toFloat(), g[4].toFloat(), g[5].toFloat(), g[6].toFloat(), g[7].toInt(), g[8].toInt())
    }
    val out = ArrayList<OldCapture>()
    var lastLock: Long? = null
    for (i in start until end) {
        lockRe.find(lines[i])?.let { lastLock = it.groupValues[1].toLong() }
        val m = cap.find(lines[i]) ?: continue
        val g = m.groupValues
        val logStamp = "$year${g[1]}${g[2]}-${g[3]}${g[4]}${g[5]}-${g[6]}"
        // The photo stamp is taken a moment after the CAPTURE line (usually 0–1 ms): use the
        // first PHOTO saved after it, before the next CAPTURE.
        val stamp = (i + 1 until end).asSequence().takeWhile { cap.find(lines[it]) == null }
            .mapNotNull { photo.find(lines[it])?.groupValues?.get(1) }.firstOrNull() ?: logStamp
        val p = photos[stamp]
        out += OldCapture(g[7].toInt(), g[10].toLong(), g[9], ShapeKind.valueOf(g[8]), stamp, lastLock, p?.first, p?.second)
    }
    return out
}

/** Gap (camera px) between the hands and the old crop: its quad, masked to the shape. */
private fun oldGapPx(
    quad: List<Pair<Float, Float>>, kind: ShapeKind, head: HeadPose, k: CameraIntrinsics, extr: CameraExtrinsics, hands: List<HandJoints>,
): Float {
    if (hands.isEmpty()) return Float.MAX_VALUE
    val cam = CameraPose.of(head, extr) ?: return Float.MAX_VALUE
    val outline = shapeInQuad(quad, kind).map { (u, v) -> P2((u - k.cx) / k.fx, (k.cy - v) / k.fy) }
    return HandClearance.clearance(outline, HandClearance.obstacles(cam.normalized, hands, CaptureClearanceConfig().handFor(kind))) * k.fx
}

/** The [kind] outline mapped into the image quad (TL, TR, BR, BL) by the crop homography. */
private fun shapeInQuad(quad: List<Pair<Float, Float>>, kind: ShapeKind): List<Pair<Float, Float>> {
    val plan = gesturecamera.core.capture.CropPlan(quad, 1000, 1000, null, 1f, 1f)
    val m = CaptureGeometry.outputToImage(plan)
    return ShapeOutlines.path(kind, 1f, 1f).map { (x, y) -> CaptureGeometry.applyHomography(m, (x + 0.5f) * 1000f, (0.5f - y) * 1000f) }
}

private fun drawOverlay(
    image: File, out: File, frame: ShapeFrame?, clearance: gesturecamera.core.capture.CaptureClearance, head: HeadPose, k: CameraIntrinsics, extr: CameraExtrinsics,
    sceneDepth: Float, hands: List<HandJoints>, o: OldCapture,
) {
    val src = ImageIO.read(image)
    val img = BufferedImage(src.width, src.height, BufferedImage.TYPE_INT_RGB)
    val g = img.createGraphics()
    g.drawImage(src, 0, 0, null)
    g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON)
    val f = src.width.toFloat() / k.width // debug frames are saved at half resolution
    fun path(pts: List<Pair<Float, Float>>, close: Boolean = true) = Path2D.Float().apply {
        pts.forEachIndexed { i, (x, y) -> if (i == 0) moveTo(x * f, y * f) else lineTo(x * f, y * f) }
        if (close) closePath()
    }
    CaptureGeometry.handModelPixels(hands, head, k, extr)?.let { model ->
        g.color = Color(0, 220, 255, 70)
        for ((a, b, r) in model.capsules) {
            g.stroke = BasicStroke(2 * r * f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND)
            g.draw(path(listOf(a, b), close = false))
        }
        for ((poly, r) in model.palms) {
            g.stroke = BasicStroke(2 * r * f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND)
            val p = path(poly)
            g.fill(p)
            g.draw(p)
        }
        g.color = Color(0, 220, 255)
        g.stroke = BasicStroke(2f)
        for ((a, b, _) in model.capsules) g.draw(path(listOf(a, b), close = false))
    }
    if (frame != null) {
        CaptureGeometry.projectedOutline(frame, head, k, extr, sceneDepth)?.let {
            g.color = Color.WHITE
            g.stroke = BasicStroke(3f, BasicStroke.CAP_BUTT, BasicStroke.JOIN_MITER, 10f, floatArrayOf(12f, 8f), 0f)
            g.draw(path(it))
        }
        CaptureGeometry.projectedOutline(frame, head, k, extr, sceneDepth, clearance)?.let {
            g.color = Color(40, 230, 80)
            g.stroke = BasicStroke(4f)
            g.draw(path(it))
        }
    }
    g.font = Font(Font.SANS_SERIF, Font.BOLD, 26)
    g.color = Color.BLACK
    val label = "#${o.n} ${o.by} t=${o.t}  amber=old crop  white=new frame  green=new crop (x%.2f)  cyan=hand model".format(clearance.scale)
    g.drawString(label, 21, 41)
    g.color = Color.WHITE
    g.drawString(label, 20, 40)
    g.dispose()
    ImageIO.write(img, "png", out)
}


/** `recog <recording> <t,...>`: every recognizer's raw result (enter and exit thresholds) at those samples. */
fun recognizerProbe(rec: File, times: List<Long>) {
    val samples = rec.readLines().filter { FrameCodec.isSample(it) }.map { FrameCodec.parse(it) }
        .map { s -> s.copy(left = s.left?.takeIf { valid(it) }, right = s.right?.takeIf { valid(it) }) }
    val all = FrameRecognizers.default().recognizers
    for (t in times) {
        val s = samples.firstOrNull { it.t >= t } ?: continue
        val head = s.head ?: HeadPose.ORIGIN
        val line = all.joinToString("  ") { (name, r) ->
            val enter = r.recognize(s.left, s.right, head, null)
            // Any non-null previous frame selects the exit thresholds.
            val prev = enter ?: ShapeFrame(gesturecamera.recognition.Vec3.ZERO, gesturecamera.recognition.Vec3(1f, 0f, 0f), gesturecamera.recognition.Vec3.UP, gesturecamera.recognition.Vec3(0f, 0f, 1f), 0.1f, 0.1f)
            val exit = r.recognize(s.left, s.right, head, prev)
            fun d(f: ShapeFrame?) = f?.let { "%.1fx%.1f".format(it.width * 100, it.height * 100) } ?: "-"
            if (enter == null && exit == null) "" else "$name=${d(enter)}/${d(exit)}"
        }.trim()
        println("t=$t (sample ${s.t}) L=${s.left != null} R=${s.right != null}  $line")
    }
}
