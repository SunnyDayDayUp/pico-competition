package com.example.gesturecamera.p9b56714c.pro

import android.graphics.Bitmap
import android.os.SystemClock
import android.util.Log
import com.example.gesturecamera.p9b56714c.ProSettings
import com.example.gesturecamera.p9b56714c.photos.PhotoStore
import java.util.Locale

/**
 * Pro-mode post-processing for [PhotoStore.postProcessor]: exposure compensation and white
 * balance (linear-light gains, [ProImageMath]) and exposure bracketing ([ProBracket]: the primary
 * version plus −1 / +1 EV around it, rendered and saved one at a time to bound memory).
 *
 * [settings] is read once per saved shot, on the saving thread (Compose snapshot state may be
 * read from any thread). Nothing is copied when the result would be unchanged.
 */
class ProPostProcessor(
    private val settings: () -> ProSettings,
    private val whiteBalance: WhiteBalanceConfig = WhiteBalanceConfig(),
) : PhotoStore.PostProcessor {
    override fun versions(kind: String): List<PhotoStore.Version> {
        val s = settings()
        val wb = WhiteBalanceMath.gains(s.whiteBalance, whiteBalance)
        return ProBracket.versions(s.bracketing).map { v ->
            val ev = s.exposureEv + v.evOffset
            PhotoStore.Version(kind + v.kindSuffix) { src ->
                val luts = ProImageMath.luts(wb, ev)
                if (luts.isIdentity) src
                else {
                    val t0 = SystemClock.elapsedRealtime()
                    apply(src, luts).also {
                        Log.i(
                            TAG,
                            "PRO post kind=$kind${v.kindSuffix} ev=%s wb=${s.whiteBalance} gains=%.3f/%.3f/%.3f %dx%d %dms".format(
                                Locale.US, formatEv(ev), wb.r, wb.g, wb.b, src.width, src.height,
                                SystemClock.elapsedRealtime() - t0,
                            ),
                        )
                    }
                }
            }
        }
    }

    private companion object {
        const val TAG = "GestureCam"
        const val STRIP_ROWS = 64

        /** Mutable ARGB_8888 copy of [src] with [luts] applied, processed in strips of rows. */
        fun apply(src: Bitmap, luts: ToneLuts): Bitmap {
            val out = src.copy(Bitmap.Config.ARGB_8888, true)
            val w = out.width
            val h = out.height
            val buf = IntArray(w * minOf(STRIP_ROWS, h))
            var y = 0
            while (y < h) {
                val rows = minOf(STRIP_ROWS, h - y)
                val n = w * rows
                // getPixels / setPixels use non-premultiplied ARGB, which is what the LUTs expect.
                out.getPixels(buf, 0, w, 0, y, w, rows)
                for (i in 0 until n) {
                    val p = buf[i]
                    if (p ushr 24 != 0) buf[i] = luts.map(p)
                }
                out.setPixels(buf, 0, w, 0, y, w, rows)
                y += rows
            }
            return out
        }

        fun formatEv(ev: Float) = String.format(Locale.US, "%+.2f", ev)
    }
}
