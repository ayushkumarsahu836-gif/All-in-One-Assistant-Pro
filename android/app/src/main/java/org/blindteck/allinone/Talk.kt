package org.blindteck.allinone

import android.content.Context
import android.speech.tts.TextToSpeech
import java.util.Locale

/**
 * The phone's own voice. It is off by default: a screen reader already reads
 * the answer out, and two voices at once is worse than one.
 */
object Talk {
    private var engine: TextToSpeech? = null

    //: True while the microphone is open. Nothing is said then, and anything
    //: already being said is stopped: the app must never talk over the person.
    @Volatile private var muted = false

    fun start(context: Context) {
        if (engine != null) return
        engine = TextToSpeech(context.applicationContext) { status ->
            if (status == TextToSpeech.SUCCESS) {
                engine?.language = Locale.getDefault()
            }
        }
    }

    fun say(text: String) {
        if (muted) return
        val clean = text.trim()
        if (clean.isEmpty()) return
        engine?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "all-in-one")
    }

    /** The microphone is about to open: stop, and stay quiet until released. */
    fun hold() {
        muted = true
        engine?.stop()
    }

    /** The words are in the field and the microphone is closed again. */
    fun release() {
        muted = false
    }

    fun stop() {
        engine?.stop()
    }
}
