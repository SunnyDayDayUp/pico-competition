package com.example.gesturecamera.p9b56714c.pro

import com.example.gesturecamera.p9b56714c.WhiteBalance
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs
import kotlin.math.roundToInt

class ProImageMathTest {
    @Test
    fun srgbTransferRoundTrips() {
        for (i in 0..255) {
            val c = i / 255f
            assertEquals(c, ProImageMath.linearToSrgb(ProImageMath.srgbToLinear(c)), 1e-4f)
        }
        // Mid grey: linear 0.18 ≈ sRGB 118.
        assertEquals(118, (ProImageMath.linearToSrgb(0.18f) * 255f).roundToInt())
    }

    @Test
    fun unitGainIsIdentity() {
        val lut = ProImageMath.channelLut(1f)
        for (i in 0..255) assertEquals(i, lut[i])
        assertTrue(ProImageMath.luts(RgbGains.IDENTITY, 0f).isIdentity)
    }

    @Test
    fun plusOneEvDoublesLinearLight() {
        val lut = ProImageMath.channelLut(ProImageMath.exposureGain(1f))
        for (i in listOf(30, 80, 118, 150)) {
            val linIn = ProImageMath.srgbToLinear(i / 255f)
            val linOut = ProImageMath.srgbToLinear(lut[i] / 255f)
            // 8-bit quantisation: within one output code of exactly 2×.
            val expected = (ProImageMath.linearToSrgb(minOf(1f, 2f * linIn)) * 255f).roundToInt()
            assertEquals(expected, lut[i])
            assertEquals(2f * linIn, linOut, 0.02f * linOut + 0.002f)
        }
        // Mid grey 118 → about 161 at +1 EV; highlights clip.
        assertEquals(161f, lut[118].toFloat(), 1f)
        assertEquals(255, lut[230])
        assertEquals(255, lut[255])
        assertEquals(0, lut[0])
    }

    @Test
    fun minusOneEvHalvesAndIsMonotonic() {
        val lut = ProImageMath.channelLut(ProImageMath.exposureGain(-1f))
        assertEquals(0.5f * ProImageMath.srgbToLinear(200 / 255f), ProImageMath.srgbToLinear(lut[200] / 255f), 0.004f)
        for (i in 1..255) assertTrue(lut[i] >= lut[i - 1])
        assertTrue(lut[255] < 255)
    }

    @Test
    fun lutMapKeepsAlphaAndChannels() {
        val luts = ToneLuts(IntArray(256) { 255 - it }, IntArray(256) { it }, IntArray(256) { 0 })
        val out = luts.map(0x80102030.toInt())
        assertEquals(0x80, out ushr 24)
        assertEquals(255 - 0x10, (out shr 16) and 0xFF)
        assertEquals(0x20, (out shr 8) and 0xFF)
        assertEquals(0, out and 0xFF)
    }

    @Test
    fun planckianLocusNearD65At6500K() {
        val (x, y) = WhiteBalanceMath.planckianXy(6504f)
        assertEquals(0.3135f, x, 0.002f)
        assertEquals(0.3237f, y, 0.002f)
        val rgb = WhiteBalanceMath.whitePointLinearRgb(6504f)
        // Planckian 6500 K is close to (not exactly) the sRGB white D65.
        assertEquals(1f, rgb[0], 0.08f)
        assertEquals(1f, rgb[2], 0.12f)
    }

    @Test
    fun warmLightIsRedderThanCoolLight() {
        val warm = WhiteBalanceMath.whitePointLinearRgb(3200f)
        val cool = WhiteBalanceMath.whitePointLinearRgb(6500f)
        assertTrue(warm[0] > cool[0])
        assertTrue(warm[2] < cool[2])
    }

    @Test
    fun autoIsIdentity() {
        assertEquals(RgbGains.IDENTITY, WhiteBalanceMath.gains(WhiteBalance.AUTO))
    }

    @Test
    fun presetsShiftTheRightWayAndKeepGreyLuminance() {
        val cloudy = WhiteBalanceMath.gains(WhiteBalance.CLOUDY)
        val tungsten = WhiteBalanceMath.gains(WhiteBalance.INCANDESCENT)
        val fluorescent = WhiteBalanceMath.gains(WhiteBalance.FLUORESCENT)
        assertTrue("cloudy warms", cloudy.r > cloudy.b)
        assertTrue("incandescent cools", tungsten.b > tungsten.r)
        assertTrue("fluorescent cools", fluorescent.b > fluorescent.r)
        assertTrue("fluorescent is tinted magenta", fluorescent.g < 1f)
        for (wb in WhiteBalance.values()) {
            val g = WhiteBalanceMath.gains(wb)
            assertEquals("luminance of grey for $wb", 1f, 0.2126f * g.r + 0.7152f * g.g + 0.0722f * g.b, 1e-4f)
        }
    }

    @Test
    fun strengthZeroMeansNoShift() {
        val g = WhiteBalanceMath.gains(WhiteBalance.INCANDESCENT, WhiteBalanceConfig(strength = 0f, fluorescentGreen = 1f))
        assertEquals(1f, g.r, 1e-5f)
        assertEquals(1f, g.g, 1e-5f)
        assertEquals(1f, g.b, 1e-5f)
    }

    @Test
    fun daylightIsAMildShift() {
        val g = WhiteBalanceMath.gains(WhiteBalance.DAYLIGHT)
        assertTrue(abs(g.r - 1f) < 0.05f && abs(g.b - 1f) < 0.08f)
    }

    @Test
    fun bracketVersionsAndNames() {
        assertEquals(listOf(ProBracket.Version(0f, "")), ProBracket.versions(false))
        val b = ProBracket.versions(true)
        assertEquals(listOf(0f, -1f, 1f), b.map { it.evOffset })
        assertEquals("", b[0].kindSuffix)
        // PhotoStore parses the kind after the last '-': suffixes must not contain one.
        b.forEach { assertTrue(!it.kindSuffix.contains('-')) }
        assertEquals("HEART" to "−1 EV", ProNaming.parse("HEART" + b[1].kindSuffix))
        assertEquals("RECT" to "+1 EV", ProNaming.parse("RECT" + b[2].kindSuffix))
        val (kind, tag) = ProNaming.parse("ROUNDED_RECT")
        assertEquals("ROUNDED_RECT", kind)
        assertNull(tag)
    }
}
