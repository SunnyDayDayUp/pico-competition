package gesturecamera.core.card

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.ShapeOutlines
import gesturecamera.recognition.Vec3
import gesturecamera.recognition.ViewBasis
import java.util.Locale
import kotlin.math.abs
import kotlin.math.hypot

enum class Hand { LEFT, RIGHT }

/** What the hands are doing with the card. */
enum class CardGrab {
    NONE,

    /** One hand pinched on the card (or its handle); the card follows the pinch point. */
    DRAG,

    /** Both hands pinched on / near the card; their separation scales it (changes the focal). */
    SCALE,
}

/** Things that happened on one sample (for logs; the simulator writes them as `CARD …` lines). */
sealed class CardEvent {
    abstract fun describe(): String

    data class Grab(val hand: Hand, val onHandle: Boolean, val focalMm: Float) : CardEvent() {
        override fun describe() = "grab hand=$hand${if (onHandle) " handle" else ""} focal=${mm(focalMm)}"
    }

    data class Release(val hand: Hand, val focalMm: Float) : CardEvent() {
        override fun describe() = "release hand=$hand focal=${mm(focalMm)}"
    }

    data class ScaleStart(val focalMm: Float) : CardEvent() {
        override fun describe() = "scale start focal=${mm(focalMm)}"
    }

    data class ScaleEnd(val fromMm: Float, val toMm: Float) : CardEvent() {
        override fun describe() = "scale end focal ${mm(fromMm)} -> ${mm(toMm)}"
    }

    data class FocalChanged(val fromMm: Float, val toMm: Float, val reason: String) : CardEvent() {
        override fun describe() = "focal ${mm(fromMm)} -> ${mm(toMm)} ($reason)"
    }

    data class ShapeChanged(val kind: ShapeKind) : CardEvent() {
        override fun describe() = "shape $kind"
    }

    data class AnchorChanged(val anchor: CardAnchor, val focalMm: Float) : CardEvent() {
        override fun describe() = "anchor $anchor focal=${mm(focalMm)}"
    }

    /**
     * [source]: "cable" (thumb press while holding the button), "thumb" (poke on the hanging
     * button) or "key" (UI button / keyboard fallback). [detail]: measurements for calibration.
     */
    data class Press(val source: String, val detail: String = "") : CardEvent() {
        override fun describe() = "press source=$source" + if (detail.isEmpty()) "" else " $detail"
    }

    /** The cable-release button was grabbed by [hand]'s pinch. */
    data class CableGrab(val hand: Hand, val detail: String) : CardEvent() {
        override fun describe() = "cable grab hand=$hand $detail"
    }

    /** The held button was dropped; [reason]: "open" (hand opened), "lost" (tracking), "reset". */
    data class CableDrop(val hand: Hand, val reason: String) : CardEvent() {
        override fun describe() = "cable drop hand=$hand reason=$reason"
    }

    /** Thumb of the holding hand went down / up (for calibration logs); [sideMm] null at the tip. */
    data class CableThumb(val down: Boolean, val sideMm: Float?) : CardEvent() {
        override fun describe() =
            "cable thumb ${if (down) "down" else "up"} side=" + (sideMm?.let { String.format(Locale.US, "%.1fmm", it) } ?: "tip")
    }

    data class Capture(val kind: ShapeKind, val focalMm: Float, val anchor: CardAnchor) : CardEvent() {
        override fun describe() = "capture kind=$kind focal=${mm(focalMm)} anchor=$anchor"
    }

    protected fun mm(f: Float) = String.format(Locale.US, "%.1fmm", f)
}

/** One hand's pinch for rendering: [point] is the thumb/index midpoint (world). */
data class PinchInfo(val point: Vec3, val pinched: Boolean)

/**
 * A region where pinches belong to other UI (e.g. a panel's grab disc): a pinch starting within
 * [radius] (metres, measured in the view at the zone's depth) of [center] never grabs the card or
 * the cable button.
 */
data class UiZone(val center: Vec3, val radius: Float)

/** Card mode output for one sample; world-space positions so renderers project them. */
data class CardOutput(
    /** The card outline to draw (kind + exact vector outline). */
    val frame: ShapeFrame,
    /** Equivalent focal length now (HEAD: the set focal; WORLD: from the subtended angle). */
    val focalMm: Float,
    /** False when a WORLD card is seen at a focal outside the open range (viewer moved). */
    val focalInRange: Boolean,
    val anchor: CardAnchor,
    val grab: CardGrab,
    val grabHands: List<Hand>,
    /** Drag handle centre (near the top-right corner). */
    val handle: Vec3,
    /** Where the shutter cable leaves the card (lowest outline point on the vertical centreline). */
    val cableTop: Vec3,
    /** Shutter button centre (end of the cable): hanging below the card, or in the holding hand. */
    val button: Vec3,
    /** Direction the button face points (world): the card normal when hanging, the thumb side when held. */
    val buttonNormal: Vec3,
    val buttonRadius: Float,
    /** The hand holding the cable-release button, or null when it hangs under the card. */
    val buttonHeldBy: Hand?,
    /** 0..1 button travel (sinking while the thumb dwells / presses; 1 after firing). */
    val pressProgress: Float,
    val pressed: Boolean,
    /** Non-null exactly once per shot: the region to capture. */
    val capture: ShapeFrame?,
    val pinches: Map<Hand, PinchInfo>,
    val events: List<CardEvent>,
)

/**
 * Card mode (项目构想.md 3.1 模式二, 3.2 快门线, 3.4 卡片模式的元素): a fixed-shape viewfinder card the
 * user drags and resizes with pinches, and fires with a thumb on the shutter-cable button.
 *
 * Gesture rules (all thresholds in [CardConfig]):
 * - **Pinch** per hand: [PinchDetector] (enter < 2 cm, exit > 3.5 cm).
 * - **Drag**: a pinch that *starts* with its pinch point inside the card's image bounding box
 *   (+ [CardConfig.grabMarginUv]) or on the drag handle grabs the card; while held the card centre
 *   follows the pinch point in the image plane at constant depth; unpinch releases. A pinch that
 *   starts elsewhere is ignored until that hand unpinches.
 * - **Scale**: while one hand drags, the other hand starting a pinch within the bounding box
 *   (+ [CardConfig.scaleMarginUv]) switches to two-hand scaling: size × (current image distance
 *   between the pinch points / distance at scale start); the centre follows the pinch midpoint.
 *   Releasing one hand returns to dragging with the other.
 * - **Cable release**: a pinch starting on the hanging button grabs it (checked before the card,
 *   so it never starts a drag or scale); the button then sits in that hand and a thumb press onto
 *   the side of the index finger fires ([ThumbPress], [CableHoldConfig]); opening the hand drops
 *   it. The holding hand cannot grab the card; the other hand still can.
 * - **Poke**: [CableShutter] (thumb dwell on the hanging button); disabled while grabbed.
 * - **UI**: pinches starting in a [UiZone] are ignored; while `uiBusy` (a panel is being dragged
 *   with the system gesture) a running grab ends, no pinch grabs and the shutter cannot fire.
 *
 * Placement: the card faces the viewer and stays level by gravity ([HeadPose.worldUp]).
 * Settings calls ([setShape], [setFocal], [setAnchor], [requestShutter]) take effect immediately
 * and their events are reported by the next [update].
 */
class CardController(val config: CardConfig = CardConfig()) {
    var kind: ShapeKind = config.defaultShape
        private set
    var anchor: CardAnchor = config.defaultAnchor
        private set

    // HEAD anchor: placement relative to the view (image-plane centre, depth along forward).
    private var headU = config.defaultCenterU
    private var headV = config.defaultCenterV
    private var headDepth = config.defaultDepth
    private var headFocal = config.clampFocal(config.defaultFocalMm)

    // WORLD anchor: fixed pose and physical size (created when switching to WORLD).
    private var world: ShapeFrame? = null

    private var lastHead: HeadPose = HeadPose.ORIGIN
    private val pending = mutableListOf<CardEvent>()
    private var shutterRequested = false

    private val pinch = mapOf(Hand.LEFT to PinchDetector(config.pinch), Hand.RIGHT to PinchDetector(config.pinch))
    private val ignored = mutableSetOf<Hand>()
    private val shutter = CableShutter(config.shutter)
    private val thumbPress = ThumbPress(config.shutter.thumbPress)
    private val pinchEndedAt = mutableMapOf<Hand, Long>()

    /** The hand holding the cable-release button (null: hanging). */
    var buttonHolder: Hand? = null
        private set
    private var holdOpenSince = Long.MIN_VALUE
    private var holdLostSince = Long.MIN_VALUE
    private var lastGrip: GripPose? = null
    private var thumbDown = false

    var grab = CardGrab.NONE
        private set
    private var dragHand: Hand? = null
    private var dragOffset = Uv(0f, 0f)
    private var dragDepth = 0f
    private var grabEndedAt = Long.MIN_VALUE

    // Two-hand scale start values.
    private var scaleStartDist = 1f
    private var scaleStartMid = Uv(0f, 0f)
    private var scaleStartCenter = Uv(0f, 0f)
    private var scaleStartFocal = 0f
    private var scaleStartWidth = 0f
    private var scaleStartFocalMm = 0f

    init {
        if (anchor == CardAnchor.WORLD) world = facing(ViewBasis.of(lastHead)!!, headUvCenter(), headDepth, headWidth(), lastHead)
    }

    // --- settings ------------------------------------------------------------------------------

    fun setShape(newKind: ShapeKind) {
        require(newKind in CARD_SHAPES) { "$newKind is not a card shape" }
        if (newKind == kind) return
        kind = newKind
        world = world?.let { it.copy(kind = newKind, height = it.width / ShapeOutlines.aspect(newKind)) }
        pending += CardEvent.ShapeChanged(newKind)
    }

    /**
     * Sets the equivalent focal (clamped to the open range). HEAD: resizes to 36·d/f. WORLD: keeps
     * the card's position, turns it to face the viewer and resizes it so it subtends that focal now.
     */
    fun setFocal(mm: Float) {
        val from = focalNow(lastHead)
        val f = config.clampFocal(mm)
        when (anchor) {
            CardAnchor.HEAD -> headFocal = f
            CardAnchor.WORLD -> {
                val w = world ?: return
                val dist = (w.center - lastHead.position).length()
                world = faceAt(w.center, CardOptics.widthAt(dist, f), lastHead)
            }
        }
        val to = focalNow(lastHead)
        if (abs(to - from) >= 0.05f) pending += CardEvent.FocalChanged(from, to, "preset")
    }

    /**
     * Switches anchor keeping what the user sees: HEAD → WORLD places the card at its current
     * world position, facing the eye, sized so its subtended focal equals the head-locked focal
     * (for an off-centre card the two focal definitions differ slightly — image-plane width vs.
     * subtended angle — so the displayed focal would otherwise jump). WORLD → HEAD keeps its image
     * position and depth, and takes the current focal (clamped).
     */
    fun setAnchor(newAnchor: CardAnchor) {
        if (newAnchor == anchor) return
        endGrab(Long.MIN_VALUE)
        val head = lastHead
        val basis = ViewBasis.of(head)
        if (newAnchor == CardAnchor.WORLD) {
            val c = frameNow(head).center
            world = faceAt(c, CardOptics.widthAt((c - head.position).length(), headFocal), head)
        } else {
            val w = world
            val p = if (w != null && basis != null) basis.project(w.center) else null
            if (w != null && p != null) {
                headU = p.first
                headV = p.second
                headDepth = p.third
                headFocal = config.clampFocal(CardOptics.subtendedFocal(w, head.position))
            }
        }
        anchor = newAnchor
        pending += CardEvent.AnchorChanged(newAnchor, focalNow(head))
    }

    /** Keyboard / UI fallback: fires the shutter on the next [update]. */
    fun requestShutter() {
        shutterRequested = true
    }

    /** Back to the default card (keeps shape and anchor). */
    fun resetPlacement() {
        endGrab(Long.MIN_VALUE)
        headU = config.defaultCenterU
        headV = config.defaultCenterV
        headDepth = config.defaultDepth
        headFocal = config.clampFocal(config.defaultFocalMm)
        if (anchor == CardAnchor.WORLD) {
            world = ViewBasis.of(lastHead)?.let { facing(it, headUvCenter(), headDepth, headWidth(), lastHead) }
        }
        pinch.values.forEach { it.reset() }
        ignored.clear()
        shutter.reset()
        buttonHolder?.let { pending += CardEvent.CableDrop(it, "reset") }
        dropButton(Long.MIN_VALUE)
    }

    /** Current card frame for [head] (also usable between updates, e.g. to render). */
    fun frameNow(head: HeadPose): ShapeFrame {
        val w = world
        if (anchor == CardAnchor.WORLD && w != null) return w
        val basis = ViewBasis.of(head) ?: ViewBasis.of(HeadPose.ORIGIN)!!
        val width = headWidth()
        return ShapeFrame(
            center = basis.unproject(headU, headV, headDepth),
            right = basis.right,
            up = basis.up,
            normal = basis.forward * -1f,
            width = width,
            height = width / ShapeOutlines.aspect(kind),
            tiltDeg = 0f,
            kind = kind,
        )
    }

    /** Equivalent focal now: HEAD → the set focal; WORLD → from the angle the card subtends. */
    fun focalNow(head: HeadPose): Float {
        val w = world
        return if (anchor == CardAnchor.WORLD && w != null) CardOptics.subtendedFocal(w, head.position) else headFocal
    }

    // --- per sample ----------------------------------------------------------------------------

    /**
     * One tracking sample. [uiBusy]: a 2D panel is being dragged with the system gesture (see
     * class doc). [uiZones]: where pinches belong to other UI.
     */
    fun update(
        left: HandJoints?,
        right: HandJoints?,
        head: HeadPose,
        nowMillis: Long,
        uiBusy: Boolean = false,
        uiZones: List<UiZone> = emptyList(),
    ): CardOutput {
        lastHead = head
        val basis = ViewBasis.of(head)
        val events = pending.toMutableList()
        pending.clear()
        val joints = mapOf(Hand.LEFT to left, Hand.RIGHT to right)

        pinch.getValue(Hand.LEFT).update(left, basis, nowMillis)
        pinch.getValue(Hand.RIGHT).update(right, basis, nowMillis)
        for ((h, p) in pinch) {
            if (p.justReleased) pinchEndedAt[h] = nowMillis
            if (!p.pinched) ignored -= h
        }

        // Pinches that belong elsewhere: UI zones, a UI drag, the hand holding the button.
        if (uiBusy) {
            if (grab != CardGrab.NONE) {
                events += CardEvent.Release(dragHand ?: Hand.LEFT, focalNow(head))
                endGrab(nowMillis)
            }
            for ((h, p) in pinch) if (p.pinched) ignored += h
        }
        if (basis != null) {
            for ((h, p) in pinch) {
                if (!p.justPinched || h in ignored) continue
                val pt = p.point ?: continue
                if (h == buttonHolder || uiZones.any { hitsZone(basis, pt, it) }) ignored += h
            }
            tryGrabButton(basis, head, nowMillis, events)
            updateGrab(basis, head, nowMillis, events)
        }

        val frame = frameNow(head)
        val focal = focalNow(head)
        val geo = geometry(frame)

        // Cable release held in a hand.
        val holder = buttonHolder
        var heldPress: ThumbPress.Result? = null
        if (holder != null) {
            val hj = joints.getValue(holder)
            heldPress = thumbPress.update(hj, nowMillis)
            if (hj != null) lastGrip = CableHand.grip(hj, config.shutter.hold)
            val hold = config.shutter.hold
            val reason = when {
                hj == null -> {
                    holdOpenSince = Long.MIN_VALUE
                    if (holdLostSince == Long.MIN_VALUE) holdLostSince = nowMillis
                    if (nowMillis - holdLostSince >= hold.lostMillis) "lost" else null
                }
                CableHand.isOpen(hj, hold) -> {
                    holdLostSince = Long.MIN_VALUE
                    if (holdOpenSince == Long.MIN_VALUE) holdOpenSince = nowMillis
                    if (nowMillis - holdOpenSince >= hold.openMillis) "open" else null
                }
                else -> {
                    holdLostSince = Long.MIN_VALUE
                    holdOpenSince = Long.MIN_VALUE
                    null
                }
            }
            if (heldPress.pressed != thumbDown) {
                thumbDown = heldPress.pressed
                events += CardEvent.CableThumb(thumbDown, heldPress.sideDistance?.let { it * 1000f })
            }
            if (reason != null) {
                events += CardEvent.CableDrop(holder, reason)
                dropButton(nowMillis)
            }
        }

        // Poke on the hanging button.
        var press = CableShutter.Result(shutter.state, 0f, pressed = false, fired = false)
        var pokeDetail = ""
        if (basis != null && buttonHolder == null) {
            val b = basis.project(geo.button)
            if (b != null) {
                val radiusUv = config.shutter.buttonRadius / b.third
                var eligible: Float? = null
                var any: Float? = null
                for ((h, p) in pinch) {
                    val tip = p.thumbTip ?: continue
                    val t = basis.project(tip) ?: continue
                    val d = hypot(t.first - b.first, t.second - b.second)
                    any = minOf(any ?: d, d)
                    val dz = t.third - b.third
                    val recentPinch = pinchEndedAt[h]?.let { nowMillis - it < config.shutter.pinchReleaseLockoutMillis } == true
                    val ok = !p.pinched && !recentPinch && h !in grabHands() &&
                        dz >= -config.shutter.pokeDepthFront && dz <= config.shutter.pokeDepthBehind
                    if (ok && (eligible == null || d < eligible)) {
                        eligible = d
                        pokeDetail = String.format(Locale.US, "hand=%s dz=%+.1fcm", h, dz * 100f)
                    }
                }
                val blocked = uiBusy || grab != CardGrab.NONE ||
                    (grabEndedAt != Long.MIN_VALUE && nowMillis - grabEndedAt < config.shutter.lockoutAfterGrabMillis)
                press = shutter.update(eligible, any, radiusUv, blocked, nowMillis)
            }
        }
        var capture: ShapeFrame? = null
        if (heldPress != null && heldPress.fired && !uiBusy) {
            events += CardEvent.Press("cable", "hand=$holder side=" + (heldPress.sideDistance?.let { String.format(Locale.US, "%.1fmm", it * 1000f) } ?: "tip"))
            capture = frame
        }
        if (capture == null && press.fired) {
            events += CardEvent.Press("thumb", pokeDetail)
            capture = frame
        }
        if (shutterRequested) {
            shutterRequested = false
            if (capture == null) {
                events += CardEvent.Press("key")
                capture = frame
            }
        }
        if (capture != null) events += CardEvent.Capture(kind, focal, anchor)

        val pinches = pinch.entries.mapNotNull { (h, p) -> p.point?.let { h to PinchInfo(it, p.pinched) } }.toMap()
        return CardOutput(
            frame = frame,
            focalMm = focal,
            focalInRange = focal >= config.minFocalMm - 0.5f && focal <= config.maxFocalMm + 0.5f,
            anchor = anchor,
            grab = grab,
            grabHands = grabHands(),
            handle = geo.handle,
            cableTop = geo.cableTop,
            button = if (buttonHolder != null) lastGrip?.center ?: geo.button else geo.button,
            buttonNormal = if (buttonHolder != null) lastGrip?.normal ?: frame.normal else frame.normal,
            buttonRadius = config.shutter.buttonRadius,
            buttonHeldBy = buttonHolder,
            pressProgress = heldPress?.takeIf { buttonHolder != null }?.sink ?: press.progress,
            pressed = heldPress?.takeIf { buttonHolder != null }?.pressed ?: press.pressed,
            capture = capture,
            pinches = pinches,
            events = events,
        )
    }

    private fun grabHands(): List<Hand> =
        when (grab) {
            CardGrab.NONE -> emptyList()
            CardGrab.DRAG -> listOfNotNull(dragHand)
            CardGrab.SCALE -> listOf(Hand.LEFT, Hand.RIGHT)
        }

    private fun updateGrab(basis: ViewBasis, head: HeadPose, now: Long, events: MutableList<CardEvent>) {
        // Ends first: a released hand ends its grab.
        when (grab) {
            CardGrab.SCALE -> {
                val l = pinch.getValue(Hand.LEFT).pinched
                val r = pinch.getValue(Hand.RIGHT).pinched
                if (!l || !r) {
                    events += CardEvent.ScaleEnd(scaleStartFocalMm, focalNow(head))
                    val remaining = if (l) Hand.LEFT else if (r) Hand.RIGHT else null
                    if (remaining != null) {
                        startDrag(remaining, basis, head)
                    } else {
                        events += CardEvent.Release(dragHand ?: Hand.LEFT, focalNow(head))
                        endGrab(now)
                    }
                }
            }
            CardGrab.DRAG -> {
                val h = dragHand!!
                if (!pinch.getValue(h).pinched) {
                    events += CardEvent.Release(h, focalNow(head))
                    endGrab(now)
                }
            }
            CardGrab.NONE -> Unit
        }

        // Starts: only pinches that begin this sample can grab.
        for (h in Hand.values()) {
            val p = pinch.getValue(h)
            if (!p.justPinched || h in ignored) continue
            val uv = p.point?.let { basis.project(it) }?.let { Uv(it.first, it.second) }
            if (uv == null) {
                ignored += h
                continue
            }
            val frame = frameNow(head)
            when (grab) {
                CardGrab.NONE -> {
                    val onHandle = hitHandle(frame, basis, uv)
                    if (onHandle || hitCard(frame, basis, uv, config.grabMarginUv)) {
                        startDrag(h, basis, head)
                        events += CardEvent.Grab(h, onHandle, focalNow(head))
                    } else {
                        ignored += h
                    }
                }
                CardGrab.DRAG ->
                    if (h != dragHand && (hitHandle(frame, basis, uv) || hitCard(frame, basis, uv, config.scaleMarginUv))) {
                        startScale(basis, head)
                        events += CardEvent.ScaleStart(focalNow(head))
                    } else {
                        ignored += h
                    }
                CardGrab.SCALE -> Unit
            }
        }

        // Motion.
        when (grab) {
            CardGrab.DRAG -> {
                val uv = pinchUv(dragHand!!, basis) ?: return
                moveCenter(Uv(uv.u + dragOffset.u, uv.v + dragOffset.v), dragDepth, basis, head, width = null)
            }
            CardGrab.SCALE -> {
                val l = pinchUv(Hand.LEFT, basis) ?: return
                val r = pinchUv(Hand.RIGHT, basis) ?: return
                val s = hypot(l.u - r.u, l.v - r.v) / scaleStartDist
                val mid = Uv((l.u + r.u) / 2f, (l.v + r.v) / 2f)
                val center = Uv(scaleStartCenter.u + mid.u - scaleStartMid.u, scaleStartCenter.v + mid.v - scaleStartMid.v)
                when (anchor) {
                    CardAnchor.HEAD -> {
                        headFocal = config.clampFocal(scaleStartFocal / s)
                        moveCenter(center, dragDepth, basis, head, width = null)
                    }
                    CardAnchor.WORLD -> moveCenter(center, dragDepth, basis, head, width = scaleStartWidth * s)
                }
            }
            CardGrab.NONE -> Unit
        }
    }

    private fun startDrag(h: Hand, basis: ViewBasis, head: HeadPose) {
        val c = basis.project(frameNow(head).center) ?: return
        val p = pinchUv(h, basis) ?: return
        grab = CardGrab.DRAG
        dragHand = h
        dragOffset = Uv(c.first - p.u, c.second - p.v)
        dragDepth = c.third
    }

    private fun startScale(basis: ViewBasis, head: HeadPose) {
        val l = pinchUv(Hand.LEFT, basis) ?: return
        val r = pinchUv(Hand.RIGHT, basis) ?: return
        val frame = frameNow(head)
        val c = basis.project(frame.center) ?: return
        grab = CardGrab.SCALE
        scaleStartDist = maxOf(hypot(l.u - r.u, l.v - r.v), config.minScaleStartDistUv)
        scaleStartMid = Uv((l.u + r.u) / 2f, (l.v + r.v) / 2f)
        scaleStartCenter = Uv(c.first, c.second)
        scaleStartFocal = headFocal
        scaleStartWidth = frame.width
        scaleStartFocalMm = focalNow(head)
        dragDepth = c.third
    }

    /** A pinch starting on the hanging button grabs it (before the card can see that pinch). */
    private fun tryGrabButton(basis: ViewBasis, head: HeadPose, now: Long, events: MutableList<CardEvent>) {
        if (buttonHolder != null) return
        val hold = config.shutter.hold
        val button = geometry(frameNow(head)).button
        val b = basis.project(button) ?: return
        for ((h, p) in pinch) {
            if (!p.justPinched || h in ignored || h in grabHands()) continue
            val q = p.point?.let { basis.project(it) } ?: continue
            val lateral = hypot(q.first - b.first, q.second - b.second) * b.third
            val dz = q.third - b.third
            if (lateral <= hold.grabRadius && dz >= -hold.grabDepthFront && dz <= hold.grabDepthBehind) {
                buttonHolder = h
                ignored += h
                thumbPress.reset()
                thumbDown = false
                holdOpenSince = Long.MIN_VALUE
                holdLostSince = Long.MIN_VALUE
                lastGrip = null
                events += CardEvent.CableGrab(h, String.format(Locale.US, "lateral=%.1fcm dz=%+.1fcm", lateral * 100f, dz * 100f))
                return
            }
        }
    }

    private fun dropButton(now: Long) {
        buttonHolder = null
        thumbPress.reset()
        thumbDown = false
        lastGrip = null
        holdOpenSince = Long.MIN_VALUE
        holdLostSince = Long.MIN_VALUE
        if (now != Long.MIN_VALUE) grabEndedAt = now
    }

    private fun hitsZone(basis: ViewBasis, p: Vec3, zone: UiZone): Boolean {
        val q = basis.project(p) ?: return false
        val z = basis.project(zone.center) ?: return false
        return hypot(q.first - z.first, q.second - z.second) * z.third <= zone.radius
    }

    private fun endGrab(now: Long) {
        if (grab != CardGrab.NONE && now != Long.MIN_VALUE) grabEndedAt = now
        grab = CardGrab.NONE
        dragHand = null
    }

    /**
     * Moves the card centre to image point [c] at [depth] (along forward). HEAD: stores the image
     * position. WORLD: places it there facing the viewer; [width] (if given) is clamped so the
     * focal seen from here stays in range.
     */
    private fun moveCenter(c: Uv, depth: Float, basis: ViewBasis, head: HeadPose, width: Float?) {
        when (anchor) {
            CardAnchor.HEAD -> {
                headU = c.u
                headV = c.v
                headDepth = depth
            }
            CardAnchor.WORLD -> {
                val w = world ?: return
                val center = basis.unproject(c.u, c.v, depth)
                val dist = (center - head.position).length()
                val newWidth = (width ?: w.width).let {
                    if (width == null) it
                    else it.coerceIn(CardOptics.widthAt(dist, config.maxFocalMm), CardOptics.widthAt(dist, config.minFocalMm))
                }
                world = faceAt(center, newWidth, head)
            }
        }
    }

    private fun faceAt(center: Vec3, width: Float, head: HeadPose): ShapeFrame {
        var normal = (head.position - center).normalized()
        if (normal == Vec3.ZERO) normal = head.forward.normalized() * -1f
        var up = head.worldUp.projectOnPlane(normal)
        if (up.length() < 0.2f) up = head.up.projectOnPlane(normal)
        up = up.normalized()
        return ShapeFrame(
            center = center,
            right = (up cross normal).normalized(),
            up = up,
            normal = normal,
            width = width,
            height = width / ShapeOutlines.aspect(kind),
            tiltDeg = 0f,
            kind = kind,
        )
    }

    private fun facing(basis: ViewBasis, uv: Uv, depth: Float, width: Float, head: HeadPose) =
        faceAt(basis.unproject(uv.u, uv.v, depth), width, head)

    private fun headUvCenter() = Uv(headU, headV)

    private fun headWidth() = CardOptics.widthAt(headDepth, headFocal)

    private fun pinchUv(h: Hand, basis: ViewBasis): Uv? =
        pinch.getValue(h).point?.let { basis.project(it) }?.let { Uv(it.first, it.second) }

    /** Pinch point inside the card's projected bounding box grown by [margin]. */
    private fun hitCard(frame: ShapeFrame, basis: ViewBasis, p: Uv, margin: Float): Boolean {
        var minU = Float.MAX_VALUE
        var maxU = -Float.MAX_VALUE
        var minV = Float.MAX_VALUE
        var maxV = -Float.MAX_VALUE
        for (pt in frame.outline()) {
            val q = basis.project(pt) ?: return false
            minU = minOf(minU, q.first); maxU = maxOf(maxU, q.first)
            minV = minOf(minV, q.second); maxV = maxOf(maxV, q.second)
        }
        return p.u >= minU - margin && p.u <= maxU + margin && p.v >= minV - margin && p.v <= maxV + margin
    }

    private fun hitHandle(frame: ShapeFrame, basis: ViewBasis, p: Uv): Boolean {
        val q = basis.project(geometry(frame).handle) ?: return false
        return hypot(p.u - q.first, p.v - q.second) <= config.handleRadiusUv
    }

    private data class Geometry(val handle: Vec3, val cableTop: Vec3, val button: Vec3)

    private fun geometry(frame: ShapeFrame): Geometry {
        val hw = frame.width / 2f
        val hh = frame.height / 2f
        val o = config.handleOffset
        val handle = frame.center + frame.right * (hw + o) + frame.up * (hh + o)
        // Cable leaves the outline at its lowest crossing of the vertical centreline (bottom edge
        // for rects, the point for hearts, the trunk for trees, the lower notch for stars).
        val path = ShapeOutlines.path(frame.kind, frame.width, frame.height)
        var bottom = -hh
        var found = false
        for (i in path.indices) {
            val (x0, y0) = path[i]
            val (x1, y1) = path[(i + 1) % path.size]
            if ((x0 <= 0f && x1 >= 0f) || (x0 >= 0f && x1 <= 0f)) {
                val y = if (abs(x1 - x0) < 1e-7f) minOf(y0, y1) else y0 + (y1 - y0) * (-x0) / (x1 - x0)
                if (!found || y < bottom) bottom = y
                found = true
            }
        }
        val cableTop = frame.center + frame.up * bottom
        val button = frame.center + frame.up * (-hh - config.shutter.cableLength)
        return Geometry(handle, cableTop, button)
    }

    private data class Uv(val u: Float, val v: Float)
}
