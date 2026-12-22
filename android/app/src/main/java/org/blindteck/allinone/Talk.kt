package org.blindteck.allinone

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import java.util.Locale

/**
 * The phone's own voice. It is off by default: a screen reader already reads
 * the answer out, and two voices at once is worse than one.
 *
 * It also knows when to keep quiet: while the microphone is open it says
 * nothing at all, and anything already being said is stopped, because the app
 * must never talk into its own microphone.
 */
object Talk {
    private var engine: TextToSpeech? = null
    private val main = Handler(Looper.getMainLooper())

    @Volatile private var muted = false
    private var then: (() -> Unit)? = null

    fun start(context: Context) {
        if (engine != null) return
        engine = TextToSpeech(context.applicationContext) { status ->
            if (status == TextToSpeech.SUCCESS) {
                engine?.language = Locale.getDefault()
                engine?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                    override fun onStart(utteranceId: String?) {}
                    override fun onDone(utteranceId: String?) = finished()
                    @Deprecated("Deprecated in Java")
                    override fun onError(utteranceId: String?) = finished()
                })
            }
        }
    }

    private fun finished() {
        val next = then
        then = null
        if (next != null) main.post { next() }
    }

    /** Say something, then do the next thing, which is how the loop takes a turn. */
    fun say(text: String, after: (() -> Unit)? = null) {
        val clean = text.trim()
        if (muted || clean.isEmpty() || engine == null) {
            after?.invoke()
            return
        }
        then = after
        val spoken = engine?.speak(clean, TextToSpeech.QUEUE_FLUSH, null,
            "all-in-one-" + System.nanoTime())
        if (spoken != TextToSpeech.SUCCESS) finished()
    }

    /** The microphone is about to open: stop, and stay quiet until released. */
    fun hold() {
        muted = true
        then = null
        engine?.stop()
    }

    /** The words are in hand and the microphone is closed again. */
    fun release() {
        muted = false
    }

    fun stop() {
        then = null
        engine?.stop()
    }
}
