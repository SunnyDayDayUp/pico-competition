package com.example.gesturecamera.p9b56714c.photos

import android.content.Context
import android.graphics.Bitmap
import android.util.Log
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/** One saved photo: a PNG (transparent outside the shape for non-rectangular frames). */
data class Photo(val file: File, val kind: String, val takenAtMillis: Long)

/**
 * App-wide photo storage shared by the camera capture path (writer) and the album window
 * (reader). Photos live in getExternalFilesDir("photos") so they can also be adb-pulled.
 * File name: photo-<yyyyMMdd-HHmmss-SSS>-<KIND>.png
 */
object PhotoStore {
    private const val TAG = "GestureCam"
    private var dir: File? = null
    private val _photos = MutableStateFlow<List<Photo>>(emptyList())

    /** Newest first; observe from Compose with collectAsState(). */
    val photos: StateFlow<List<Photo>> = _photos.asStateFlow()

    fun init(context: Context) {
        if (dir != null) return
        dir = File(context.getExternalFilesDir(null), "photos").apply { mkdirs() }
        refresh()
    }

    /**
     * One version of a shot to save: its kind label (file name suffix, no '-') and how to render
     * it from the captured bitmap. [render] may return its input unchanged; anything else it
     * returns is recycled by [save] after writing.
     */
    class Version(val kind: String, val render: (Bitmap) -> Bitmap)

    /**
     * Post-processing applied by [save] (pro mode: exposure, white balance, bracketing). Called on
     * the saving thread; returns the versions to write, primary first (null / empty = save the
     * bitmap as is).
     */
    fun interface PostProcessor {
        fun versions(kind: String): List<Version>?
    }

    /** Installed once at app start (see SpatialApplication); null = no post-processing. */
    @Volatile var postProcessor: PostProcessor? = null

    /**
     * Saves [bitmap] as PNG, through [postProcessor] when one is installed (which may write
     * several versions sharing the same time stamp); call off the main thread. Does not recycle
     * [bitmap]. Returns the saved (primary) photo, or null.
     */
    fun save(bitmap: Bitmap, kind: String, takenAtMillis: Long = System.currentTimeMillis()): Photo? {
        val d = dir ?: return null
        val versions =
            try {
                postProcessor?.versions(kind)
            } catch (e: Throwable) {
                Log.w(TAG, "PHOTO post-processing plan failed, saving unprocessed: ${e.message}")
                null
            }
        if (versions.isNullOrEmpty()) return write(d, bitmap, kind, takenAtMillis).also { refresh() }
        var primary: Photo? = null
        for ((i, v) in versions.withIndex()) {
            val out =
                try {
                    v.render(bitmap)
                } catch (e: Throwable) {
                    // Out of memory or a bug: never lose the shot itself.
                    Log.w(TAG, "PHOTO post-processing failed for ${v.kind}: $e")
                    if (i == 0) bitmap else continue
                }
            val photo = write(d, out, v.kind, takenAtMillis)
            if (out !== bitmap) out.recycle()
            if (i == 0) primary = photo
        }
        refresh()
        return primary
    }

    private fun write(d: File, bitmap: Bitmap, kind: String, takenAtMillis: Long): Photo? {
        val stamp = SimpleDateFormat("yyyyMMdd-HHmmss-SSS", Locale.US).format(Date(takenAtMillis))
        val file = File(d, "photo-$stamp-$kind.png")
        return try {
            file.outputStream().use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
            Photo(file, kind, takenAtMillis)
        } catch (e: Exception) {
            file.delete()
            null
        }
    }

    fun delete(photo: Photo) {
        photo.file.delete()
        refresh()
    }

    fun refresh() {
        val d = dir ?: return
        _photos.value =
            (d.listFiles { f -> f.name.startsWith("photo-") && f.name.endsWith(".png") } ?: emptyArray())
                .map { f ->
                    val parts = f.nameWithoutExtension.split("-")
                    Photo(f, parts.lastOrNull() ?: "", f.lastModified())
                }
                .sortedByDescending { it.file.name }
    }
}
