package org.blindteck.allinone

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.media.MediaPlayer
import android.os.Handler
import android.os.Looper
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors
import java.util.concurrent.LinkedBlockingQueue

/**
 * The hosted Chatterbox voice, fetched and played here rather than in Python.
 *
 * Why Kotlin does the network: the phone's Python has never made an HTTPS call
 * on a device, and Android's own certificate store is what makes one safe. The
 * assistant's Python still decides how an answer is cut into pieces and which
 * language to ask for, so the phone and the computer split a reply the same way.
 *
 * For one answer it asks the assistant for the pieces, then for each piece posts
 * it to the service, downloads the sound it answers with, and plays them in turn
 * while the next one is being fetched. If a piece cannot be fetched it stops and
 * reports once, with how many pieces were already heard, so the caller can
 * finish the rest in another voice without repeating anything.
 */
object Chatterbox {
    private val fetcher = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())
    private val queue = LinkedBlockingQueue<Any>()

    @Volatile private var cancelled = false
    @Volatile private var spoken = 0
    @Volatile private var pieces: List<String> = emptyList()
    private var player: MediaPlayer? = null
    private var audio: AudioManager? = null
    private var focus: AudioFocusRequest? = null
    private val made = ArrayList<File>()

    private const val END = "end"

    /** True when this voice is the one chosen and it has a key to work with. */
    fun ready(info: VoiceInfo): Boolean = info.engine == "chatterbox-api" && info.keySet

    /** What is left of the last answer after some of its pieces were heard. */
    fun remainingAfter(count: Int): String {
        val all = pieces
        if (count <= 0) return all.joinToString(" ")
        if (count >= all.size) return ""
        return all.drop(count).joinToString(" ")
    }

    /**
     * Say one answer with the hosted voice. [done] is called on the main thread
     * with null and the number of pieces heard, or with a plain sentence about
     * what went wrong and how many pieces were heard before it did.
     */
    fun say(context: Context, text: String, done: (String?, Int) -> Unit) {
        stop()
        cancelled = false
        spoken = 0
        pieces = emptyList()
        val app = context.applicationContext
        Engine.voicePlan(text) { plan ->
            if (cancelled) return@voicePlan
            if (!plan.ok) {
                done(plan.message.ifBlank { "the voice could not be prepared" }, 0)
                return@voicePlan
            }
            if (plan.pieces.isEmpty()) {
                done(null, 0)
                return@voicePlan
            }
            pieces = plan.pieces
            Engine.voiceKey { key ->
                if (cancelled) return@voiceKey
                if (key.isBlank()) {
                    done("no key is saved", 0)
                    return@voiceKey
                }
                gather(app, key, plan, done)
            }
        }
    }

    /** Stop now and say nothing more. The microphone may open immediately after. */
    fun stop() {
        cancelled = true
        queue.clear()
        main.post {
            try {
                player?.stop()
            } catch (t: Throwable) {
                // Already released, or not prepared yet: nothing to stop.
            }
            try {
                player?.release()
            } catch (t: Throwable) {
                // Same.
            }
            player = null
            dropFocus()
        }
        synchronized(made) {
            for (file in made) file.delete()
            made.clear()
        }
    }

    private fun gather(app: Context, key: String, plan: VoicePlan, done: (String?, Int) -> Unit) {
        fetcher.execute {
            try {
                for (piece in plan.pieces) {
                    if (cancelled) return@execute
                    val file = fetchPiece(app, key, plan, piece)
                    if (cancelled) {
                        file.delete()
                        return@execute
                    }
                    queue.put(file)
                }
                queue.put(END)
            } catch (t: Throwable) {
                if (!cancelled) {
                    val why = t.message ?: "the voice service did not answer"
                    main.post {
                        if (!cancelled) {
                            stopPlaybackOnly()
                            done(why, spoken)
                        }
                    }
                }
            }
        }
        takeFocus(app)
        playNext(done)
    }

    private fun fetchPiece(app: Context, key: String, plan: VoicePlan, piece: String): File {
        val body = JSONObject()
            .put("text", piece)
            .put("voice", plan.language)
            .put("exaggeration", plan.exaggeration)
            .put("cfg_scale", plan.cfgScale)
            .toString()
        val answer = request(plan.url, key, body)
        val audio = answer.optJSONObject("audio")
        val url = audio?.optString("url").orEmpty()
        if (url.isBlank()) throw IllegalStateException("the service answered without a sound file")
        val file = File.createTempFile("chatterbox-", ".wav", app.cacheDir)
        synchronized(made) { made.add(file) }
        val connection = URL(url).openConnection() as HttpURLConnection
        connection.connectTimeout = 20000
        connection.readTimeout = 60000
        try {
            if (connection.responseCode !in 200..299) {
                throw IllegalStateException("the sound file answered with code " + connection.responseCode)
            }
            connection.inputStream.use { input ->
                file.outputStream().use { output -> input.copyTo(output) }
            }
        } finally {
            connection.disconnect()
        }
        return file
    }

    private fun request(address: String, key: String, body: String): JSONObject {
        val connection = URL(address).openConnection() as HttpURLConnection
        connection.requestMethod = "POST"
        connection.connectTimeout = 20000
        connection.readTimeout = 90000
        connection.doOutput = true
        connection.setRequestProperty("Authorization", "Key " + key)
        connection.setRequestProperty("Content-Type", "application/json")
        connection.setRequestProperty("Accept", "application/json")
        try {
            connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val text = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            if (code == 401 || code == 403) {
                throw IllegalStateException("the service refused the key")
            }
            if (code !in 200..299) {
                throw IllegalStateException("the service answered with code " + code)
            }
            return try {
                JSONObject(text)
            } catch (t: Throwable) {
                throw IllegalStateException("the service answered with something unreadable")
            }
        } catch (t: java.io.IOException) {
            throw IllegalStateException("nothing answered at the voice service")
        } finally {
            connection.disconnect()
        }
    }

    private fun playNext(done: (String?, Int) -> Unit) {
        if (cancelled) return
        val item = queue.poll()
        if (item == null) {
            main.postDelayed({ playNext(done) }, 40)
            return
        }
        if (item == END) {
            dropFocus()
            done(null, spoken)
            return
        }
        val file = item as File
        val player = MediaPlayer()
        this.player = player
        try {
            player.setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build()
            )
            player.setDataSource(file.absolutePath)
            player.setOnCompletionListener {
                spoken += 1
                file.delete()
                synchronized(made) { made.remove(file) }
                playNext(done)
            }
            player.setOnErrorListener { _, _, _ ->
                file.delete()
                synchronized(made) { made.remove(file) }
                stopPlaybackOnly()
                done("the sound could not be played", spoken)
                true
            }
            player.prepare()
            player.start()
        } catch (t: Throwable) {
            file.delete()
            stopPlaybackOnly()
            done("the sound could not be played", spoken)
        }
    }

    private fun stopPlaybackOnly() {
        cancelled = true
        queue.clear()
        try {
            player?.stop()
            player?.release()
        } catch (t: Throwable) {
            // Already gone.
        }
        player = null
        dropFocus()
    }

    private fun takeFocus(context: Context) {
        val manager = context.getSystemService(Context.AUDIO_SERVICE) as? AudioManager ?: return
        audio = manager
        val request = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT)
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build()
            )
            .build()
        focus = request
        manager.requestAudioFocus(request)
    }

    private fun dropFocus() {
        val manager = audio
        val request = focus
        if (manager != null && request != null) {
            try {
                manager.abandonAudioFocusRequest(request)
            } catch (t: Throwable) {
                // Nothing held.
            }
        }
        focus = null
    }
}
