package com.example.gesturecamera.p9b56714c.album

import com.example.gesturecamera.p9b56714c.pro.ProNaming

import android.util.Log
import androidx.compose.foundation.Image
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.example.gesturecamera.p9b56714c.R
import com.example.gesturecamera.p9b56714c.content.SHAPE_NAMES
import com.example.gesturecamera.p9b56714c.dock.AppWindow
import com.example.gesturecamera.p9b56714c.dock.TrackWindowOpen
import com.example.gesturecamera.p9b56714c.photos.Photo
import com.example.gesturecamera.p9b56714c.photos.PhotoStore
import com.pico.spatial.ui.design.Button
import com.pico.spatial.ui.design.ButtonDefaults
import com.pico.spatial.ui.design.Icon
import com.pico.spatial.ui.design.IconButton
import com.pico.spatial.ui.design.IconButtonDefaults
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.design.TitleBar
import com.pico.spatial.ui.design.windows.AlertDialog
import com.pico.spatial.ui.foundation.hover.spatialHoverEffect
import gesturecamera.recognition.ShapeKind
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Album window default / minimum size (dp). */
internal val ALBUM_WINDOW_WIDTH = 960.dp
internal val ALBUM_WINDOW_HEIGHT = 720.dp
internal val ALBUM_WINDOW_MIN_WIDTH = 560.dp
internal val ALBUM_WINDOW_MIN_HEIGHT = 480.dp

/**
 * Neutral checkerboard behind photos: non-rectangular shapes are saved with a transparent
 * outside. Fixed greys on purpose (an image backdrop, not a themed surface).
 */
private val CHECK_DARK = Color(0xFF2A2A2A)
private val CHECK_LIGHT = Color(0xFF383838)

/**
 * Content of the album window (Planar WindowContainer
 * [com.example.gesturecamera.p9b56714c.ALBUM_WINDOW_ID]): a thumbnail grid of [PhotoStore.photos]
 * (newest first); tapping one opens a large view with previous / next and delete.
 */
@Composable
internal fun AlbumWindow(modifier: Modifier = Modifier) {
    TrackWindowOpen(AppWindow.ALBUM)
    val photos by PhotoStore.photos.collectAsState()
    // The large view follows the photo by path, so new captures arriving meanwhile do not move it.
    var selectedPath by remember { mutableStateOf<String?>(null) }
    val index = selectedPath?.let { path -> photos.indexOfFirst { it.file.path == path } } ?: -1

    Column(modifier) {
        if (index < 0) {
            AlbumGrid(photos, onOpen = { selectedPath = it.file.path })
        } else {
            PhotoDetail(
                photos = photos,
                index = index,
                onSelect = { selectedPath = it?.file?.path },
            )
        }
    }
}

@Composable
private fun AlbumGrid(photos: List<Photo>, onOpen: (Photo) -> Unit) {
    TitleBar(
        modifier = Modifier.fillMaxWidth(),
        title = { Text("相册 · ${photos.size} 张", fontWeight = FontWeight.Bold) },
    )
    if (photos.isEmpty()) {
        Box(Modifier.fillMaxSize().padding(32.dp), contentAlignment = Alignment.Center) {
            Text(
                "还没有照片：比出手势，进度走满后会自动拍摄",
                style = PicoTheme.typography.bodyLarge,
                color = PicoTheme.colorScheme.labelSecondary,
                textAlign = TextAlign.Center,
            )
        }
        return
    }
    LazyVerticalGrid(
        columns = GridCells.Adaptive(minSize = 168.dp),
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 32.dp, end = 32.dp, bottom = 32.dp),
        horizontalArrangement = Arrangement.spacedBy(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        items(photos, key = { it.file.path }) { photo ->
            Column(
                // Shape → hover → clickable on the same hit target (app-reference hover.md).
                Modifier.clip(RoundedCornerShape(20.dp)).spatialHoverEffect().clickable { onOpen(photo) },
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Box(Modifier.fillMaxWidth().aspectRatio(1f).clip(RoundedCornerShape(16.dp)).checker()) {
                    val bitmap by rememberPhotoBitmap(photo, THUMBNAIL_PX)
                    bitmap?.let {
                        Image(
                            bitmap = it,
                            contentDescription = kindName(photo),
                            modifier = Modifier.fillMaxSize(),
                            contentScale = ContentScale.Fit,
                        )
                    }
                }
                Text(
                    "${kindName(photo)} · ${formatTime(photo, "MM-dd HH:mm")}",
                    style = PicoTheme.typography.bodySmall,
                    color = PicoTheme.colorScheme.labelSecondary,
                    maxLines = 1,
                    modifier = Modifier.padding(horizontal = 4.dp, vertical = 2.dp),
                )
            }
        }
    }
}

@Composable
private fun PhotoDetail(photos: List<Photo>, index: Int, onSelect: (Photo?) -> Unit) {
    val photo = photos[index]
    var confirmDelete by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    TitleBar(
        modifier = Modifier.fillMaxWidth(),
        title = { Text(kindName(photo), fontWeight = FontWeight.Bold) },
        leadingActions = {
            IconButton(onClick = { onSelect(null) }, size = IconButtonDefaults.Small) {
                Icon(
                    painter = painterResource(R.drawable.ic_chevron_left),
                    contentDescription = "返回相册",
                    modifier = Modifier.size(18.dp),
                )
            }
        },
    )
    Column(
        Modifier.fillMaxSize().padding(start = 32.dp, end = 32.dp, bottom = 32.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Box(
            Modifier.weight(1f).fillMaxWidth().clip(RoundedCornerShape(16.dp)).checker(),
            contentAlignment = Alignment.Center,
        ) {
            val bitmap by rememberPhotoBitmap(photo, LARGE_PX)
            bitmap?.let {
                Image(
                    bitmap = it,
                    contentDescription = kindName(photo),
                    modifier = Modifier.fillMaxSize(),
                    contentScale = ContentScale.Fit,
                )
            }
        }
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Column(Modifier.weight(1f)) {
                Text(formatTime(photo, "yyyy-MM-dd HH:mm:ss"), style = PicoTheme.typography.bodyMedium)
                Text(
                    "${index + 1} / ${photos.size}",
                    style = PicoTheme.typography.bodySmall,
                    color = PicoTheme.colorScheme.labelSecondary,
                )
            }
            Button(
                onClick = { onSelect(photos.getOrNull(index - 1)) },
                enabled = index > 0,
                size = ButtonDefaults.Regular,
            ) {
                Text("上一张")
            }
            Button(
                onClick = { onSelect(photos.getOrNull(index + 1)) },
                enabled = index < photos.size - 1,
                size = ButtonDefaults.Regular,
            ) {
                Text("下一张")
            }
            Button(
                onClick = { confirmDelete = true },
                size = ButtonDefaults.Regular,
                colors =
                    ButtonDefaults.buttonColors(
                        containerColor = PicoTheme.colorScheme.fillSecondary,
                        contentColor = PicoTheme.colorScheme.error,
                    ),
            ) {
                Text("删除")
            }
        }
    }

    if (confirmDelete) {
        AlertDialog(
            onDismissRequest = { confirmDelete = false },
            title = { Text("删除这张照片？") },
            content = { Text("删除后无法恢复。", style = PicoTheme.typography.bodyMediumMultiline) },
            buttons = {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(
                        modifier = Modifier.weight(1f),
                        onClick = { confirmDelete = false },
                        size = ButtonDefaults.Regular,
                        colors =
                            ButtonDefaults.buttonColors(
                                containerColor = PicoTheme.colorScheme.fillSecondary,
                                contentColor = PicoTheme.colorScheme.labelPrimary,
                            ),
                    ) {
                        Text("取消")
                    }
                    Button(
                        modifier = Modifier.weight(1f),
                        onClick = {
                            confirmDelete = false
                            // Stay in the large view on the neighbour (older first), or go back.
                            onSelect(photos.getOrNull(index + 1) ?: photos.getOrNull(index - 1))
                            Log.i("GestureCam", "ALBUM delete ${photo.file.name}")
                            scope.launch { withContext(Dispatchers.IO) { PhotoStore.delete(photo) } }
                        },
                        size = ButtonDefaults.Regular,
                        colors =
                            ButtonDefaults.buttonColors(
                                containerColor = PicoTheme.colorScheme.error,
                                contentColor = PicoTheme.colorScheme.labelPrimary,
                            ),
                    ) {
                        Text("删除")
                    }
                }
            },
        )
    }
}

private fun kindName(photo: Photo): String {
    // Bracketed copies carry an EV suffix (e.g. RECT_EVm1): show "矩形 · −1 EV".
    val (base, tag) = ProNaming.parse(photo.kind)
    val name = ShapeKind.entries.firstOrNull { it.name == base }?.let { SHAPE_NAMES[it] } ?: base
    return if (tag != null) "$name · $tag" else name
}

private fun formatTime(photo: Photo, pattern: String): String =
    SimpleDateFormat(pattern, Locale.CHINA).format(Date(photo.takenAtMillis))

/** Draws the neutral checkerboard behind the content (clip first so edge cells are cut). */
private fun Modifier.checker(): Modifier = drawBehind {
    val cell = 12.dp.toPx()
    drawRect(CHECK_DARK)
    var y = 0f
    var row = 0
    while (y < size.height) {
        var x = if (row % 2 == 0) 0f else cell
        while (x < size.width) {
            drawRect(CHECK_LIGHT, Offset(x, y), Size(cell, cell))
            x += 2 * cell
        }
        y += cell
        row++
    }
}
