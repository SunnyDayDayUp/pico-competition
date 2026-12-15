package gesturecamera.recognition

import kotlin.math.sqrt

/**
 * Minimal immutable 3D vector used by the gesture core.
 *
 * The gesture core deliberately avoids PICO SDK types so it can be unit-tested on the JVM.
 * Conversion to/from SDK math types happens at the rendering boundary.
 */
data class Vec3(val x: Float, val y: Float, val z: Float) {
    operator fun plus(o: Vec3) = Vec3(x + o.x, y + o.y, z + o.z)

    operator fun minus(o: Vec3) = Vec3(x - o.x, y - o.y, z - o.z)

    operator fun times(s: Float) = Vec3(x * s, y * s, z * s)

    operator fun div(s: Float) = Vec3(x / s, y / s, z / s)

    infix fun dot(o: Vec3) = x * o.x + y * o.y + z * o.z

    infix fun cross(o: Vec3) = Vec3(y * o.z - z * o.y, z * o.x - x * o.z, x * o.y - y * o.x)

    fun length() = sqrt(this dot this)

    /** Returns the unit vector, or [ZERO] for a (near) zero-length vector. */
    fun normalized(): Vec3 {
        val len = length()
        return if (len < 1e-6f) ZERO else this / len
    }

    /** Removes the component along [axis] (expected to be a unit vector). */
    fun projectOnPlane(axis: Vec3) = this - axis * (this dot axis)

    companion object {
        val ZERO = Vec3(0f, 0f, 0f)
        val UP = Vec3(0f, 1f, 0f)

        fun lerp(a: Vec3, b: Vec3, t: Float) = a + (b - a) * t
    }
}
