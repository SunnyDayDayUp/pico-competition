package com.example.gesturecamera.p9b56714c.pro

import com.example.gesturecamera.p9b56714c.WhiteBalance
import kotlin.math.pow
import kotlin.math.roundToInt

/**
 * Pure colour math for pro-mode post-processing (项目构想.md 9; docs R-337: the headset camera's
 * exposure / white balance cannot be controlled by the app, so they are applied to the captured
 * image). No Android types, so it is unit-tested on the JVM.
 *
 * Both exposure compensation and white balance are per-channel gains in **linear light**:
 * `out = encode(clip(decode(in) · 2^EV · wb[c]))`, with the sRGB transfer function. Because the
 * operation is separable per channel, it is baked into one 256-entry lookup table per channel
 * ([ToneLuts]); applying it to a bitmap is then a table lookup per byte.
 */
object ProImageMath {
    /** sRGB-encoded value 0..1 → linear light 0..1 (IEC 61966-2-1). */
    fun srgbToLinear(c: Float): Float = if (c <= 0.04045f) c / 12.92f else ((c + 0.055f) / 1.055f).pow(2.4f)

    /** Linear light 0..1 → sRGB-encoded 0..1. */
    fun linearToSrgb(l: Float): Float = if (l <= 0.0031308f) l * 12.92f else 1.055f * l.pow(1f / 2.4f) - 0.055f

    /** Linear gain of an exposure compensation in EV (stops): 2^EV. */
    fun exposureGain(ev: Float): Float = 2f.pow(ev)

    /**
     * 256-entry table: 8-bit sRGB in → 8-bit sRGB out after multiplying linear light by [gain]
     * and clipping to 1 (what a longer exposure does to a saturated pixel). gain = 1 is the
     * identity.
     */
    fun channelLut(gain: Float): IntArray =
        IntArray(256) { i ->
            val lin = srgbToLinear(i / 255f) * gain
            (linearToSrgb(lin.coerceIn(0f, 1f)) * 255f).roundToInt().coerceIn(0, 255)
        }

    /** Tables for exposure [ev] combined with white-balance [wb] gains. */
    fun luts(wb: RgbGains, ev: Float): ToneLuts {
        val e = exposureGain(ev)
        return ToneLuts(channelLut(e * wb.r), channelLut(e * wb.g), channelLut(e * wb.b))
    }
}

/** Per-channel 8-bit lookup tables (sRGB in → sRGB out). */
class ToneLuts(val r: IntArray, val g: IntArray, val b: IntArray) {
    init {
        require(r.size == 256 && g.size == 256 && b.size == 256) { "LUTs must have 256 entries" }
    }

    /** True when the tables leave every value unchanged (the bitmap need not be touched). */
    val isIdentity: Boolean = (0 until 256).all { r[it] == it && g[it] == it && b[it] == it }

    /** Maps one ARGB pixel (non-premultiplied, as Bitmap.getPixels returns); alpha is kept. */
    fun map(argb: Int): Int =
        (argb and 0xFF000000.toInt()) or
            (r[(argb shr 16) and 0xFF] shl 16) or
            (g[(argb shr 8) and 0xFF] shl 8) or
            b[argb and 0xFF]
}

/** Linear-light gains per channel. */
data class RgbGains(val r: Float, val g: Float, val b: Float) {
    companion object {
        val IDENTITY = RgbGains(1f, 1f, 1f)
    }
}

/**
 * White-balance presets as colour-temperature shifts.
 *
 * The camera image already went through the headset's own auto white balance, so "自动" keeps it
 * unchanged. A preset behaves like setting that white balance on a camera: the image's neutral is
 * assumed to be [referenceKelvin]; choosing preset K multiplies linear RGB by
 * `white(reference) / white(K)` (white = blackbody colour in linear sRGB). Lower K (白炽灯) → cooler
 * image, higher K (阴天) → warmer, like a real camera. [strength] (0..1, applied as an exponent)
 * tones the full physical shift down, because the auto white balance has already removed most of
 * the cast. Gains are normalised to keep the luminance of grey unchanged, so white balance does
 * not change brightness (exposure does that).
 */
data class WhiteBalanceConfig(
    val referenceKelvin: Float = 5000f,
    val strength: Float = 0.5f,
    val presetKelvin: Map<WhiteBalance, Float> =
        mapOf(
            WhiteBalance.DAYLIGHT to 5500f,
            WhiteBalance.CLOUDY to 6500f,
            WhiteBalance.INCANDESCENT to 3200f,
            WhiteBalance.FLUORESCENT to 4000f,
        ),
    /** Extra green gain for 荧光灯 (< 1 = magenta tint, cancelling the typical fluorescent green). */
    val fluorescentGreen: Float = 0.94f,
) {
    init {
        require(strength in 0f..1f) { "strength must be 0..1" }
    }
}

object WhiteBalanceMath {
    /** Rec. 709 / sRGB luminance weights (linear light). */
    private const val LR = 0.2126f
    private const val LG = 0.7152f
    private const val LB = 0.0722f

    fun gains(wb: WhiteBalance, config: WhiteBalanceConfig = WhiteBalanceConfig()): RgbGains {
        val k = config.presetKelvin[wb] ?: return RgbGains.IDENTITY
        val ref = whitePointLinearRgb(config.referenceKelvin)
        val set = whitePointLinearRgb(k)
        var r = (ref[0] / set[0]).pow(config.strength)
        var g = (ref[1] / set[1]).pow(config.strength)
        var b = (ref[2] / set[2]).pow(config.strength)
        if (wb == WhiteBalance.FLUORESCENT) g *= config.fluorescentGreen.pow(config.strength)
        val y = LR * r + LG * g + LB * b
        r /= y
        g /= y
        b /= y
        return RgbGains(r, g, b)
    }

    /**
     * Chromaticity (x, y) of a blackbody at [kelvin] (1667–25000 K), cubic approximation of the
     * Planckian locus (Kim et al., 2002).
     */
    fun planckianXy(kelvin: Float): Pair<Float, Float> {
        val t = kelvin.coerceIn(1667f, 25000f).toDouble()
        val t2 = t * t
        val t3 = t2 * t
        val x =
            if (t <= 4000.0) -0.2661239e9 / t3 - 0.2343589e6 / t2 + 0.8776956e3 / t + 0.179910
            else -3.0258469e9 / t3 + 2.1070379e6 / t2 + 0.2226347e3 / t + 0.240390
        val x2 = x * x
        val x3 = x2 * x
        val y =
            when {
                t <= 2222.0 -> -1.1063814 * x3 - 1.34811020 * x2 + 2.18555832 * x - 0.20219683
                t <= 4000.0 -> -0.9549476 * x3 - 1.37418593 * x2 + 2.09137015 * x - 0.16748867
                else -> 3.0817580 * x3 - 5.87338670 * x2 + 3.75112997 * x - 0.37001483
            }
        return x.toFloat() to y.toFloat()
    }

    /** Linear sRGB colour of a blackbody at [kelvin], normalised to G = 1. */
    fun whitePointLinearRgb(kelvin: Float): FloatArray {
        val (x, y) = planckianXy(kelvin)
        val bigX = x / y
        val bigZ = (1f - x - y) / y
        val r = 3.2406f * bigX - 1.5372f - 0.4986f * bigZ
        val g = -0.9689f * bigX + 1.8758f + 0.0415f * bigZ
        val b = 0.0557f * bigX - 0.2040f + 1.0570f * bigZ
        return floatArrayOf(r / g, 1f, maxOf(b, 1e-4f) / g)
    }
}

/**
 * Exposure bracketing (包围曝光) as post-processing: the same capture saved at the set
 * compensation and at −1 / +1 EV around it. The primary version (offset 0) comes first and keeps
 * the plain shape kind, so a non-bracketed shot and the main bracket photo look the same in the
 * album; the others get a kind suffix ([ProNaming]).
 */
object ProBracket {
    data class Version(val evOffset: Float, val kindSuffix: String)

    fun versions(bracketing: Boolean): List<Version> =
        if (!bracketing) listOf(Version(0f, ""))
        else listOf(Version(0f, ""), Version(-1f, ProNaming.SUFFIX_MINUS_1), Version(1f, ProNaming.SUFFIX_PLUS_1))
}

/**
 * Kind labels of saved photos. PhotoStore files are `photo-<stamp>-<kind>.png` and the kind is
 * parsed as the text after the last '-', so suffixes use '_' only. Bracket versions of one shot
 * share the stamp, so they sit next to each other in the album (sorted by file name).
 */
object ProNaming {
    const val SUFFIX_MINUS_1 = "_EVm1"
    const val SUFFIX_PLUS_1 = "_EVp1"

    /** Splits a stored kind into the shape kind name and a display tag ("−1 EV" / "+1 EV"), if any. */
    fun parse(kind: String): Pair<String, String?> =
        when {
            kind.endsWith(SUFFIX_MINUS_1) -> kind.removeSuffix(SUFFIX_MINUS_1) to "−1 EV"
            kind.endsWith(SUFFIX_PLUS_1) -> kind.removeSuffix(SUFFIX_PLUS_1) to "+1 EV"
            else -> kind to null
        }
}
