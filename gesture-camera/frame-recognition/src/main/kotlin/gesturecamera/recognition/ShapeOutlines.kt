package gesturecamera.recognition

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.sin

/**
 * Standard vector outlines of every [ShapeKind] (项目构想.md 3.1: "所有形状都存成矢量路径").
 *
 * [path] returns a closed polygon (last point ≠ first) in the shape's local plane, in meters,
 * centred on the origin, +x right and +y up, fitting a [width] × [height] box. Renderers (the PICO
 * app, the desktop simulator) and photo masks all use this one definition.
 */
object ShapeOutlines {
    fun path(kind: ShapeKind, width: Float, height: Float): List<Pair<Float, Float>> {
        val w = width / 2f
        val h = height / 2f
        return when (kind) {
            ShapeKind.RECT, ShapeKind.SQUARE -> listOf(-w to h, w to h, w to -h, -w to -h)
            ShapeKind.ROUNDED_RECT -> roundedRect(w, h, 0.12f * min(width, height))
            ShapeKind.CIRCLE -> ellipse(w, h, 72)
            ShapeKind.TRIANGLE -> listOf(0f to h, w to -h, -w to -h)
            ShapeKind.DIAMOND -> listOf(0f to h, w to 0f, 0f to -h, -w to 0f)
            ShapeKind.HEART -> fit(heart(), w, h)
            ShapeKind.STAR -> fit(star(), w, h)
            ShapeKind.HEXAGON -> fit((0 until 6).map { i -> regular(i, 6, 0.0) }, w, h)
            ShapeKind.TREE -> fit(TREE, w, h)
        }
    }

    /** Natural width / height of a shape, for recognizers and cards that keep shapes undistorted. */
    fun aspect(kind: ShapeKind): Float =
        when (kind) {
            ShapeKind.RECT, ShapeKind.ROUNDED_RECT -> 1.5f // full-frame 3:2
            ShapeKind.SQUARE, ShapeKind.CIRCLE, ShapeKind.DIAMOND -> 1f
            ShapeKind.TRIANGLE -> 1.1547f // equilateral: w / h = 2 / √3
            ShapeKind.HEART -> 1.1f
            ShapeKind.STAR -> 1.05f
            ShapeKind.HEXAGON -> 1.1547f
            ShapeKind.TREE -> 0.75f
        }

    private fun roundedRect(w: Float, h: Float, r: Float): List<Pair<Float, Float>> {
        val pts = mutableListOf<Pair<Float, Float>>()
        val corners = listOf((w - r) to (h - r), (-w + r) to (h - r), (-w + r) to (-h + r), (w - r) to (-h + r))
        for ((i, c) in corners.withIndex()) {
            for (k in 0..8) {
                val a = (i * 90 + k * 90 / 8) * PI / 180
                pts += (c.first + r * cos(a).toFloat()) to (c.second + r * sin(a).toFloat())
            }
        }
        return pts
    }

    private fun ellipse(w: Float, h: Float, n: Int) =
        (0 until n).map { i ->
            val a = 2 * PI * i / n
            (w * cos(a)).toFloat() to (h * sin(a)).toFloat()
        }

    /** Classic heart curve, point at the bottom. */
    private fun heart() =
        (0 until 96).map { i ->
            val t = 2 * PI * i / 96
            (16 * sin(t).pow(3)).toFloat() to
                (13 * cos(t) - 5 * cos(2 * t) - 2 * cos(3 * t) - cos(4 * t)).toFloat()
        }

    /** Five-pointed star, one point up. */
    private fun star() =
        (0 until 10).map { i ->
            val r = if (i % 2 == 0) 1.0 else 0.382
            val a = PI / 2 + PI * i / 5
            (r * cos(a)).toFloat() to (r * sin(a)).toFloat()
        }

    private fun regular(i: Int, n: Int, phase: Double): Pair<Float, Float> {
        val a = phase + 2 * PI * i / n
        return cos(a).toFloat() to sin(a).toFloat()
    }

    /** Christmas tree: three tiers and a trunk (any scale; [fit] normalises it). */
    private val TREE =
        listOf(
            0f to 10f, 3f to 6.5f, 1.8f to 6.5f, 5f to 2.5f, 3.2f to 2.5f, 6.5f to -2f,
            1f to -2f, 1f to -4f, -1f to -4f, -1f to -2f, -6.5f to -2f, -3.2f to 2.5f,
            -5f to 2.5f, -1.8f to 6.5f, -3f to 6.5f,
        )

    /** Scales and centres arbitrary points to exactly fill a (2w) × (2h) box. */
    private fun fit(pts: List<Pair<Float, Float>>, w: Float, h: Float): List<Pair<Float, Float>> {
        var minX = Float.MAX_VALUE
        var maxX = -Float.MAX_VALUE
        var minY = Float.MAX_VALUE
        var maxY = -Float.MAX_VALUE
        for ((x, y) in pts) {
            minX = min(minX, x); maxX = max(maxX, x); minY = min(minY, y); maxY = max(maxY, y)
        }
        val cx = (minX + maxX) / 2
        val cy = (minY + maxY) / 2
        val sx = 2 * w / (maxX - minX)
        val sy = 2 * h / (maxY - minY)
        return pts.map { (x, y) -> (x - cx) * sx to (y - cy) * sy }
    }
}
