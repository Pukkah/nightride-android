package dev.pukkah.nightride

import android.app.PendingIntent
import android.content.Intent
import android.content.SharedPreferences
import android.content.pm.ApplicationInfo
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import androidx.annotation.OptIn
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.MediaMetadata
import androidx.media3.common.Metadata
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.common.util.UnstableApi
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import androidx.media3.exoplayer.trackselection.DefaultTrackSelector
import androidx.media3.exoplayer.upstream.DefaultLoadErrorHandlingPolicy
import androidx.media3.exoplayer.util.EventLogger
import androidx.media3.extractor.metadata.id3.TextInformationFrame
import androidx.media3.session.DefaultMediaNotificationProvider
import androidx.media3.session.LibraryResult
import androidx.media3.session.MediaConstants
import androidx.media3.session.MediaLibraryService
import androidx.media3.session.MediaSession
import androidx.media3.session.MediaSession.ControllerInfo
import androidx.media3.session.MediaSession.MediaItemsWithStartPosition
import androidx.media3.session.SessionCommand
import androidx.media3.session.SessionError
import com.google.common.collect.ImmutableList
import com.google.common.util.concurrent.Futures
import com.google.common.util.concurrent.ListenableFuture

private const val ROOT_ID = "root"
private const val STATIONS_ID = "stations"
const val PREF_STATION = "station"
private const val RECONNECT_MIN_MS = 2_000L
private const val RECONNECT_MAX_MS = 30_000L

/**
 * Plays the stations and exposes them to the phone UI and Android Auto. The playlist is always
 * the full station list, so next/previous (steering wheel buttons) switches station.
 */
@OptIn(UnstableApi::class)
class PlaybackService : MediaLibraryService() {
    private val items = StationItems
    private lateinit var player: ExoPlayer
    private lateinit var session: MediaLibrarySession
    private val prefs by lazy { getSharedPreferences(PREFS, MODE_PRIVATE) }
    // Held in a field because SharedPreferences only keeps a weak reference to listeners.
    private val prefsListener = SharedPreferences.OnSharedPreferenceChangeListener { _, key ->
        if (key == PREF_QUALITY) applyQuality()
    }

    private val handler = Handler(Looper.getMainLooper())
    private val reconnect = Runnable { restartStream() }
    private var reconnectDelayMs = RECONNECT_MIN_MS
    private var wasPaused = false

    override fun onCreate() {
        super.onCreate()
        // Also shown on the player card in Android Auto's split screen.
        setMediaNotificationProvider(
            DefaultMediaNotificationProvider(this).apply { setSmallIcon(R.drawable.logo) }
        )
        // The HLS playlist doesn't state channel count or sample rate, and by default ExoPlayer
        // won't switch bitrate between audio streams unless it knows those match.
        val trackSelector = DefaultTrackSelector(this).apply {
            setParameters(
                buildUponParameters()
                    .setAllowAudioMixedChannelCountAdaptiveness(true)
                    .setAllowAudioMixedSampleRateAdaptiveness(true)
            )
        }
        player = ExoPlayer.Builder(this)
            .setTrackSelector(trackSelector)
            .setMediaSourceFactory(
                // Keep retrying through tunnels and dead zones instead of failing.
                DefaultMediaSourceFactory(this)
                    .setLoadErrorHandlingPolicy(DefaultLoadErrorHandlingPolicy(Int.MAX_VALUE))
            )
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(C.USAGE_MEDIA)
                    .setContentType(C.AUDIO_CONTENT_TYPE_MUSIC)
                    .build(),
                /* handleAudioFocus= */ true,
            )
            .setHandleAudioBecomingNoisy(true)
            .setWakeMode(C.WAKE_MODE_NETWORK)
            // "Previous" should always change station, never restart the current one.
            .setMaxSeekToPreviousPositionMs(Long.MAX_VALUE)
            .build()
        player.repeatMode = Player.REPEAT_MODE_ALL
        // If the server closes a stream, stay on that station rather than moving to the next.
        player.pauseAtEndOfMediaItems = true
        player.addListener(PlayerListener())
        if (applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE != 0) {
            player.addAnalyticsListener(EventLogger()) // adb logcat -s EventLogger
        }
        applyQuality()
        prefs.registerOnSharedPreferenceChangeListener(prefsListener)

        session = MediaLibrarySession.Builder(this, player, LibraryCallback())
            .setSessionActivity(
                PendingIntent.getActivity(
                    this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE,
                )
            )
            .build()
    }

    override fun onGetSession(controllerInfo: ControllerInfo) = session

    override fun onDestroy() {
        prefs.unregisterOnSharedPreferenceChangeListener(prefsListener)
        handler.removeCallbacks(reconnect)
        session.release()
        player.release()
        super.onDestroy()
    }

    private fun applyQuality() {
        player.trackSelectionParameters = player.trackSelectionParameters.buildUpon()
            .setMaxAudioBitrate(Quality.from(prefs).maxBitrate)
            .build()
    }

    /** Drops whatever is buffered and connects to the live stream again. */
    private fun restartStream() {
        handler.removeCallbacks(reconnect)
        player.stop()
        player.seekToDefaultPosition()
        player.prepare()
    }

    private fun scheduleReconnect() {
        handler.removeCallbacks(reconnect)
        handler.postDelayed(reconnect, reconnectDelayMs)
        reconnectDelayMs = (reconnectDelayMs * 2).coerceAtMost(RECONNECT_MAX_MS)
    }

    private fun lastStationIndex() =
        items.indexOf(prefs.getString(PREF_STATION, null).orEmpty()).coerceAtLeast(0)

    private fun playlistAt(index: Int) =
        MediaItemsWithStartPosition(items.all, index, C.TIME_UNSET)

    private inner class PlayerListener : Player.Listener {
        override fun onPlayWhenReadyChanged(playWhenReady: Boolean, reason: Int) {
            if (reason == Player.PLAY_WHEN_READY_CHANGE_REASON_END_OF_MEDIA_ITEM) {
                player.play()
                player.stop()
                scheduleReconnect()
            } else if (!playWhenReady) {
                wasPaused = true
                handler.removeCallbacks(reconnect)
            } else if (wasPaused) {
                // Resume live, not from the stale buffer.
                wasPaused = false
                if (player.playbackState != Player.STATE_IDLE) restartStream()
            }
        }

        override fun onPlaybackStateChanged(playbackState: Int) {
            if (playbackState == Player.STATE_READY) reconnectDelayMs = RECONNECT_MIN_MS
        }

        override fun onPlayerError(error: PlaybackException) {
            if (!player.playWhenReady) return
            // After a long dead zone our position has expired on the server: jump to live now.
            if (error.errorCode == PlaybackException.ERROR_CODE_BEHIND_LIVE_WINDOW) restartStream()
            else scheduleReconnect()
        }

        override fun onMediaItemTransition(mediaItem: MediaItem?, reason: Int) {
            // Metadata updates also land here; only react to an actual station change.
            val key = mediaItem?.mediaId ?: return
            if (reason == Player.MEDIA_ITEM_TRANSITION_REASON_PLAYLIST_CHANGED &&
                key == prefs.getString(PREF_STATION, null)
            ) return
            prefs.edit().putString(PREF_STATION, key).apply()
        }

        override fun onMetadata(metadata: Metadata) {
            // Every 4 s segment carries ID3 tags for the track it belongs to.
            val tags = (0 until metadata.length())
                .mapNotNull { metadata[it] as? TextInformationFrame }
                .associate { it.id to it.values.firstOrNull()?.trim()?.ifEmpty { null } }
            val title = tags["TIT2"] ?: return
            val current = player.currentMediaItem ?: return
            val station = items.indexOf(current.mediaId)
            if (station < 0) return
            val updated = items.withTrack(station, title, tags["TPE1"], tags["TALB"])
            // Same URI, so ExoPlayer updates the item in place without interrupting audio.
            if (updated != current) player.replaceMediaItem(player.currentMediaItemIndex, updated)
        }
    }

    private inner class LibraryCallback : MediaLibrarySession.Callback {
        private val root = folder(ROOT_ID, getString(R.string.app_name))

        // Cars only show folders at the top level, so the stations can't sit directly in the root.
        private val stationsFolder = folder(STATIONS_ID, "Stations", Bundle().apply {
            putInt(
                MediaConstants.EXTRAS_KEY_CONTENT_STYLE_PLAYABLE,
                MediaConstants.EXTRAS_VALUE_CONTENT_STYLE_GRID_ITEM,
            )
        })

        private fun folder(id: String, title: String, extras: Bundle? = null) = MediaItem.Builder()
            .setMediaId(id)
            .setMediaMetadata(
                MediaMetadata.Builder()
                    .setTitle(title)
                    .setIsBrowsable(true)
                    .setIsPlayable(false)
                    .setMediaType(MediaMetadata.MEDIA_TYPE_FOLDER_RADIO_STATIONS)
                    .setExtras(extras)
                    .build()
            )
            .build()

        /**
         * Hides car buttons that make no sense for radio: search (voice still works) and the
         * queue, which would just be the station list again.
         */
        override fun onConnect(
            session: MediaSession, controller: ControllerInfo,
        ): MediaSession.ConnectionResult {
            val commands = MediaSession.ConnectionResult.DEFAULT_SESSION_AND_LIBRARY_COMMANDS
                .buildUpon()
                .remove(SessionCommand.COMMAND_CODE_LIBRARY_SEARCH)
                .remove(SessionCommand.COMMAND_CODE_LIBRARY_GET_SEARCH_RESULT)
                .build()
            val result = MediaSession.ConnectionResult.AcceptedResultBuilder(session)
                .setAvailableSessionCommands(commands)
            // This controller's commands decide what the system and Android Auto get to see.
            if (session.isMediaNotificationController(controller)) {
                result.setAvailablePlayerCommands(
                    MediaSession.ConnectionResult.DEFAULT_PLAYER_COMMANDS.buildUpon()
                        .remove(Player.COMMAND_GET_TIMELINE)
                        .build()
                )
            }
            return result.build()
        }

        override fun onGetLibraryRoot(
            session: MediaLibrarySession, browser: ControllerInfo, params: LibraryParams?,
        ): ListenableFuture<LibraryResult<MediaItem>> =
            Futures.immediateFuture(LibraryResult.ofItem(root, params))

        override fun onGetChildren(
            session: MediaLibrarySession, browser: ControllerInfo, parentId: String,
            page: Int, pageSize: Int, params: LibraryParams?,
        ): ListenableFuture<LibraryResult<ImmutableList<MediaItem>>> {
            val children = when (parentId) {
                ROOT_ID -> listOf(stationsFolder)
                STATIONS_ID -> items.all
                else -> return Futures.immediateFuture(
                    LibraryResult.ofError(SessionError.ERROR_BAD_VALUE)
                )
            }
            val pageItems = children.chunked(pageSize).getOrElse(page) { emptyList() }
            return Futures.immediateFuture(LibraryResult.ofItemList(pageItems, params))
        }

        override fun onGetItem(
            session: MediaLibrarySession, browser: ControllerInfo, mediaId: String,
        ): ListenableFuture<LibraryResult<MediaItem>> {
            val item = when (mediaId) {
                ROOT_ID -> root
                STATIONS_ID -> stationsFolder
                else -> items.all.getOrNull(items.indexOf(mediaId))
            }
            return Futures.immediateFuture(
                if (item != null) LibraryResult.ofItem(item, null)
                else LibraryResult.ofError(SessionError.ERROR_BAD_VALUE)
            )
        }

        /** Whatever single station is requested, load the full list positioned at it. */
        override fun onSetMediaItems(
            mediaSession: MediaSession, controller: ControllerInfo,
            mediaItems: List<MediaItem>, startIndex: Int, startPositionMs: Long,
        ): ListenableFuture<MediaItemsWithStartPosition> {
            val requested = mediaItems.getOrNull(startIndex.coerceAtLeast(0))
            var index = requested?.let { items.indexOf(it.mediaId) } ?: -1
            if (index < 0) {
                index = requested?.requestMetadata?.searchQuery?.let(items::search) ?: -1
            }
            if (index < 0) index = lastStationIndex()
            return Futures.immediateFuture(playlistAt(index))
        }

        override fun onPlaybackResumption(
            mediaSession: MediaSession, controller: ControllerInfo, isForPlayback: Boolean,
        ): ListenableFuture<MediaItemsWithStartPosition> =
            Futures.immediateFuture(playlistAt(lastStationIndex()))
    }
}
