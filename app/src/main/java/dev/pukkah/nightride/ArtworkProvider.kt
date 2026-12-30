package dev.pukkah.nightride

import android.annotation.SuppressLint
import android.content.ContentProvider
import android.content.ContentValues
import android.net.Uri
import android.os.ParcelFileDescriptor
import java.io.File
import java.io.FileNotFoundException

private const val AUTHORITY = "dev.pukkah.nightride.artwork"
/** Bump when a cover changes, so cars don't keep showing cached art. */
private const val VERSION = 3

/** Read-only station cover art. Car screens load artwork by content:// URI only. */
class ArtworkProvider : ContentProvider() {
    override fun onCreate() = true

    override fun getType(uri: Uri) = "image/webp"

    override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor {
        // Only known station keys are served, never an arbitrary path.
        val station = STATIONS.find { it.key == uri.lastPathSegment }
        if (station == null || mode != "r") throw FileNotFoundException(uri.toString())
        return ParcelFileDescriptor.open(artwork(station), ParcelFileDescriptor.MODE_READ_ONLY)
    }

    @SuppressLint("ResourceType") // copying the image file itself, so a drawable is fine here
    @Synchronized
    private fun artwork(station: Station): File {
        val context = context!!
        val file = File(context.cacheDir, "art-$VERSION-${station.key}.webp")
        if (file.exists()) return file

        // Write to a temporary name first so a reader never sees a partial file.
        val temp = File(context.cacheDir, "${file.name}.tmp")
        context.resources.openRawResource(station.cover).use { cover ->
            temp.outputStream().use { cover.copyTo(it) }
        }
        temp.renameTo(file)
        return file
    }

    override fun query(
        uri: Uri, projection: Array<String>?, selection: String?,
        selectionArgs: Array<String>?, sortOrder: String?,
    ) = null

    override fun insert(uri: Uri, values: ContentValues?) = null
    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<String>?) = 0
    override fun update(
        uri: Uri, values: ContentValues?, selection: String?, selectionArgs: Array<String>?,
    ) = 0

    companion object {
        fun uriFor(station: Station): Uri =
            Uri.parse("content://$AUTHORITY/$VERSION/${station.key}")
    }
}
