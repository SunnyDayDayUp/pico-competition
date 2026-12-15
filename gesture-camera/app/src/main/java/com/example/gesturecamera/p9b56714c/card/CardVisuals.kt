package com.example.gesturecamera.p9b56714c.card

import com.example.gesturecamera.p9b56714c.content.quatFromBasis
import com.example.gesturecamera.p9b56714c.content.toVector3
import com.example.gesturecamera.p9b56714c.pro.ThinLines
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelComponent
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Vector3
import gesturecamera.core.card.CardGrab
import gesturecamera.core.card.CardOutput
import gesturecamera.core.card.Hand
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.Vec3
import kotlin.math.sin

/**
 * The card's 3D furniture around its outline (项目构想.md 3.4 "卡片模式的元素", desktop-sim
 * `drawCard`): the drag handle at the top-right corner (rounded square with grip lines, amber while
 * grabbed), the shutter cable (white line with a dark outline so it reads on bright and dark
 * backgrounds) ending in the round button — hanging below the card with a slight sway, or drawn
 * to the hand that holds it — and the pinch points (white dot, amber while pinched). The button
 * is a dark rim with a white plunger (flattened spheres, visible from any side once it is in the
 * hand); the plunger sinks along the button axis as the thumb presses and turns amber when
 * pressed. The outline itself is a FrameOutline.
 *
 * Sizes are physical (meters) and come from CardOutput / CardConfig, so what is drawn is what the
 * controller hit-tests. [root] follows the card (its local XY = the card plane, +Z towards the
 * viewer); 2D attachments can be parented to it with [attach]. Add [root] and [pinchRoot] as direct
 * children of the scene entity `space`; call [release] on dispose.
 */
class CardVisuals {
    val root = Entity()

    /** Parent of the pinch dots (world-positioned, not card-relative). */
    val pinchRoot = Entity()

    // Global resources (entities ref-count ModelComponent resources; see FrameOutline), closed in [release].
    private val unitBox = MeshResource.createBox(Vector3(1f, 1f, 1f), 0f).apply { toGlobal() }
    private val handlePlate = MeshResource.createPlane(1f, 1f, 0.22f).apply { toGlobal() }
    private val dot = MeshResource.createSphere(0.5f).apply { toGlobal() }

    private val lineMaterial = unlit(Color4(1f, 1f, 1f, 0.75f))
    private val amber = unlit(Color4.fromLinearHex("FFB000FF"))
    private val darkMaterial = unlit(Color4(0.05f, 0.05f, 0.05f, 0.55f))
    private val amberDarkMaterial = unlit(Color4(0.55f, 0.35f, 0f, 0.55f))
    private val dotMaterial = unlit(Color4(1f, 1f, 1f, 0.8f))

    private val lines = ThinLines(root, unitBox, 16)

    private val cableMaterial = unlit(Color4(1f, 1f, 1f, 0.95f))
    private val cableOutline = unlit(Color4(0.06f, 0.06f, 0.06f, 0.8f))
    private val rimMaterial = unlit(Color4(0.08f, 0.08f, 0.08f, 0.92f))
    private val plungerMaterial = unlit(Color4(0.97f, 0.97f, 0.97f, 1f))

    private val handle = model(handlePlate, darkMaterial).also { root.addChild(it) }
    /** Button pose (card-local): +Z is the button axis (face direction). */
    private val buttonRoot = Entity().also { root.addChild(it) }
    private val buttonRim = model(dot, rimMaterial).also { buttonRoot.addChild(it) }
    private val buttonFace = model(dot, plungerMaterial).also { buttonRoot.addChild(it) }
    private val pinchDots = Hand.values().associateWith { model(dot, dotMaterial).also { e -> e.enabled = false; pinchRoot.addChild(e) } }

    private val current = HashMap<Entity, UnlitMaterial>()
    private val dotShown = HashMap<Hand, Boolean>()
    private var rootShown = true

    init {
        current[handle] = darkMaterial
        current[buttonRim] = rimMaterial
        current[buttonFace] = plungerMaterial
        pinchDots.values.forEach { current[it] = dotMaterial }
    }

    /** Parents a 2D attachment entity to the card (its local position is set by the caller). */
    fun attach(e: Entity) {
        root.addChild(e)
    }

    fun hide() {
        if (rootShown) {
            root.enabled = false
            rootShown = false
        }
        for (h in Hand.values()) setDot(h, false)
    }

    /** Places everything for [out] (world space) under [space]. [nowMillis] drives the cable sway. */
    fun show(out: CardOutput, space: Entity, nowMillis: Long) {
        if (!rootShown) {
            root.enabled = true
            rootShown = true
        }
        val f = out.frame
        root.components.get<TransformComponent>()?.apply {
            setPosition(space.convertPositionFrom(f.center.toVector3(), null))
            setQuaternion(space.convertRotationFrom(quatFromBasis(f.right, f.up, f.normal), null))
        }

        // Handle: plate + three grip lines.
        val grabbed = out.grab != CardGrab.NONE
        val (hx, hy) = local(f, out.handle)
        val hs = HANDLE_SIZE
        place(handle, hx, hy, 0f, hs, hs)
        setMaterial(handle, if (grabbed) amberDarkMaterial else darkMaterial)
        val gripMaterial = if (grabbed) amber else lineMaterial
        lines.begin()
        for (d in floatArrayOf(-0.25f, 0f, 0.25f)) {
            lines.line(hx - hs * 0.28f, hy + d * hs, hx + hs * 0.28f, hy + d * hs, LINE, 0.0005f, gripMaterial)
        }

        // Cable: quadratic curve from where it leaves the outline to the button (card-local 3D).
        val top = local3(f, out.cableTop)
        val btn = local3(f, out.button)
        val held = out.buttonHeldBy != null
        val r = out.buttonRadius * if (held) HELD_SCALE else 1f
        val axis = localDir(f, out.buttonNormal)
        // Hanging: the cable meets the top of the button; held: the back of the button.
        val end = if (held) btn - axis * (r * 0.4f) else btn + Vec3(0f, r * 0.9f, 0f)
        val sway = if (held) 0f else sin(nowMillis / 600.0).toFloat() * SWAY
        val span = (end - top).length()
        val ctrl = (top + end) / 2f + Vec3(sway, -maxOf(0.003f, if (held) span * 0.25f else 0f), 0f)
        var prev = top
        for (i in 1..CABLE_SEGMENTS) {
            val t = i.toFloat() / CABLE_SEGMENTS
            val q = top * ((1 - t) * (1 - t)) + ctrl * (2 * (1 - t) * t) + end * (t * t)
            lines.line3(prev + OUTLINE_BACK, q + OUTLINE_BACK, CABLE_OUTLINE, cableOutline)
            lines.line3(prev, q, CABLE, cableMaterial)
            prev = q
        }
        lines.end()

        // Button: dark rim, white plunger in front of it that sinks along the axis while pressed.
        buttonRoot.components.get<TransformComponent>()?.apply {
            setPosition(btn.toVector3())
            setQuaternion(quatFromBasis(perpendicular(axis), axis cross perpendicular(axis), axis))
        }
        val sink = out.pressProgress.coerceIn(0f, 1f)
        placeScaled(buttonRim, 0f, 0f, 0f, r * 2.3f, r * 2.3f, r * 0.7f)
        placeScaled(buttonFace, 0f, 0f, r * 0.45f * (1f - 0.85f * sink), r * 1.5f, r * 1.5f, r * 0.8f)
        setMaterial(buttonFace, if (out.pressed) amber else plungerMaterial)

        // Pinch points.
        for (h in Hand.values()) {
            val p = out.pinches[h]
            val e = pinchDots.getValue(h)
            if (p == null) {
                setDot(h, false)
                continue
            }
            e.components.get<TransformComponent>()?.apply {
                setPosition(space.convertPositionFrom(p.point.toVector3(), null))
                setScaleVector(Vector3(if (p.pinched) 0.012f else 0.008f))
            }
            setMaterial(e, if (p.pinched) amber else dotMaterial)
            setDot(h, true)
        }
    }

    /** Drops the persistence of the shared resources; call when the scene is disposed. */
    fun release() {
        unitBox.close()
        handlePlate.close()
        dot.close()
        listOf(
            lineMaterial, amber, darkMaterial, amberDarkMaterial, dotMaterial,
            cableMaterial, cableOutline, rimMaterial, plungerMaterial,
        ).forEach { it.close() }
    }

    private fun setDot(h: Hand, v: Boolean) {
        if (dotShown[h] == v) return
        pinchDots.getValue(h).enabled = v
        dotShown[h] = v
    }

    private fun setMaterial(e: Entity, m: UnlitMaterial) {
        if (current[e] === m) return
        val mesh = when (e) {
            handle -> handlePlate
            else -> dot
        }
        e.components.set(ModelComponent(mesh, m))
        current[e] = m
    }

    private fun place(e: Entity, x: Float, y: Float, z: Float, sx: Float, sy: Float) {
        e.components.get<TransformComponent>()?.apply {
            setPosition(Vector3(x, y, z))
            setScaleVector(Vector3(sx, sy, 1f))
        }
    }

    private fun placeScaled(e: Entity, x: Float, y: Float, z: Float, sx: Float, sy: Float, sz: Float) {
        e.components.get<TransformComponent>()?.apply {
            setPosition(Vector3(x, y, z))
            setScaleVector(Vector3(sx, sy, sz))
        }
    }

    private companion object {
        const val LINE = 0.0015f
        /** Cable thickness and its dark outline (drawn just behind it, towards the card). */
        const val CABLE = 0.0026f
        const val CABLE_OUTLINE = 0.0048f
        val OUTLINE_BACK = Vec3(0f, 0f, -0.0012f)
        /** A held button is drawn smaller (it sits beside a finger). */
        const val HELD_SCALE = 0.7f
        const val HANDLE_SIZE = 0.02f
        const val CABLE_SEGMENTS = 10
        const val SWAY = 0.004f

        fun unlit(c: Color4) =
            UnlitMaterial.create().apply {
                setBaseColor(c)
                toGlobal()
            }

        fun model(mesh: MeshResource, m: UnlitMaterial) = Entity().apply { components.set(ModelComponent(mesh, m)) }

        /** World point → card-local 3D coordinates (x right, y up, z towards the viewer). */
        fun local3(f: ShapeFrame, p: Vec3): Vec3 {
            val d = p - f.center
            return Vec3(d dot f.right, d dot f.up, d dot f.normal)
        }

        /** World direction → card-local unit direction. */
        fun localDir(f: ShapeFrame, v: Vec3): Vec3 = Vec3(v dot f.right, v dot f.up, v dot f.normal).normalized().let {
            if (it == Vec3.ZERO) Vec3(0f, 0f, 1f) else it
        }

        /** Any unit vector perpendicular to [n]. */
        fun perpendicular(n: Vec3): Vec3 {
            val a = if (kotlin.math.abs(n.y) < 0.9f) Vec3(0f, 1f, 0f) else Vec3(1f, 0f, 0f)
            return (a cross n).normalized()
        }

        /** World point → card-plane coordinates (x along right, y along up). */
        fun local(f: ShapeFrame, p: Vec3): Pair<Float, Float> {
            val d = p - f.center
            return (d dot f.right) to (d dot f.up)
        }
    }
}
