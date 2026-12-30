package dev.pukkah.nightride

import android.content.SharedPreferences
import androidx.annotation.DrawableRes
import androidx.media3.common.MediaItem
import androidx.media3.common.MediaMetadata

class Station(val key: String, val label: String, @param:DrawableRes val cover: Int) {
    /** Adaptive HLS: AAC at roughly 96, 192 and 320 kbps. */
    val url get() = "https://stream.nightride.fm/hls/$key/$key.m3u8"
}

const val PREFS = "nightride"
const val PREF_QUALITY = "quality"

/** Upper bitrate limit; within it the player adapts to the connection. */
enum class Quality(val label: String, val shortLabel: String, val maxBitrate: Int) {
    AUTO("Auto (up to 320 kbps)", "Auto", Int.MAX_VALUE),
    MEDIUM("Medium (up to 192 kbps)", "192 kbps", 220_000),
    DATA_SAVER("Data saver (96 kbps)", "Data saver", 120_000);

    fun next() = entries[(ordinal + 1) % entries.size]

    companion object {
        fun from(prefs: SharedPreferences): Quality =
            entries.find { it.name == prefs.getString(PREF_QUALITY, null) } ?: AUTO
    }
}

/**
 * How far behind live to play. The server keeps about 64 s of audio, so this much can be
 * buffered ahead to ride out dead zones.
 */
private const val LIVE_OFFSET_MS = 45_000L

/** Same stations as the GNOME extension. Covers are drawn by art/covers.py. */
val STATIONS = listOf(
    Station("nightride", "Nightride FM", R.drawable.cover_nightride),
    Station("chillsynth", "Chillsynth FM", R.drawable.cover_chillsynth),
    Station("datawave", "Datawave FM", R.drawable.cover_datawave),
    Station("spacesynth", "Spacesynth FM", R.drawable.cover_spacesynth),
    Station("darksynth", "Darksynth", R.drawable.cover_darksynth),
    Station("horrorsynth", "Horrorsynth", R.drawable.cover_horrorsynth),
    Station("ebsm", "EBSM", R.drawable.cover_ebsm),
)

object StationItems {
    val all: List<MediaItem> = STATIONS.map { station ->
        MediaItem.Builder()
            .setMediaId(station.key)
            .setUri(station.url)
            .setLiveConfiguration(
                MediaItem.LiveConfiguration.Builder()
                    .setTargetOffsetMs(LIVE_OFFSET_MS)
                    // Never speed up or slow down the music to track the live edge.
                    .setMinPlaybackSpeed(1f)
                    .setMaxPlaybackSpeed(1f)
                    .build()
            )
            .setMediaMetadata(
                MediaMetadata.Builder()
                    .setTitle(station.label)
                    .setStation(station.label)
                    .setIsPlayable(true)
                    .setIsBrowsable(false)
                    .setMediaType(MediaMetadata.MEDIA_TYPE_RADIO_STATION)
                    .setArtworkUri(ArtworkProvider.uriFor(station))
                    .build()
            )
            .build()
    }

    fun indexOf(mediaId: String): Int = all.indexOfFirst { it.mediaId == mediaId }

    /** Matches a voice query such as "play darksynth on Nightride". */
    fun search(query: String): Int {
        val words = query.lowercase().replace(" ", "")
        // "nightride" is also the app name, so only use it if nothing else matches.
        val specific = STATIONS.indexOfFirst { it.key != "nightride" && it.key in words }
        return if (specific >= 0) specific else STATIONS.indexOfFirst { it.key in words }
    }

    /** The station's item, showing the given track. */
    fun withTrack(index: Int, title: String, artist: String?, album: String?): MediaItem {
        val item = all[index]
        val label = STATIONS[index].label
        return item.buildUpon()
            .setMediaMetadata(
                item.mediaMetadata.buildUpon()
                    .setTitle(title)
                    .setArtist(artist ?: label)
                    .setAlbumTitle(album ?: label)
                    .build()
            )
            .build()
    }
}
