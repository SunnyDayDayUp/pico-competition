package com.example.gesturecamera.p9b56714c.pro

import com.example.gesturecamera.p9b56714c.GridOverlay
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.Vec3
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.hypot

/** A line segment in a frame's local plane (x right, y up, meters, origin at the frame centre). */
data class Segment(val x0: Float, val y0: Float, val x1: Float, val y1: Float) {
    val length: Float get() = hypot(x1 - x0, y1 - y0)
}

/**
 * Pure geometry of the composition aids drawn inside a frame (grid, level indicator). Lines are
 * clipped to the frame's outline polygon (ShapeOutlines.path), so they stay inside circles,
 * hearts, stars… as well as rectangles.
 */
object OverlayGeometry {
    /** Centre cross arm length as a fraction of the frame's smaller side. */
    const val CROSS_ARM = 0.08f

    /** Level line half length as a fraction of the frame's smaller side. */
    const val LEVEL_HALF = 0.32f

    /** Fixed level reference ticks: gap after the level line and tick length, fractions of the smaller side. */
    const val LEVEL_TICK_GAP = 0.03f
    const val LEVEL_TICK = 0.08f

    /** Grid lines for a [w] × [h] frame, unclipped. */
    fun gridLines(grid: GridOverlay, w: Float, h: Float): List<Segment> {
        val hw = w / 2f
        val hh = h / 2f
        return when (grid) {
            GridOverlay.NONE -> emptyList()
            GridOverlay.THIRDS ->
                listOf(
                    Segment(-w / 6f, -hh, -w / 6f, hh),
                    Segment(w / 6f, -hh, w / 6f, hh),
                    Segment(-hw, -h / 6f, hw, -h / 6f),
                    Segment(-hw, h / 6f, hw, h / 6f),
                )
            GridOverlay.CENTER -> {
                val a = CROSS_ARM * minOf(w, h)
                listOf(Segment(-a, 0f, a, 0f), Segment(0f, -a, 0f, a))
            }
        }
    }

    /**
     * Gravity's "up" in the frame's local plane as a unit (x, y), or null when the frame faces
     * (almost) straight up or down and the horizon is undefined there.
     */
    fun gravityUpLocal(frame: ShapeFrame, worldUp: Vec3): Pair<Float, Float>? {
        val g = worldUp.projectOnPlane(frame.normal)
        if (g.length() < 0.2f) return null
        val x = g dot frame.right
        val y = g dot frame.up
        val n = hypot(x, y)
        return if (n < 1e-6f) null else (x / n) to (y / n)
    }

    /**
     * Roll of the frame relative to the horizon, degrees: 0 = level; positive when the frame is
     * turned counter-clockwise (as seen by the viewer), i.e. the photo's horizon would slope down
     * to the right. Null when undefined (see [gravityUpLocal]).
     */
    fun rollDeg(frame: ShapeFrame, worldUp: Vec3): Float? {
        val (x, y) = gravityUpLocal(frame, worldUp) ?: return null
        return Math.toDegrees(atan2(x.toDouble(), y.toDouble())).toFloat()
    }

    /**
     * Level indicator: a horizon line through the centre (perpendicular to gravity in the frame
     * plane) and two short fixed ticks along the frame's own horizontal just outside it. When the
     * frame is level, line and ticks form one straight line. Returns (horizon, ticks), unclipped.
     */
    fun levelLines(w: Float, h: Float, gravityUp: Pair<Float, Float>): Pair<Segment, List<Segment>> {
        val s = minOf(w, h)
        val half = LEVEL_HALF * s
        // Horizon direction = gravity-up rotated by −90°.
        val dx = gravityUp.second
        val dy = -gravityUp.first
        val horizon = Segment(-dx * half, -dy * half, dx * half, dy * half)
        val t0 = half + LEVEL_TICK_GAP * s
        val t1 = t0 + LEVEL_TICK * s
        return horizon to listOf(Segment(-t1, 0f, -t0, 0f), Segment(t0, 0f, t1, 0f))
    }

    fun isLevel(rollDeg: Float?, toleranceDeg: Float = 1f): Boolean = rollDeg != null && abs(rollDeg) <= toleranceDeg

    /** Parts of [s] inside the closed polygon [poly] (even–odd rule). */
    fun clip(s: Segment, poly: List<Pair<Float, Float>>): List<Segment> {
        if (poly.size < 3) return emptyList()
        val dx = s.x1 - s.x0
        val dy = s.y1 - s.y0
        val ts = mutableListOf(0f, 1f)
        for (i in poly.indices) {
            val (ax, ay) = poly[i]
            val (bx, by) = poly[(i + 1) % poly.size]
            val ex = bx - ax
            val ey = by - ay
            val den = dx * ey - dy * ex
            if (abs(den) < 1e-12f) continue
            val t = ((ax - s.x0) * ey - (ay - s.y0) * ex) / den
            val u = ((ax - s.x0) * dy - (ay - s.y0) * dx) / den
            if (t > 0f && t < 1f && u >= 0f && u <= 1f) ts += t
        }
        ts.sort()
        val out = mutableListOf<Segment>()
        for (k in 0 until ts.size - 1) {
            val a = ts[k]
            val b = ts[k + 1]
            if (b - a < 1e-5f) continue
            val m = (a + b) / 2f
            if (inside(s.x0 + dx * m, s.y0 + dy * m, poly)) {
                out += Segment(s.x0 + dx * a, s.y0 + dy * a, s.x0 + dx * b, s.y0 + dy * b)
            }
        }
        return merge(out)
    }

    /** Even–odd point-in-polygon test. */
    fun inside(x: Float, y: Float, poly: List<Pair<Float, Float>>): Boolean {
        var c = false
        var j = poly.size - 1
        for (i in poly.indices) {
            val (xi, yi) = poly[i]
            val (xj, yj) = poly[j]
            if ((yi > y) != (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c
            j = i
        }
        return c
    }

    /** Joins consecutive collinear pieces that touch (split only by a vertex on the line). */
    private fun merge(parts: List<Segment>): List<Segment> {
        if (parts.size < 2) return parts
        val out = mutableListOf(parts[0])
        for (p in parts.drop(1)) {
            val last = out.last()
            if (abs(last.x1 - p.x0) < 1e-6f && abs(last.y1 - p.y0) < 1e-6f) out[out.size - 1] = Segment(last.x0, last.y0, p.x1, p.y1)
            else out += p
        }
        return out
    }
}
