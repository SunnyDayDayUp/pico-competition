package com.example.gesturecamera.p9b56714c.record

import android.os.SystemClock
import android.util.Log
import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import java.io.BufferedWriter
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit
import kotlin.math.abs
import kotlin.math.roundToLong

private const val TAG = "GestureCam"

/**
 * Records every hand / head sample of the session to `<dir>/session-<time>.txt`, one sample per
 * line, in the desktop simulator's recording format so `desktop-sim replay|probe` can run it:
 *
 *     t=<session ms>;L=<63 floats>|-;R=<63 floats>|-;H=px,py,pz,fx,fy,fz,ux,uy,uz
 *
 * Hands are 21 joints in MediaPipe order ([HandJoints.toMediaPipeOrder]), world meters. `H` is
 * the head pose (position, forward, up). Samples recorded in card mode end with `;M=card`
 * (desktop-sim replays them through the card controller). Lines starting with `#` are comments. (Older files may
 * carry `;G=1` from the removed panel drag; desktop-sim still parses it.)
 *
 * The caller's thread only copies floats into a queue; formatting and buffered writing happen on
 * a background thread, which flushes at least every [FLUSH_MILLIS].
 */
class SessionRecorder(dir: File) {
    private val startElapsed = SystemClock.elapsedRealtime()
    val file: File =
        File(dir.apply { mkdirs() }, "session-${SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(Date())}.txt")

    init {
        // Keep the newest sessions only (~7 MB per minute at ~110 samples/s).
        dir.listFiles { f -> f.name.startsWith("session-") && f.name.endsWith(".txt") && f != file }
            ?.sortedByDescending { it.name }
            ?.drop(KEEP_SESSIONS - 1)
            ?.forEach { if (it.delete()) Log.i(TAG, "RECORDING pruned ${it.name}") }
    }

    private class Sample(val t: Long, val left: FloatArray?, val right: FloatArray?, val head: FloatArray, val card: Boolean)

    private object Flush

    private val queue = LinkedBlockingQueue<Any>(QUEUE_CAPACITY)
    @Volatile private var running = true
    @Volatile var samples = 0L
        private set
    private var dropped = 0L

    private val thread =
        Thread({ writeLoop() }, "GestureCam-recorder").apply {
            isDaemon = true
            start()
        }

    /** Milliseconds since the recorder started (the time base of the recording and the logs). */
    fun sessionMillis(): Long = SystemClock.elapsedRealtime() - startElapsed

    /** Queues one sample; [card] marks card-mode samples (`;M=card`). */
    fun record(t: Long, left: HandJoints?, right: HandJoints?, head: HeadPose, card: Boolean = false) {
        if (!running) return
        val h = head.position.let { p ->
            floatArrayOf(p.x, p.y, p.z, head.forward.x, head.forward.y, head.forward.z, head.up.x, head.up.y, head.up.z)
        }
        if (!queue.offer(Sample(t, left?.toFloats(), right?.toFloats(), h, card))) dropped++
    }

    /** Asks the writer to flush soon (e.g. when the app is paused). */
    fun flush() {
        queue.offer(Flush)
    }

    /** Flushes and closes the file; waits briefly for the writer. */
    fun close() {
        running = false
        queue.offer(Flush)
        thread.interrupt()
        thread.join(1000)
        Log.i(TAG, "RECORDING closed ${file.absolutePath} samples=$samples dropped=$dropped")
    }

    private fun writeLoop() {
        val sb = StringBuilder(2048)
        file.bufferedWriter(bufferSize = 64 * 1024).use { w ->
            w.write("# gesture-camera device recording ${Date()}; t = session ms; world meters\n")
            var lastFlush = SystemClock.elapsedRealtime()
            try {
                while (running || queue.isNotEmpty()) {
                    val item = queue.poll(FLUSH_MILLIS, TimeUnit.MILLISECONDS)
                    if (item is Sample) {
                        sb.setLength(0)
                        format(item, sb)
                        w.write(sb.toString())
                        samples++
                    }
                    val now = SystemClock.elapsedRealtime()
                    if (item === Flush || item == null || now - lastFlush >= FLUSH_MILLIS) {
                        w.flush()
                        lastFlush = now
                    }
                }
            } catch (_: InterruptedException) {
                // close(): drain what is left below.
            }
            drain(w, sb)
            w.flush()
        }
    }

    private fun drain(w: BufferedWriter, sb: StringBuilder) {
        while (true) {
            val item = queue.poll() ?: return
            if (item is Sample) {
                sb.setLength(0)
                format(item, sb)
                w.write(sb.toString())
                samples++
            }
        }
    }

    private fun format(s: Sample, sb: StringBuilder) {
        sb.append("t=").append(s.t)
        sb.append(";L=")
        appendFloats(sb, s.left)
        sb.append(";R=")
        appendFloats(sb, s.right)
        sb.append(";H=")
        appendFloats(sb, s.head)
        if (s.card) sb.append(";M=card")
        sb.append('\n')
    }

    private companion object {
        const val QUEUE_CAPACITY = 4096
        const val FLUSH_MILLIS = 500L
        const val KEEP_SESSIONS = 20

        fun HandJoints.toFloats(): FloatArray {
            val pts = toMediaPipeOrder()
            val out = FloatArray(pts.size * 3)
            for ((i, p) in pts.withIndex()) {
                out[i * 3] = p.x
                out[i * 3 + 1] = p.y
                out[i * 3 + 2] = p.z
            }
            return out
        }

        /** Comma-separated, 4 decimals (0.1 mm); `-` for null. Avoids String.format per value. */
        fun appendFloats(sb: StringBuilder, v: FloatArray?) {
            if (v == null) {
                sb.append('-')
                return
            }
            for (i in v.indices) {
                if (i > 0) sb.append(',')
                val scaled = (v[i] * 10000f).roundToLong()
                if (scaled < 0) sb.append('-')
                val a = abs(scaled)
                sb.append(a / 10000).append('.')
                val frac = a % 10000
                if (frac < 1000) sb.append('0')
                if (frac < 100) sb.append('0')
                if (frac < 10) sb.append('0')
                sb.append(frac)
            }
        }
    }
}
