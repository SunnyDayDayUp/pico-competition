package gesturecamera.recognition.hand

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.ViewBasis
import gesturecamera.recognition.rect.RectRecognizerConfig
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.sin
import kotlin.math.sqrt

/** A point (or vector) in normalised image coordinates of a [ViewBasis] (u = x/z, v = y/z). */
data class P2(val u: Float, val v: Float) {
    operator fun plus(o: P2) = P2(u + o.u, v + o.v)

    operator fun minus(o: P2) = P2(u - o.u, v - o.v)

    operator fun times(s: Float) = P2(u * s, v * s)

    operator fun div(s: Float) = P2(u / s, v / s)

    infix fun dot(o: P2) = u * o.u + v * o.v

    /** z of the 2D cross product. */
    infix fun cross(o: P2) = u * o.v - v * o.u

    fun length() = hypot(u, v)

    fun normalized(): P2 {
        val l = length()
        return if (l < 1e-9f) ZERO else this / l
    }

    companion object {
        val ZERO = P2(0f, 0f)

        fun mean(pts: List<P2>): P2 {
            var u = 0f
            var v = 0f
            for (p in pts) {
                u += p.u
                v += p.v
            }
            return P2(u / pts.size, v / pts.size)
        }
    }
}

/** Joint indices in MediaPipe order ([HandJoints.toMediaPipeOrder]). */
object J {
    const val WRIST = 0
    const val THUMB_CMC = 1
    const val THUMB_MCP = 2
    const val THUMB_IP = 3
    const val THUMB_TIP = 4
    const val INDEX_MCP = 5
    const val INDEX_PIP = 6
    const val INDEX_DIP = 7
    const val INDEX_TIP = 8
    const val MIDDLE_MCP = 9
    const val MIDDLE_PIP = 10
    const val MIDDLE_DIP = 11
    const val MIDDLE_TIP = 12
    const val RING_MCP = 13
    const val RING_TIP = 16
    const val LITTLE_MCP = 17
    const val LITTLE_TIP = 20

    val PALM = listOf(WRIST, INDEX_MCP, MIDDLE_MCP, RING_MCP, LITTLE_MCP)
}

/**
 * One hand as the viewer sees it: every joint projected into the image plane, plus its depth.
 * Image positions are what the frame must match (they are also the accurate part of desktop
 * data); depth only decides how far away the frame plane is placed.
 */
class ImageHand private constructor(
    val joints: HandJoints,
    /** All 21 joints in MediaPipe order, image coordinates. */
    val pts: List<P2>,
    /** Per-joint depth along the view direction, meters. */
    val depths: List<Float>,
) {
    operator fun get(i: Int): P2 = pts[i]

    /** Depth of the palm (wrist + four knuckles), meters. */
    val depth: Float = J.PALM.map { depths[it] }.average().toFloat()

    /** Image position of the web between thumb and index. */
    val web: P2 get() = (pts[J.THUMB_MCP] + pts[J.INDEX_MCP]) / 2f

    /** Palm centre in the image. */
    val palm: P2 get() = P2.mean(J.PALM.map { pts[it] })

    companion object {
        fun of(view: ViewBasis, h: HandJoints): ImageHand? {
            val pts = ArrayList<P2>(21)
            val depths = ArrayList<Float>(21)
            for (p in h.toMediaPipeOrder()) {
                val (u, v, z) = view.project(p) ?: return null
                pts += P2(u, v)
                depths += z
            }
            return ImageHand(h, pts, depths)
        }
    }
}

/** A circle in the image plane. [rms] is the fit's RMS radial residual (image units). */
data class Circle(val center: P2, val radius: Float, val rms: Float)

/** Image-plane geometry shared by the recognizers. */
object ImageGeometry {
    /**
     * Least-squares (Kåsa) circle through [pts]; null when fewer than 3 points or degenerate
     * (nearly collinear points give a huge radius, which callers reject by size anyway).
     */
    fun fitCircle(pts: List<P2>): Circle? {
        if (pts.size < 3) return null
        val m = P2.mean(pts)
        // Solve [suu suv su; suv svv sv; su sv n] [a b c] = -[suz svz sz] with z = u² + v².
        var suu = 0.0
        var suv = 0.0
        var svv = 0.0
        var su = 0.0
        var sv = 0.0
        var suz = 0.0
        var svz = 0.0
        var sz = 0.0
        for (p in pts) {
            val u = (p.u - m.u).toDouble()
            val v = (p.v - m.v).toDouble()
            val z = u * u + v * v
            suu += u * u; suv += u * v; svv += v * v; su += u; sv += v
            suz += u * z; svz += v * z; sz += z
        }
        val n = pts.size.toDouble()
        val sol = solve3(
            arrayOf(doubleArrayOf(suu, suv, su), doubleArrayOf(suv, svv, sv), doubleArrayOf(su, sv, n)),
            doubleArrayOf(-suz, -svz, -sz),
        ) ?: return null
        val cu = -sol[0] / 2
        val cv = -sol[1] / 2
        val r2 = cu * cu + cv * cv - sol[2]
        if (r2 <= 0) return null
        val r = sqrt(r2)
        val center = P2((cu + m.u).toFloat(), (cv + m.v).toFloat())
        var err = 0.0
        for (p in pts) {
            val d = (p - center).length() - r
            err += d * d
        }
        return Circle(center, r.toFloat(), sqrt(err / n).toFloat())
    }

    private fun solve3(a: Array<DoubleArray>, b: DoubleArray): DoubleArray? {
        fun det(m: Array<DoubleArray>) =
            m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) -
                m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) +
                m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
        val d = det(a)
        if (abs(d) < 1e-18) return null
        return DoubleArray(3) { col ->
            val m = Array(3) { r -> DoubleArray(3) { c -> if (c == col) b[r] else a[r][c] } }
            det(m) / d
        }
    }

    /** Direction angle of [d] in degrees (counter-clockwise from image right). */
    fun angleDeg(d: P2): Float = Math.toDegrees(atan2(d.v, d.u).toDouble()).toFloat()

    /** Unsigned angle between two image vectors, degrees (0 when either is zero). */
    fun angleBetweenDeg(a: P2, b: P2): Float {
        val l = a.length() * b.length()
        if (l < 1e-12f) return 0f
        return Math.toDegrees(kotlin.math.acos(((a dot b) / l).coerceIn(-1f, 1f)).toDouble()).toFloat()
    }

    /** [deg] wrapped into (-180, 180]. */
    fun wrapDeg(deg: Float): Float {
        var a = deg % 360f
        if (a > 180f) a -= 360f
        if (a <= -180f) a += 360f
        return a
    }

    /**
     * Applies a [RectRecognizerConfig.TiltPolicy] to a single measured deviation from level
     * ([rawDeg], degrees): from level, tilt only beyond `tiltStartDeg`; once tilted (previous
     * frame had a non-zero tilt), return to level below `levelReturnDeg` (R-306).
     */
    fun applyTilt(policy: RectRecognizerConfig.TiltPolicy, rawDeg: Float, previous: ShapeFrame?): Float {
        if (!policy.allowTilt) return 0f
        val wasTilted = previous != null && previous.tiltDeg != 0f
        return if (wasTilted) {
            if (abs(rawDeg) < policy.levelReturnDeg) 0f else rawDeg
        } else {
            if (abs(rawDeg) >= policy.tiltStartDeg) rawDeg else 0f
        }
    }

    /**
     * Builds a frame defined in the image: centre [c], size [wImg] × [hImg] (image units) with its
     * "up" rotated [rotDeg] counter-clockwise from the view's level up, placed at [depth] on a
     * plane perpendicular to the view direction (so it projects to the exact shape, R-303).
     * [tiltDeg] is what is reported to the user (deviation from level; 0 when snapped).
     */
    fun frame(
        view: ViewBasis,
        c: P2,
        depth: Float,
        wImg: Float,
        hImg: Float,
        rotDeg: Float,
        kind: ShapeKind,
        tiltDeg: Float = rotDeg,
    ): ShapeFrame {
        val t = Math.toRadians(rotDeg.toDouble())
        val cs = cos(t).toFloat()
        val sn = sin(t).toFloat()
        return ShapeFrame(
            center = view.unproject(c.u, c.v, depth),
            right = view.right * cs + view.up * sn,
            up = view.right * -sn + view.up * cs,
            normal = view.forward * -1f,
            width = wImg * depth,
            height = hImg * depth,
            tiltDeg = tiltDeg,
            kind = kind,
        )
    }

    /** Picks the candidate closest to [previous]'s centre (in the image), else closest to the view centre. */
    fun <T> pickClosest(view: ViewBasis, candidates: List<Pair<T, P2>>, previous: ShapeFrame?): T? {
        if (candidates.isEmpty()) return null
        val ref = previous?.let { view.project(it.center) }?.let { P2(it.first, it.second) } ?: P2.ZERO
        return candidates.minByOrNull { (it.second - ref).length() }?.first
    }
}
