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

    fun start(context: Context) {
        if (engine != null) return
        engine = TextToSpeech(context.applicationContext) { status ->
            if (status == TextToSpeech.SUCCESS) {
                engine?.language = Locale.getDefault()
            }
        }
    }

    fun say(text: String) {
        val clean = text.trim()
        if (clean.isEmpty()) return
        engine?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "all-in-one")
    }

    fun stop() {
        engine?.stop()
    }
}
