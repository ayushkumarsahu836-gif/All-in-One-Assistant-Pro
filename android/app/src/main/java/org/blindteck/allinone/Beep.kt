package org.blindteck.allinone

import android.media.AudioManager
import android.media.ToneGenerator

/**
 * One short tone, to say "the words are in" without a sentence.
 *
 * He asked for one beep and the single word "dictated" after dictating, rather
 * than the app talking over him. The tone is quiet and short on purpose: it marks
 * the moment, it does not announce anything.
 */
object Beep {
    fun once() {
        try {
            val tone = ToneGenerator(AudioManager.STREAM_NOTIFICATION, 40)
            tone.startTone(ToneGenerator.TONE_PROP_BEEP, 120)
            // The generator holds a native resource, so it is released on a short
            // delay rather than left behind.
            android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({
                try {
                    tone.release()
                } catch (t: Throwable) {
                    // Already gone.
                }
            }, 400)
        } catch (t: Throwable) {
            // A phone that cannot make the tone still says the word.
        }
    }
}
