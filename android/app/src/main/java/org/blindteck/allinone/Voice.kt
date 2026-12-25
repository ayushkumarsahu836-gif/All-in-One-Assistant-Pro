package org.blindteck.allinone

import android.content.Context

/**
 * The one voice the app speaks with, whichever voice that is.
 *
 * The phone's own voice and the hosted Chatterbox are used through the same
 * three calls, so the rest of the app never asks which one is chosen. The rule
 * that keeps the app from talking into its own microphone lives here too: while
 * the microphone is open nothing speaks, and whatever is being said is stopped
 * before it opens.
 *
 * If the hosted voice cannot finish an answer, the app says once what happened
 * and finishes the part that has not been heard yet in the phone's own voice.
 * It never repeats a sentence it has already said.
 */
object Voice {
    @Volatile private var engine = "android"
    @Volatile private var keySet = false
    @Volatile private var held = false
    private var context: Context? = null
    @Volatile private var pending: (() -> Unit)? = null

    fun start(context: Context) {
        this.context = context.applicationContext
        refresh()
    }

    /** Re-read the setting, after the settings screen saved a change. */
    fun refresh() {
        Engine.voice { info ->
            engine = info.engine
            keySet = info.keySet
        }
    }

    /** True when answers are spoken by the hosted voice rather than this phone's. */
    fun hosted(): Boolean = engine == "chatterbox-api" && keySet

    fun say(text: String, after: (() -> Unit)? = null) {
        val clean = text.trim()
        val app = context
        if (clean.isEmpty()) {
            after?.invoke()
            return
        }
        if (held || app == null || !hosted()) {
            Talk.say(clean, after)
            return
        }
        pending = after
        Chatterbox.say(app, clean) { problem, spoken ->
            val next = pending
            pending = null
            if (problem != null && !held) {
                // One sentence about what happened, then the part that has not
                // been heard. What was already spoken is never said again.
                val rest = Chatterbox.remainingAfter(spoken)
                val line = "The internet voice stopped: " + problem + "."
                Talk.say(if (rest.isBlank()) line else line + " " + rest)
            }
            next?.invoke()
        }
    }

    /** The microphone is about to open: stop, and stay quiet until released. */
    fun hold() {
        pending = null
        held = true
        Chatterbox.stop()
        Talk.hold()
    }

    /** The words are in hand and the microphone is closed again. */
    fun release() {
        held = false
        Talk.release()
    }

    fun stop() {
        pending = null
        Chatterbox.stop()
        Talk.stop()
    }
}
