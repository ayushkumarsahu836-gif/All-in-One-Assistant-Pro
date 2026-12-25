package org.blindteck.allinone

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer

/**
 * The phone's ears, held open turn after turn.
 *
 * The system's own dictation screen is fine once, but the conversation loop
 * needs the microphone to open again by itself between turns, so this talks to
 * the recogniser directly. Nothing is said by the app while it is open: the
 * caller stops the voice before calling start() and lets it speak again once
 * onHeard has the words.
 */
class Listener(
    private val context: Context,
    private val onHeard: (String, Float) -> Unit,
    private val onQuiet: () -> Unit,
    private val onTrouble: (String) -> Unit,
) {
    private var recognizer: SpeechRecognizer? = null
    private var open = false
    // The loudest the microphone was during the turn, so a quiet one can be
    // treated as noise rather than as speech.
    private var loudest = 0f

    private val callback = object : RecognitionListener {
        override fun onReadyForSpeech(params: Bundle?) {}
        override fun onBeginningOfSpeech() {}
        override fun onRmsChanged(rmsdB: Float) {
            // The recogniser already reports how loud the microphone is; keeping
            // the peak costs nothing and lets a quiet turn be treated as noise.
            if (rmsdB > loudest) loudest = rmsdB
        }
        override fun onBufferReceived(buffer: ByteArray?) {}
        override fun onEndOfSpeech() {}
        override fun onPartialResults(partialResults: Bundle?) {}
        override fun onEvent(eventType: Int, params: Bundle?) {}

        override fun onError(error: Int) {
            open = false
            when (error) {
                SpeechRecognizer.ERROR_NO_MATCH,
                SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> onQuiet()
                SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> onTrouble(
                    "The microphone is not allowed for this app, so nothing is listening. " +
                        "Allow the microphone in Android's settings for this app and try again."
                )
                else -> onTrouble(
                    "The phone's speech recogniser stopped (error " + error + "). " +
                        "Typing a command still works."
                )
            }
        }

        override fun onResults(results: Bundle?) {
            open = false
            val words = results
                ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                ?.firstOrNull()
            if (words.isNullOrBlank()) onQuiet() else onHeard(words, loudest)
        }
    }

    fun available(): Boolean = SpeechRecognizer.isRecognitionAvailable(context)

    /** Open the microphone. The caller must have silenced the voice first. */
    fun start() {
        if (open) return
        val engine = recognizer ?: SpeechRecognizer
            .createSpeechRecognizer(context)
            .also { created ->
                created.setRecognitionListener(callback)
                recognizer = created
            }
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(
                RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                RecognizerIntent.LANGUAGE_MODEL_FREE_FORM
            )
            // A turn ends when he stops talking, without him pressing anything.
            putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 1500)
            putExtra(
                RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS,
                1200
            )
        }
        open = true
        loudest = 0f
        engine.startListening(intent)
    }

    /** Stop listening, and let the words already spoken come back. */
    fun finishTurn() {
        if (!open) return
        open = false
        recognizer?.stopListening()
    }

    /** Close the microphone and forget what was being said. */
    fun cancel() {
        open = false
        recognizer?.cancel()
    }

    fun destroy() {
        open = false
        recognizer?.destroy()
        recognizer = null
    }
}
