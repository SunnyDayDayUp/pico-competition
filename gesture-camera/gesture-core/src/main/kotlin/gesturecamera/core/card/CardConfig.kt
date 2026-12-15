package gesturecamera.core.card

import gesturecamera.recognition.ShapeKind

/**
 * How the card is anchored (项目构想.md 3.1 "模式二：卡片模式").
 */
enum class CardAnchor {
    /**
     * (a) 跟着头走: the card stays fixed in the field of view; its focal length maps directly to
     * the field of view (card width in image-plane units = 36 / f).
     */
    HEAD,

    /**
     * (b) 摆在世界里: the card has a fixed pose and physical size in the world; the displayed
     * equivalent focal length changes as the viewer moves.
     */
    WORLD,
}

/** Shapes offered in card mode, in UI order (项目构想.md 3.1: 8 shapes, all vector outlines). */
val CARD_SHAPES: List<ShapeKind> = listOf(
    ShapeKind.RECT,
    ShapeKind.SQUARE,
    ShapeKind.ROUNDED_RECT,
    ShapeKind.CIRCLE,
    ShapeKind.HEART,
    ShapeKind.STAR,
    ShapeKind.HEXAGON,
    ShapeKind.TREE,
)

/** Focal presets shown in the UI (phase 1: 24–70 mm only, docs R-105). */
val CARD_FOCAL_PRESETS_MM: List<Float> = listOf(24f, 35f, 50f, 70f)

/**
 * Pinch (thumb tip ↔ index tip) detection. Distances are meters.
 *
 * The distance used is `sqrt(lateral² + (depthWeight · Δdepth)²)`, where `lateral` is the
 * separation in the viewer's image plane scaled back to meters at the hands' depth and `Δdepth`
 * the difference in depth along the view direction. With [depthWeight] = 1 this is the plain 3D
 * distance (PICO hand tracking). Depth from a single webcam is noisy, so the desktop simulator
 * lowers the weight; the image-space separation then dominates.
 */
data class PinchConfig(
    /** Pinch starts when the distance drops below this (fingertip landmarks touch at ≈1–1.5 cm). */
    val enterDistance: Float = 0.02f,
    /** Pinch ends when the distance exceeds this (hysteresis, so it does not flicker). */
    val exitDistance: Float = 0.035f,
    /** Weight of the depth difference, 0..1 (see class doc). */
    val depthWeight: Float = 1f,
    /** A tracking dropout shorter than this keeps the current pinch state and point. */
    val graceMillis: Long = 120L,
)

/**
 * The virtual shutter cable (项目构想.md 3.2 / 3.4): a short cable hangs below the card and ends
 * in a button. Two ways to fire it:
 *
 * 1. **Hold it** (the cable release, 2026-12-14 real-device feedback): a pinch that starts on the
 *    button grabs it ([hold]); the button then sits in that hand beside the index finger, and a
 *    thumb press onto the side of the index finger fires ([thumbPress]). Opening the hand drops it
 *    back under the card.
 * 2. **Poke the hanging button** (dwell): a thumb tip of a hand that is **not pinching** enters the
 *    button region in the image (button radius projected at its depth + [pressMarginUv]), between
 *    [pokeDepthFront] in front of and [pokeDepthBehind] behind the button, and stays for
 *    [holdMillis] → fires once. It re-arms only after every thumb has left the release region
 *    (radius + [releaseMarginUv]) for [rearmMillis] and at least [cooldownMillis] have passed.
 *    While the card is grabbed, for [lockoutAfterGrabMillis] after a grab / drop ends, and for
 *    [pinchReleaseLockoutMillis] after that hand's own pinch ended, the button cannot be poked.
 *
 * Poke depth basis (device-out/recordings/session-20261215-000704.txt replayed): deliberate thumb
 * pokes fired with the thumb 0–5 cm in front of the button; the accidental ones were a pinch on or
 * 8–14 cm in front of the button that then opened (users trying to *pinch* the button — now a
 * grab), with the thumb still 8–9 cm in front. The old ±25 cm depth window was sized for webcam
 * depth; the desktop simulator should pass a looser window (its depth is an estimate).
 */
data class CableShutterConfig(
    /** Cable length from the card's bottom edge to the button centre, meters. */
    val cableLength: Float = 0.06f,
    /** Button radius, meters (rendered as a round button seen end-on). */
    val buttonRadius: Float = 0.02f,
    /** Extra entry tolerance around the projected button, image-plane units (≈ 0.75 cm at 0.5 m). */
    val pressMarginUv: Float = 0.015f,
    /** Extra tolerance before the thumb counts as having left (hysteresis), image-plane units. */
    val releaseMarginUv: Float = 0.04f,
    /** How long the thumb must stay on the button before the shutter fires. */
    val holdMillis: Long = 120L,
    /** How long every thumb must stay off the button before it re-arms. */
    val rearmMillis: Long = 150L,
    /** Minimum time between two shots. */
    val cooldownMillis: Long = 600L,
    /** Poke: the thumb tip may be at most this far in front of the button (towards the eye), m. */
    val pokeDepthFront: Float = 0.05f,
    /** Poke: … and at most this far behind it, m. */
    val pokeDepthBehind: Float = 0.03f,
    /** After a drag / scale ends (or the held button is dropped) the button stays disabled this long. */
    val lockoutAfterGrabMillis: Long = 400L,
    /** A hand whose pinch ended this recently cannot poke (pinch-then-open is not a press). */
    val pinchReleaseLockoutMillis: Long = 400L,
    val hold: CableHoldConfig = CableHoldConfig(),
    val thumbPress: ThumbPressConfig = ThumbPressConfig(),
)

/**
 * Every tunable of card mode. Image-plane units ("uv") are tangents of the view angle
 * (u = x/z, v = y/z, see `ViewBasis`); 0.04 uv ≈ 2 cm at 0.5 m.
 *
 * **Focal ↔ size**: full-frame width 36 mm; horizontal FOV θ = 2·atan(36 / 2f). A head-locked card
 * at depth d is 36·d / f wide (width in uv = 36 / f). A world card's equivalent focal is
 * f = 36 / (2·tan(θ/2)) with θ the angle its width subtends at the eye now ([CardOptics]).
 *
 * **Focal range (phase 1)**: [minFocalMm]..[maxFocalMm] = 24–70 mm (designed 16–300, docs R-105).
 * - (a) HEAD: presets and two-hand scaling clamp the focal to the range.
 * - (b) WORLD: presets and two-hand scaling clamp the card's physical width so the focal *at the
 *   current viewpoint* stays within the range (width ∈ [36·D/70, 36·D/24], D = eye→card distance).
 *   Afterwards the viewer may walk closer / away and the displayed focal may leave the range; the
 *   output then reports `focalInRange = false` (the UI shows it) but the card is not resized.
 */
data class CardConfig(
    val minFocalMm: Float = 24f,
    val maxFocalMm: Float = 70f,
    /** 50 mm leaves room for the cable + button inside a typical webcam / headset view. */
    val defaultFocalMm: Float = 50f,
    val defaultShape: ShapeKind = ShapeKind.RECT,
    val defaultAnchor: CardAnchor = CardAnchor.HEAD,
    /** Default card distance from the eye, meters (≈ arm's length, 3.3 says hands are 20–70 cm). */
    val defaultDepth: Float = 0.5f,
    /** Default card centre in image-plane units; slightly above centre so the button stays in view. */
    val defaultCenterU: Float = 0f,
    val defaultCenterV: Float = 0.04f,
    val pinch: PinchConfig = PinchConfig(),
    /** A pinch starting within the card's image bounding box grown by this margin grabs it. */
    val grabMarginUv: Float = 0.04f,
    /**
     * While one hand drags, a second pinch within the bounding box grown by this margin starts a
     * two-hand scale (stretching hands sit at the card's edges, so the margin is wider).
     */
    val scaleMarginUv: Float = 0.12f,
    /** Drag handle: offset outward from the bounding box's top-right corner, meters. */
    val handleOffset: Float = 0.012f,
    /** A pinch within this image distance of the handle grabs the card, image-plane units. */
    val handleRadiusUv: Float = 0.045f,
    /** Two-hand scale: smallest start separation used as the ratio's denominator, image units. */
    val minScaleStartDistUv: Float = 0.05f,
    val shutter: CableShutterConfig = CableShutterConfig(),
) {
    init {
        require(minFocalMm in 16f..300f && maxFocalMm in minFocalMm..300f) { "focal range outside 16–300 mm" }
        require(pinch.exitDistance > pinch.enterDistance) { "pinch exit must be > enter (hysteresis)" }
    }

    fun clampFocal(mm: Float): Float = mm.coerceIn(minFocalMm, maxFocalMm)
}
