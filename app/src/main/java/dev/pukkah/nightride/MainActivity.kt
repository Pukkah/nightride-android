package dev.pukkah.nightride

import android.app.Activity
import android.app.SearchManager
import android.content.ComponentName
import android.content.Intent
import android.content.SharedPreferences
import android.content.res.ColorStateList
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.Shader
import android.graphics.Typeface
import android.graphics.drawable.BitmapDrawable
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.os.Bundle
import android.provider.MediaStore
import android.text.TextUtils
import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.widget.FrameLayout
import android.widget.HorizontalScrollView
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import androidx.media3.common.MediaItem
import androidx.media3.common.Player
import androidx.media3.session.MediaController
import androidx.media3.session.SessionToken
import com.google.common.util.concurrent.ListenableFuture

private const val NOISE_FRAME_MS = 120L

/** Phone UI: a now-playing card in the station's colours, controls and a station strip. */
class MainActivity : Activity() {
    private var controllerFuture: ListenableFuture<MediaController>? = null
    private var controller: MediaController? = null
    private var pendingSearch: String? = null
    private lateinit var prefs: SharedPreferences

    private lateinit var noise: View
    private lateinit var art: ImageView
    private lateinit var stationLabel: TextView
    private lateinit var title: TextView
    private lateinit var artist: TextView
    private lateinit var playPause: ImageView
    private val tiles = mutableMapOf<String, View>()
    private var shownStation: String? = null

    /** Same flickering grain as the GNOME extension. */
    private val noiseFrame = object : Runnable {
        override fun run() {
            noise.scaleX = if (Math.random() > 0.5) -1f else 1f
            noise.scaleY = if (Math.random() > 0.5) -1f else 1f
            noise.postDelayed(this, NOISE_FRAME_MS)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        prefs = getSharedPreferences(PREFS, MODE_PRIVATE)
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            fitsSystemWindows = true
            addView(header(), linear(MATCH_PARENT, dp(56)))
            addView(nowPlayingCard(), linear(MATCH_PARENT, 0, weight = 1f).apply {
                setMargins(dp(20), dp(4), dp(20), 0)
            })
            addView(controls(), linear(MATCH_PARENT, dp(120)))
            addView(stationStrip(), linear(MATCH_PARENT, WRAP_CONTENT).apply { bottomMargin = dp(20) })
        })
        render()
        if (savedInstanceState == null) handleSearch(intent)
    }

    private fun header() = LinearLayout(this).apply {
        gravity = Gravity.CENTER_VERTICAL
        setPadding(dp(24), 0, dp(20), 0)
        addView(label(13f, bold = true).apply {
            text = getString(R.string.app_name).uppercase()
            letterSpacing = 0.25f
        }, linear(0, WRAP_CONTENT, weight = 1f))
        addView(label(13f).apply {
            fun show(quality: Quality) {
                text = quality.shortLabel
                contentDescription = "Quality: ${quality.label}"
            }
            show(Quality.from(prefs))
            gravity = Gravity.CENTER
            minHeight = dp(40)
            setPadding(dp(16), 0, dp(16), 0)
            background = ripple(rounded(20, 0x22FFFFFF))
            setOnClickListener {
                val quality = Quality.from(prefs).next()
                prefs.edit().putString(PREF_QUALITY, quality.name).apply()
                show(quality)
            }
        })
    }

    private fun nowPlayingCard() = FrameLayout(this).apply {
        clipToOutline = true
        background = rounded(28, Color.DKGRAY)
        art = ImageView(context).apply { scaleType = ImageView.ScaleType.CENTER_CROP }
        addView(art, FrameLayout.LayoutParams(MATCH_PARENT, MATCH_PARENT))
        noise = View(context).apply {
            background = (context.getDrawable(R.drawable.noise) as BitmapDrawable).apply {
                setTileModeXY(Shader.TileMode.REPEAT, Shader.TileMode.REPEAT)
                alpha = 50
            }
        }
        addView(noise, FrameLayout.LayoutParams(MATCH_PARENT, MATCH_PARENT))
        addView(LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(24), dp(72), dp(24), dp(24))
            // Keeps the text readable on the bright stations.
            background = GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                intArrayOf(Color.TRANSPARENT, 0xB3000000.toInt()),
            )
            stationLabel = label(12f, bold = true).apply { letterSpacing = 0.15f; alpha = 0.8f }
            title = label(26f, bold = true).apply {
                maxLines = 2
                ellipsize = TextUtils.TruncateAt.END
            }
            artist = label(17f).apply {
                isSingleLine = true
                ellipsize = TextUtils.TruncateAt.END
                alpha = 0.8f
            }
            addView(stationLabel)
            addView(title, linear(MATCH_PARENT, WRAP_CONTENT).apply { topMargin = dp(6) })
            addView(artist, linear(MATCH_PARENT, WRAP_CONTENT).apply { topMargin = dp(2) })
        }, FrameLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT, Gravity.BOTTOM))
    }

    private fun controls() = LinearLayout(this).apply {
        gravity = Gravity.CENTER
        addView(iconButton(R.drawable.ic_previous, "Previous station") { skip { seekToPreviousMediaItem() } })
        playPause = iconButton(R.drawable.ic_play, "Play") { togglePlayback() }.apply {
            background = ripple(rounded(36, Color.WHITE))
            imageTintList = ColorStateList.valueOf(Color.BLACK)
            setPadding(dp(18), dp(18), dp(18), dp(18))
        }
        addView(playPause, linear(dp(72), dp(72)).apply { setMargins(dp(32), 0, dp(32), 0) })
        addView(iconButton(R.drawable.ic_next, "Next station") { skip { seekToNextMediaItem() } })
    }

    private fun stationStrip() = HorizontalScrollView(this).apply {
        isHorizontalScrollBarEnabled = false
        clipToPadding = false
        setPadding(dp(14), 0, dp(14), 0)
        addView(LinearLayout(context).apply {
            for (station in STATIONS) addView(stationTile(station), linear(dp(100), WRAP_CONTENT))
        })
    }

    private fun stationTile(station: Station) = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(6), 0, dp(6), 0)
        contentDescription = station.label
        val swatch = ImageView(context).apply {
            setImageBitmap(thumbnail(station))
            background = rounded(18, Color.DKGRAY)
            clipToOutline = true
            foreground = ripple(rounded(18, Color.TRANSPARENT))
            // The whole tile is the click target; this only draws the ripple.
            isDuplicateParentStateEnabled = true
        }
        addView(swatch, linear(dp(88), dp(88)))
        addView(label(12f).apply {
            text = station.label.removeSuffix(" FM")
            gravity = Gravity.CENTER
        }, linear(MATCH_PARENT, WRAP_CONTENT).apply { topMargin = dp(8) })
        setOnClickListener { play(station.key) }
        tiles[station.key] = this
    }

    private fun togglePlayback() {
        val c = controller ?: return
        when {
            c.playWhenReady -> c.pause()
            c.mediaItemCount == 0 -> play("") // resumes the last station
            else -> { c.prepare(); c.play() }
        }
    }

    private fun skip(move: MediaController.() -> Unit) {
        val c = controller ?: return
        if (c.mediaItemCount == 0) return play("")
        c.move()
        c.prepare()
        c.play()
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleSearch(intent)
    }

    /** "Play darksynth on Nightride" sent by the voice assistant. */
    private fun handleSearch(intent: Intent) {
        if (intent.action != MediaStore.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH) return
        pendingSearch = intent.getStringExtra(SearchManager.QUERY).orEmpty()
        playPendingSearch()
    }

    private fun playPendingSearch() {
        val query = pendingSearch ?: return
        if (controller == null) return // retried once connected
        pendingSearch = null
        play(
            MediaItem.Builder()
                .setRequestMetadata(
                    MediaItem.RequestMetadata.Builder().setSearchQuery(query).build()
                )
                .build()
        )
    }

    override fun onStart() {
        super.onStart()
        val token = SessionToken(this, ComponentName(this, PlaybackService::class.java))
        val future = MediaController.Builder(this, token).buildAsync()
        controllerFuture = future
        future.addListener({
            if (future.isCancelled) return@addListener
            controller = future.get().also {
                it.addListener(object : Player.Listener {
                    override fun onEvents(player: Player, events: Player.Events) = render()
                })
            }
            render()
            playPendingSearch()
        }, mainExecutor)
    }

    override fun onStop() {
        noise.removeCallbacks(noiseFrame)
        controllerFuture?.let(MediaController::releaseFuture)
        controllerFuture = null
        controller = null
        super.onStop()
    }

    private fun play(key: String) = play(MediaItem.Builder().setMediaId(key).build())

    private fun play(item: MediaItem) {
        val c = controller ?: return
        c.setMediaItem(item)
        c.prepare()
        c.play()
    }

    private fun render() {
        val c = controller
        val playing = c?.playWhenReady == true
        val key = c?.currentMediaItem?.mediaId ?: prefs.getString(PREF_STATION, null)
        val station = STATIONS.find { it.key == key } ?: STATIONS.first()
        if (station.key != shownStation) showStation(station)

        val meta = c?.mediaMetadata
        // Until a track is known, the item's title is just the station name.
        val hasTrack = meta?.artist != null
        title.text = if (hasTrack) meta?.title else station.label
        artist.text = when {
            playing && c?.playbackState != Player.STATE_READY -> "Connecting…"
            hasTrack -> meta?.artist
            else -> "Tap play to listen"
        }
        playPause.setImageResource(if (playing) R.drawable.ic_pause else R.drawable.ic_play)
        playPause.contentDescription = if (playing) "Pause" else "Play"

        noise.removeCallbacks(noiseFrame)
        if (playing) noise.postDelayed(noiseFrame, NOISE_FRAME_MS)
    }

    private fun showStation(station: Station) {
        shownStation = station.key
        art.setImageResource(station.cover)
        stationLabel.text = station.label.uppercase()
        for ((key, tile) in tiles) {
            val selected = key == station.key
            tile.isSelected = selected
            tile.alpha = if (selected) 1f else 0.55f
        }
        val tile = tiles.getValue(station.key)
        tile.post {
            val strip = tile.parent.parent as HorizontalScrollView
            strip.smoothScrollTo(tile.left - (strip.width - tile.width) / 2, 0)
        }
    }

    /** Covers are 1024 px; the tiles only need a quarter of that. */
    private fun thumbnail(station: Station) = BitmapFactory.decodeResource(
        resources, station.cover, BitmapFactory.Options().apply { inScaled = false; inSampleSize = 4 },
    )

    private fun label(size: Float, bold: Boolean = false) = TextView(this).apply {
        textSize = size
        setTextColor(Color.WHITE)
        if (bold) typeface = Typeface.create("sans-serif-medium", Typeface.BOLD)
    }

    private fun iconButton(icon: Int, description: String, onClick: () -> Unit) =
        ImageView(this).apply {
            setImageResource(icon)
            contentDescription = description
            background = ripple(rounded(28, Color.TRANSPARENT))
            setPadding(dp(12), dp(12), dp(12), dp(12))
            layoutParams = linear(dp(56), dp(56))
            setOnClickListener { onClick() }
        }

    private fun rounded(radius: Int, color: Int) = GradientDrawable().apply {
        cornerRadius = dp(radius).toFloat()
        setColor(color)
    }

    private fun ripple(content: GradientDrawable) = RippleDrawable(
        ColorStateList.valueOf(0x55888888), content,
        GradientDrawable().apply { cornerRadius = content.cornerRadius; setColor(Color.WHITE) },
    )

    private fun linear(width: Int, height: Int, weight: Float = 0f) =
        LinearLayout.LayoutParams(width, height, weight)

    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()
}
