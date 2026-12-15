package com.example.gesturecamera.p9b56714c.pro

import com.example.gesturecamera.p9b56714c.GridOverlay
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.ShapeOutlines
import gesturecamera.recognition.Vec3
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt

class OverlayGeometryTest {
    private fun frame(kind: ShapeKind, w: Float, h: Float, rollDeg: Float = 0f): ShapeFrame {
        val a = Math.toRadians(rollDeg.toDouble())
        val right = Vec3(cos(a).toFloat(), sin(a).toFloat(), 0f)
        val up = Vec3(-sin(a).toFloat(), cos(a).toFloat(), 0f)
        return ShapeFrame(Vec3(0f, 0f, -0.5f), right, up, Vec3(0f, 0f, 1f), w, h, rollDeg, kind)
    }

    @Test
    fun thirdsOnARectangleSpanTheFrame() {
        val w = 0.3f
        val h = 0.2f
        val poly = ShapeOutlines.path(ShapeKind.RECT, w, h)
        val lines = OverlayGeometry.gridLines(GridOverlay.THIRDS, w, h).flatMap { OverlayGeometry.clip(it, poly) }
        assertEquals(4, lines.size)
        val vertical = lines.filter { it.x0 == it.x1 }
        val horizontal = lines.filter { it.y0 == it.y1 }
        assertEquals(2, vertical.size)
        assertEquals(2, horizontal.size)
        vertical.forEach { assertEquals(h, it.length, 1e-4f) }
        horizontal.forEach { assertEquals(w, it.length, 1e-4f) }
        assertEquals(listOf(-w / 6f, w / 6f), vertical.map { it.x0 }.sorted())
    }

    @Test
    fun thirdsAreClippedToACircle() {
        val d = 0.3f
        val poly = ShapeOutlines.path(ShapeKind.CIRCLE, d, d)
        val lines = OverlayGeometry.gridLines(GridOverlay.THIRDS, d, d).flatMap { OverlayGeometry.clip(it, poly) }
        assertEquals(4, lines.size)
        // Chord at distance r/3 from the centre: 2·sqrt(r² − (r/3)²).
        val r = d / 2f
        val chord = 2f * sqrt(r * r - (r / 3f) * (r / 3f))
        lines.forEach { assertEquals(chord, it.length, 0.004f) }
    }

    @Test
    fun clipSplitsAcrossConcaveShapes() {
        // A horizontal line through the heart's top lobes leaves the shape at the notch.
        val w = 0.3f
        val h = w / ShapeOutlines.aspect(ShapeKind.HEART)
        val poly = ShapeOutlines.path(ShapeKind.HEART, w, h)
        val top = OverlayGeometry.clip(Segment(-w, h * 0.45f, w, h * 0.45f), poly)
        assertEquals(2, top.size)
        top.forEach { s -> assertTrue(OverlayGeometry.inside((s.x0 + s.x1) / 2f, (s.y0 + s.y1) / 2f, poly)) }
    }

    @Test
    fun centreCrossIsSmall() {
        val lines = OverlayGeometry.gridLines(GridOverlay.CENTER, 0.3f, 0.2f)
        assertEquals(2, lines.size)
        lines.forEach { assertEquals(2 * OverlayGeometry.CROSS_ARM * 0.2f, it.length, 1e-5f) }
        assertTrue(OverlayGeometry.gridLines(GridOverlay.NONE, 0.3f, 0.2f).isEmpty())
    }

    @Test
    fun rollOfATiltedFrame() {
        assertEquals(0f, OverlayGeometry.rollDeg(frame(ShapeKind.RECT, 0.3f, 0.2f), Vec3.UP)!!, 1e-3f)
        assertEquals(10f, OverlayGeometry.rollDeg(frame(ShapeKind.RECT, 0.3f, 0.2f, 10f), Vec3.UP)!!, 1e-3f)
        assertEquals(-25f, OverlayGeometry.rollDeg(frame(ShapeKind.RECT, 0.3f, 0.2f, -25f), Vec3.UP)!!, 1e-3f)
        assertTrue(OverlayGeometry.isLevel(0.5f))
        assertTrue(!OverlayGeometry.isLevel(2f))
        assertTrue(!OverlayGeometry.isLevel(null))
    }

    @Test
    fun rollUndefinedWhenLookingStraightDown() {
        val f = ShapeFrame(Vec3(0f, -0.5f, 0f), Vec3(1f, 0f, 0f), Vec3(0f, 0f, -1f), Vec3(0f, 1f, 0f), 0.3f, 0.2f)
        assertNull(OverlayGeometry.rollDeg(f, Vec3.UP))
    }

    @Test
    fun levelLineStaysHorizontalInTheWorld() {
        val f = frame(ShapeKind.RECT, 0.3f, 0.2f, 20f)
        val up = OverlayGeometry.gravityUpLocal(f, Vec3.UP)
        assertNotNull(up)
        val (horizon, ticks) = OverlayGeometry.levelLines(f.width, f.height, up!!)
        // Local direction → world: x·right + y·up must have no vertical component.
        val dx = horizon.x1 - horizon.x0
        val dy = horizon.y1 - horizon.y0
        val world = f.right * dx + f.up * dy
        assertEquals(0f, world.y, 1e-5f)
        // Ticks are fixed to the frame's horizontal.
        ticks.forEach { assertEquals(it.y0, it.y1, 0f) }
        // Level frame: horizon and ticks are collinear.
        val lv = OverlayGeometry.levelLines(0.3f, 0.2f, 0f to 1f).first
        assertEquals(0f, lv.y0, 1e-6f)
        assertEquals(0f, lv.y1, 1e-6f)
    }
}
