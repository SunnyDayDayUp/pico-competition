package gesturecamera.recognition.hand

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.ShapeOutlines
import gesturecamera.recognition.Vec3
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/**
 * Physical size of the hand model used to keep frames free of hands ("the hands are the
 * viewfinder": the frame is the region *inside* the hands, R-339). Fingers are capsules along
 * their joint chains, the palm is a thick polygon through the wrist and the knuckles, and the
 * forearm is a short thick capsule continuing the hand axis beyond the wrist. Meters.
 */
data class HandClearanceConfig(
    /** Long-finger capsule radius (≈ half a finger width). */
    val fingerRadius: Float = 0.009f,
    /** Thumb capsule radius (the thumb is a little thicker). */
    val thumbRadius: Float = 0.010f,
    /** Thickness added around the palm polygon (wrist, thumb base, knuckles). */
    val palmRadius: Float = 0.010f,
    /** Forearm capsule from the wrist along wrist − middle knuckle; 0 disables it. */
    val forearmLength: Float = 0.15f,
    val forearmRadius: Float = 0.028f,
    /** Extra clearance on top of every radius (tracking noise). */
    val margin: Float = 0f,
    /**
     * Whether the middle, ring and little finger chains are obstacles. Loop gestures (OK, C,
     * two-hand C, heart, triangle) turn this off: their window is bounded by the thumb–index loop,
     * the other fingers are curled behind it, and their tracked joints there are occluded and
     * jump by several centimetres between frames (2026-12-14 triangle recording: the inscribed
     * triangle jumped 5.5–9.5 cm wide with the hands still), so the frame never held steady.
     * The palm, forearm, thumb and index stay. The camera-view clearance keeps all fingers.
     */
    val otherFingers: Boolean = true,
) {
    companion object {
        val DEFAULT = HandClearanceConfig()

        /** [DEFAULT] for loop gestures: thumb, index, palm and forearm only, see [otherFingers]. */
        val LOOP = HandClearanceConfig(otherFingers = false)
    }
}

/** Projects a world point to (u, v, depth) in normalised image coordinates; null when not in front. */
fun interface ImageProjector {
    fun project(p: Vec3): Triple<Float, Float, Float>?
}

/** A capsule in an image plane: segment [a]–[b] thickened by [r] (image units). */
data class Capsule2(val a: P2, val b: P2, val r: Float)

/** A convex polygon in an image plane thickened by [r]. */
data class ThickPolygon(val pts: List<P2>, val r: Float)

/** Everything a frame must stay clear of, in one image plane. */
class ImageObstacles(val capsules: List<Capsule2>, val polygons: List<ThickPolygon>) {
    val isEmpty: Boolean get() = capsules.isEmpty() && polygons.isEmpty()

    operator fun plus(o: ImageObstacles) = ImageObstacles(capsules + o.capsules, polygons + o.polygons)

    /**
     * Every radius grown by [delta] (image units; negative thins the model, never below 0). A
     * negative delta tolerates that much intrusion into a frame.
     */
    fun inflated(delta: Float): ImageObstacles =
        if (delta == 0f) this
        else ImageObstacles(
            capsules.map { it.copy(r = maxOf(0f, it.r + delta)) },
            polygons.map { it.copy(r = maxOf(0f, it.r + delta)) },
        )

    companion object {
        val NONE = ImageObstacles(emptyList(), emptyList())
    }
}

/**
 * Hand clearance: builds the hand model in an image plane ([obstacles]) and finds how much a
 * frame shape must shrink to stay clear of it ([maxScale]). Used both in the viewer's image
 * (recognizers) and in the camera image (photo crop), with the same model.
 */
object HandClearance {
    /** Capsule chains of one hand, world space, with radii (before projection). */
    private class Capsule3(val a: Vec3, val b: Vec3, val r: Float)

    private fun capsules3(h: HandJoints, cfg: HandClearanceConfig): Pair<List<Capsule3>, List<Vec3>> {
        val m = cfg.margin
        val out = ArrayList<Capsule3>(20)
        fun chain(pts: List<Vec3>, r: Float) {
            for (i in 1 until pts.size) out += Capsule3(pts[i - 1], pts[i], r + m)
        }
        chain(listOf(h.thumbMetacarpal, h.thumbProximal, h.thumbDistal, h.thumbTip), cfg.thumbRadius)
        chain(HandFeatures.chain(h, Finger.INDEX), cfg.fingerRadius)
        if (!HandFeatures.isComplete(h)) return out to emptyList() // legacy 6-joint hand: no palm data
        if (cfg.otherFingers) {
            for (f in listOf(Finger.MIDDLE, Finger.RING, Finger.LITTLE)) chain(HandFeatures.chain(h, f), cfg.fingerRadius)
        }
        if (cfg.forearmLength > 0f) {
            val dir = (h.wrist - h.middleProximal).normalized()
            if (dir != Vec3.ZERO) out += Capsule3(h.wrist, h.wrist + dir * cfg.forearmLength, cfg.forearmRadius + m)
        }
        val palm = listOf(h.wrist, h.thumbMetacarpal, h.thumbProximal, h.indexProximal, h.middleProximal, h.ringProximal, h.littleProximal)
        return out to palm
    }

    /** The hand model of [hands] projected by [proj]. Parts behind the projector are skipped. */
    fun obstacles(proj: ImageProjector, hands: List<HandJoints>, cfg: HandClearanceConfig = HandClearanceConfig.DEFAULT): ImageObstacles {
        val caps = ArrayList<Capsule2>()
        val polys = ArrayList<ThickPolygon>()
        for (h in hands) {
            val (c3, palm) = capsules3(h, cfg)
            for (c in c3) {
                val a = proj.project(c.a) ?: continue
                val b = proj.project(c.b) ?: continue
                // Radius at the nearer end (conservative for a slanted capsule).
                caps += Capsule2(P2(a.first, a.second), P2(b.first, b.second), c.r / min(a.third, b.third))
            }
            if (palm.isNotEmpty()) {
                val pp = palm.map { proj.project(it) ?: return@map null }
                if (pp.all { it != null }) {
                    val pts = pp.map { P2(it!!.first, it.second) }
                    val depth = pp.minOf { it!!.third }
                    polys += ThickPolygon(convexHull(pts), (cfg.palmRadius + cfg.margin) / depth)
                }
            }
        }
        return ImageObstacles(caps, polys)
    }

    // --- shape outlines in an image plane ------------------------------------------------------

    /**
     * Outline of [kind] in the image: bounding box [w] × [h] centred on [c], its "up" rotated
     * [rotDeg] counter-clockwise from image up (same convention as [ImageGeometry.frame]).
     */
    fun outline(kind: ShapeKind, c: P2, w: Float, h: Float, rotDeg: Float): List<P2> {
        val t = Math.toRadians(rotDeg.toDouble())
        val cs = cos(t).toFloat()
        val sn = sin(t).toFloat()
        return ShapeOutlines.path(kind, w, h).map { (x, y) -> P2(c.u + x * cs - y * sn, c.v + x * sn + y * cs) }
    }

    /**
     * Largest scale s ≤ [sMax] of the [kind] outline (box [w] × [h] centred on [c], rotated
     * [rotDeg]) shrunk about [pivot] that is clear of [obstacles]. [pivot] must lie inside the
     * outline. 0 when even a tiny shape around the pivot touches a hand.
     */
    fun maxScaleAbout(
        kind: ShapeKind, c: P2, w: Float, h: Float, rotDeg: Float, pivot: P2, obstacles: ImageObstacles, sMax: Float = 1f,
        container: List<P2>? = null,
    ): Float = maxScale(obstacles, sMax, container = container) { s -> outline(kind, pivot + (c - pivot) * s, w * s, h * s, rotDeg) }

    /**
     * The closed loop the two hands of a heart or triangle enclose, in the image: one hand's thumb
     * tip → thumb joints → web → index joints → index tip, then the other hand back from its index
     * tip to its thumb tip. Used as a container so the shape cannot slip out of the loop (e.g. a
     * heart sitting *above* the touching index tips with them nestled in its notch).
     */
    fun loop(a: ImageHand, b: ImageHand): List<P2> {
        val one = listOf(J.THUMB_TIP, J.THUMB_IP, J.THUMB_MCP, J.INDEX_MCP, J.INDEX_PIP, J.INDEX_DIP, J.INDEX_TIP)
        return one.map { a[it] } + one.reversed().map { b[it] }
    }

    /**
     * The largest circle inside the fitted circle ([c], [radius]) that is clear of [obstacles]: the
     * centre may move away from the hands (e.g. off the thumb web of an OK ring) but the circle never
     * leaves the fitted circle, so it cannot slip out through the open side of a C. Grid search,
     * then pattern-search refinement; returns the circle (centre, radius ≤ [radius]).
     */
    fun largestCircle(c: P2, radius: Float, obstacles: ImageObstacles): Circle {
        fun value(p: P2) = min(distance(p, obstacles), radius - (p - c).length())
        var best = c
        var bestV = value(c)
        val n = 6
        val reach = 0.6f * radius
        for (i in -n..n) for (j in -n..n) {
            val p = c + P2(i.toFloat(), j.toFloat()) * (reach / n)
            if ((p - c).length() > reach) continue
            val v = value(p)
            if (v > bestV + 1e-6f) {
                best = p
                bestV = v
            }
        }
        var step = reach / n / 2f
        repeat(8) {
            var moved = true
            while (moved) {
                moved = false
                for (d in DIRS) {
                    val p = best + d * step
                    val v = value(p)
                    if (v > bestV + 1e-6f) {
                        best = p
                        bestV = v
                        moved = true
                    }
                }
            }
            step /= 2f
        }
        return Circle(best, max(0f, bestV), 0f)
    }

    private val DIRS = listOf(P2(1f, 0f), P2(-1f, 0f), P2(0f, 1f), P2(0f, -1f), P2(0.7071f, 0.7071f), P2(-0.7071f, 0.7071f), P2(0.7071f, -0.7071f), P2(-0.7071f, -0.7071f))

    /** Result of [bestAlong]: the shape centred on `c + dir · offset`, scaled by [scale]. */
    data class Placement(val offset: Float, val scale: Float)

    /**
     * Slides the [kind] outline (box [w] × [h], rotated [rotDeg]) along [dir] from [c] by an offset
     * in [t0]..[t1] (image units) and shrinks it about its own centre, keeping the placement with
     * the largest clear scale: the near-maximal shape of a fixed orientation and aspect inside a
     * hand loop (heart, triangle; pass the loop as [container]). Coarse scan, then a local refinement.
     */
    fun bestAlong(
        kind: ShapeKind, c: P2, w: Float, h: Float, rotDeg: Float, dir: P2, t0: Float, t1: Float, obstacles: ImageObstacles,
        container: List<P2>? = null,
    ): Placement {
        fun eval(t: Float): Float {
            val ct = c + dir * t
            return maxScaleAbout(kind, ct, w, h, rotDeg, ct, obstacles, container = container)
        }
        val n = 8
        var best = Placement(t0, eval(t0))
        for (i in 1..n) {
            val t = t0 + (t1 - t0) * i / n
            val s = eval(t)
            if (s > best.scale + 1e-4f) best = Placement(t, s)
        }
        var step = (t1 - t0) / n / 2f
        repeat(4) {
            for (t in listOf(best.offset - step, best.offset + step)) {
                if (t < t0 || t > t1) continue
                val s = eval(t)
                if (s > best.scale + 1e-4f) best = Placement(t, s)
            }
            step /= 2f
        }
        return best
    }

    /** Result of [bestIn]: the shape centred on [center], scaled by [scale]. */
    data class Placement2(val center: P2, val scale: Float)

    /**
     * [bestAlong] in two directions: slides the shape along [up] (offset in [u0]..[u1]) and
     * sideways along [side] ([s0]..[s1]), alternating ([rounds] each), keeping the largest clear
     * scale. Sideways freedom matters when the hand loop is rolled but the shape stays level
     * (tilt policy): the loop is then lopsided against the shape.
     */
    fun bestIn(
        kind: ShapeKind, c: P2, w: Float, h: Float, rotDeg: Float,
        up: P2, u0: Float, u1: Float, side: P2, s0: Float, s1: Float,
        obstacles: ImageObstacles, container: List<P2>? = null, rounds: Int = 2,
    ): Placement2 {
        var center = c
        var scale = -1f
        repeat(rounds) {
            val a = bestAlong(kind, center, w, h, rotDeg, up, u0 - ((center - c) dot up), u1 - ((center - c) dot up), obstacles, container)
            if (a.scale > scale + 1e-4f) {
                center = center + up * a.offset
                scale = a.scale
            }
            val b = bestAlong(kind, center, w, h, rotDeg, side, s0 - ((center - c) dot side), s1 - ((center - c) dot side), obstacles, container)
            if (b.scale > scale + 1e-4f) {
                center = center + side * b.offset
                scale = b.scale
            }
        }
        return Placement2(center, max(scale, 0f))
    }

    /**
     * The largest clear copy of the [kind] outline (box [w] × [h], rotated [rotDeg]) whose centre
     * is `c + side·x + up·y` with |x| ≤ [rx], |y| ≤ [ry]; every candidate is shrunk about its own
     * centre (scale ≤ 1) and must stay inside [container]. Fixed-aspect frames in a lopsided hand
     * opening (a slanted finger, a knuckle on one side) get much bigger off-centre than shrunk
     * about the centre. Grid scan ([grid] steps each way) then pattern-search refinement. The
     * centred placement is kept unless another one gains more than [preference] scale, and ties
     * go to the candidate nearer the centre, so a frame with slack stays put (stable outline).
     */
    fun bestPlacement(
        kind: ShapeKind, c: P2, w: Float, h: Float, rotDeg: Float,
        side: P2, rx: Float, up: P2, ry: Float,
        obstacles: ImageObstacles, container: List<P2>? = null, preference: Float = 0.01f, grid: Int = 2,
    ): Placement2 {
        fun at(x: Float, y: Float) = c + side * x + up * y
        fun eval(x: Float, y: Float): Float {
            val p = at(x, y)
            // 10 bisection steps (1/1024 of the size) are plenty for choosing a placement.
            return maxScale(obstacles, 1f, 10, container) { s -> outline(kind, p, w * s, h * s, rotDeg) }
        }
        val s0 = eval(0f, 0f)
        if (s0 >= 1f || (rx <= 0f && ry <= 0f)) return Placement2(c, s0)
        var bx = 0f
        var by = 0f
        var bs = s0
        fun better(s: Float, x: Float, y: Float): Boolean {
            val d = x * x + y * y
            return s > bs + 1e-4f || (s > bs - 1e-4f && d < bx * bx + by * by)
        }
        for (i in -grid..grid) for (j in -grid..grid) {
            if (i == 0 && j == 0) continue
            val x = rx * i / grid
            val y = ry * j / grid
            val sc = eval(x, y)
            if (better(sc, x, y)) {
                bx = x; by = y; bs = sc
            }
        }
        var stepX = rx / grid / 2f
        var stepY = ry / grid / 2f
        repeat(4) {
            var moved = true
            var guard = 0
            while (moved && guard++ < 8) {
                moved = false
                for (d in DIRS) {
                    val x = (bx + d.u * stepX).coerceIn(-rx, rx)
                    val y = (by + d.v * stepY).coerceIn(-ry, ry)
                    val sc = eval(x, y)
                    if (sc > bs + 1e-4f) {
                        bx = x; by = y; bs = sc
                        moved = true
                    }
                }
            }
            stepX /= 2f
            stepY /= 2f
        }
        return if (bs > s0 + preference) Placement2(at(bx, by), bs) else Placement2(c, s0)
    }

    // --- clearance tests -------------------------------------------------------------------------

    /** True when some obstacle overlaps the inside of the (closed) [shape] polygon. */
    fun intrudes(shape: List<P2>, obstacles: ImageObstacles): Boolean {
        if (obstacles.isEmpty) return false
        val box = Box.of(shape)
        for (c in obstacles.capsules) {
            if (!box.overlaps(Box.of(listOf(c.a, c.b)).grow(c.r))) continue
            if (segmentIntrudes(c.a, c.b, c.r, shape)) return true
        }
        for (p in obstacles.polygons) {
            if (!box.overlaps(Box.of(p.pts).grow(p.r))) continue
            if (polygonIntrudes(p, shape)) return true
        }
        return false
    }

    /**
     * Largest s in [0, [sMax]] such that [shapeAt] (s) is clear of [obstacles], by bisection. The
     * caller's family must shrink monotonically (a star-shaped outline scaled about an interior
     * pivot), so clear(s) implies clear(s' < s). Returns [sMax] when that is already clear.
     */
    fun maxScale(
        obstacles: ImageObstacles, sMax: Float = 1f, iterations: Int = 14, container: List<P2>? = null, shapeAt: (Float) -> List<P2>,
    ): Float {
        fun bad(shape: List<P2>) = intrudes(shape, obstacles) || (container != null && shape.any { !inside(it, container) })
        if (!bad(shapeAt(sMax))) return sMax
        var lo = 0f
        var hi = sMax
        repeat(iterations) {
            val mid = (lo + hi) / 2f
            if (bad(shapeAt(mid))) hi = mid else lo = mid
        }
        return lo
    }

    /**
     * Distance from [p] to the nearest obstacle surface (negative when [p] is inside one). The
     * radius of the largest circle centred on [p] that is clear of the hands.
     */
    fun distance(p: P2, obstacles: ImageObstacles): Float {
        var best = Float.MAX_VALUE
        for (c in obstacles.capsules) best = min(best, pointSegment(p, c.a, c.b) - c.r)
        for (poly in obstacles.polygons) {
            val d = if (inside(p, poly.pts)) -edgeDistance(p, poly.pts) else edgeDistance(p, poly.pts)
            best = min(best, d - poly.r)
        }
        return best
    }

    /**
     * Signed clearance between [shape] and the hands: the smallest gap between any obstacle surface
     * and the shape's inside (positive = clear by that much; negative = an obstacle reaches that far
     * into the shape, approximately). [Float.MAX_VALUE] without obstacles.
     */
    fun clearance(shape: List<P2>, obstacles: ImageObstacles): Float {
        var best = Float.MAX_VALUE
        for (c in obstacles.capsules) {
            val core = segmentPolygonGap(c.a, c.b, shape)
            best = min(best, core - c.r)
        }
        for (p in obstacles.polygons) {
            var core = Float.MAX_VALUE
            for (i in p.pts.indices) core = min(core, segmentPolygonGap(p.pts[i], p.pts[(i + 1) % p.pts.size], shape))
            // A shape vertex inside the palm polygon: penetration ≈ its depth inside.
            for (s in shape) if (inside(s, p.pts)) core = min(core, -edgeDistance(s, p.pts))
            best = min(best, core - p.r)
        }
        return best
    }

    // --- geometry helpers ------------------------------------------------------------------------

    /**
     * Gap between segment a–b and the inside of [shape]: the distance to the boundary when the
     * segment is outside, minus how deep it goes when it enters (≤ 0).
     */
    private fun segmentPolygonGap(a: P2, b: P2, shape: List<P2>): Float {
        val ai = inside(a, shape)
        val bi = inside(b, shape)
        var d = Float.MAX_VALUE
        for (i in shape.indices) d = min(d, segmentSegment(a, b, shape[i], shape[(i + 1) % shape.size]))
        if (!ai && !bi && !segmentCrosses(a, b, shape)) return d
        var depth = 0f
        // Sample the segment for its deepest inside point (penetration estimate for logs).
        for (k in 0..8) {
            val p = a + (b - a) * (k / 8f)
            if (inside(p, shape)) depth = max(depth, edgeDistance(p, shape))
        }
        return -depth
    }

    private fun segmentIntrudes(a: P2, b: P2, r: Float, shape: List<P2>): Boolean {
        if (inside(a, shape) || inside(b, shape)) return true
        for (i in shape.indices) {
            if (segmentSegment(a, b, shape[i], shape[(i + 1) % shape.size]) < r) return true
        }
        return false
    }

    private fun polygonIntrudes(p: ThickPolygon, shape: List<P2>): Boolean {
        for (s in shape) if (inside(s, p.pts)) return true
        for (i in p.pts.indices) {
            if (segmentIntrudes(p.pts[i], p.pts[(i + 1) % p.pts.size], p.r, shape)) return true
        }
        return false
    }

    private fun segmentCrosses(a: P2, b: P2, shape: List<P2>): Boolean {
        for (i in shape.indices) if (segmentSegment(a, b, shape[i], shape[(i + 1) % shape.size]) == 0f) return true
        return false
    }

    /** Even-odd point-in-polygon test. */
    fun inside(p: P2, poly: List<P2>): Boolean {
        var c = false
        var j = poly.size - 1
        for (i in poly.indices) {
            val a = poly[i]
            val b = poly[j]
            if ((a.v > p.v) != (b.v > p.v) && p.u < (b.u - a.u) * (p.v - a.v) / (b.v - a.v) + a.u) c = !c
            j = i
        }
        return c
    }

    private fun edgeDistance(p: P2, poly: List<P2>): Float {
        var d = Float.MAX_VALUE
        for (i in poly.indices) d = min(d, pointSegment(p, poly[i], poly[(i + 1) % poly.size]))
        return d
    }

    fun pointSegment(p: P2, a: P2, b: P2): Float {
        val ab = b - a
        val l2 = ab dot ab
        if (l2 < 1e-20f) return (p - a).length()
        val t = (((p - a) dot ab) / l2).coerceIn(0f, 1f)
        return (p - (a + ab * t)).length()
    }

    /** Distance between two segments (0 when they cross). */
    fun segmentSegment(a: P2, b: P2, c: P2, d: P2): Float {
        val d1 = (b - a) cross (c - a)
        val d2 = (b - a) cross (d - a)
        val d3 = (d - c) cross (a - c)
        val d4 = (d - c) cross (b - c)
        if (((d1 > 0f && d2 < 0f) || (d1 < 0f && d2 > 0f)) && ((d3 > 0f && d4 < 0f) || (d3 < 0f && d4 > 0f))) return 0f
        return min(min(pointSegment(a, c, d), pointSegment(b, c, d)), min(pointSegment(c, a, b), pointSegment(d, a, b)))
    }

    /** Convex hull (Andrew's monotone chain), counter-clockwise. */
    fun convexHull(pts: List<P2>): List<P2> {
        val s = pts.distinct().sortedWith(compareBy<P2>({ it.u }, { it.v }))
        if (s.size < 3) return s
        fun cross(o: P2, a: P2, b: P2) = (a - o) cross (b - o)
        val lower = ArrayList<P2>()
        for (p in s) {
            while (lower.size >= 2 && cross(lower[lower.size - 2], lower[lower.size - 1], p) <= 0f) lower.removeAt(lower.size - 1)
            lower += p
        }
        val upper = ArrayList<P2>()
        for (p in s.asReversed()) {
            while (upper.size >= 2 && cross(upper[upper.size - 2], upper[upper.size - 1], p) <= 0f) upper.removeAt(upper.size - 1)
            upper += p
        }
        return lower.dropLast(1) + upper.dropLast(1)
    }

    private class Box(val u0: Float, val v0: Float, val u1: Float, val v1: Float) {
        fun overlaps(o: Box) = u0 <= o.u1 && o.u0 <= u1 && v0 <= o.v1 && o.v0 <= v1

        fun grow(r: Float) = Box(u0 - r, v0 - r, u1 + r, v1 + r)

        companion object {
            fun of(pts: List<P2>): Box {
                var u0 = Float.MAX_VALUE
                var v0 = Float.MAX_VALUE
                var u1 = -Float.MAX_VALUE
                var v1 = -Float.MAX_VALUE
                for (p in pts) {
                    u0 = min(u0, p.u); v0 = min(v0, p.v); u1 = max(u1, p.u); v1 = max(v1, p.v)
                }
                return Box(u0, v0, u1, v1)
            }
        }
    }
}
