package com.example.gesturecamera.p9b56714c.album

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.runtime.Composable
import androidx.compose.runtime.State
import androidx.compose.runtime.produceState
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import com.example.gesturecamera.p9b56714c.photos.Photo
import java.io.File
import kotlin.math.max
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Grid thumbnails: longest side at most this many pixels. */
internal const val THUMBNAIL_PX = 320

/** Large view: longest side at most this many pixels. */
internal const val LARGE_PX = 2048

/**
 * Downscaled photo decoding for the album, off the main thread, with an in-memory LRU cache
 * keyed by file, modification time and target size.
 */
internal object PhotoBitmaps {
    private val cache =
        object : LruCache<String, Bitmap>(cacheSizeKb()) {
            override fun sizeOf(key: String, value: Bitmap): Int = value.byteCount / 1024
        }

    private fun cacheSizeKb(): Int =
        (Runtime.getRuntime().maxMemory() / 1024 / 8).coerceAtMost(64L * 1024).toInt()

    private fun key(file: File, maxPx: Int) = "${file.path}|${file.lastModified()}|$maxPx"

    fun cached(file: File, maxPx: Int): Bitmap? = cache.get(key(file, maxPx))

    /** Decodes [file] so its longest side is ≤ 2 × [maxPx] (power-of-two subsampling). */
    suspend fun load(file: File, maxPx: Int): Bitmap? =
        withContext(Dispatchers.IO) {
            val k = key(file, maxPx)
            cache.get(k)?.let { return@withContext it }
            val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            BitmapFactory.decodeFile(file.path, bounds)
            if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return@withContext null
            var sample = 1
            while (max(bounds.outWidth, bounds.outHeight) / (sample * 2) >= maxPx) sample *= 2
            val bitmap =
                BitmapFactory.decodeFile(file.path, BitmapFactory.Options().apply { inSampleSize = sample })
                    ?: return@withContext null
            cache.put(k, bitmap)
            bitmap
        }
}

/** The photo decoded at [maxPx], or null while loading / if the file cannot be read. */
@Composable
internal fun rememberPhotoBitmap(photo: Photo, maxPx: Int): State<ImageBitmap?> =
    produceState(PhotoBitmaps.cached(photo.file, maxPx)?.asImageBitmap(), photo.file, maxPx) {
        if (value == null) value = PhotoBitmaps.load(photo.file, maxPx)?.asImageBitmap()
    }
