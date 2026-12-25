package org.blindteck.allinone.ui

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.speech.RecognizerIntent
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import org.blindteck.allinone.Beep
import org.blindteck.allinone.Engine
import org.blindteck.allinone.Here
import org.blindteck.allinone.Listener
import org.blindteck.allinone.Model
import org.blindteck.allinone.Reply
import org.blindteck.allinone.Voice
import org.json.JSONObject

/** What ends the conversation loop when it is said on its own. */
private val STOP_WORDS = setOf(
    "stop", "stop listening", "exit", "quit", "close", "band karo", "bas", "ruko", "chup",
)

private fun isStop(words: String): Boolean =
    STOP_WORDS.contains(words.trim().lowercase().trim('.', '!', ',', '?'))

private enum class Screen { Chat, Settings, Models, Help, Feedback, Privacy, Limits }

/**
 * The whole app. One screen at a time, each a plain column of words, so the
 * reading order a screen reader follows is the order the eye would.
 */
@Composable
fun AioRoot() {
    val context = LocalContext.current
    var screenName by rememberSaveable { mutableStateOf(Screen.Chat.name) }
    val screen = Screen.valueOf(screenName)

    var ready by remember { mutableStateOf(Engine.ready) }
    var version by remember { mutableStateOf(Engine.version) }
    var problem by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) {
        Engine.start(context) { error ->
            problem = error
            ready = Engine.ready
            version = Engine.version
            // Which voice to speak with is a setting the engine reads, so it is
            // asked for once the engine is up rather than guessed here.
            if (error == null) {
                Voice.start(context)
                // The phone's own place, worked out once at start when it is
                // allowed, so the first weather question already has it.
                if (Here.allowed(context)) Here.refresh(context) { }
            }
        }
    }

    Surface(modifier = Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
        when (screen) {
            Screen.Chat -> ChatScreen(
                ready = ready,
                version = version,
                problem = problem,
                onSettings = { screenName = Screen.Settings.name },
                onModels = { screenName = Screen.Models.name },
                onHelp = { screenName = Screen.Help.name },
            )
            Screen.Settings -> SettingsScreen(
                onBack = { screenName = Screen.Chat.name },
                onModels = { screenName = Screen.Models.name },
                onLimits = { screenName = Screen.Limits.name },
                onFeedback = { screenName = Screen.Feedback.name },
                onPrivacy = { screenName = Screen.Privacy.name },
            )
            Screen.Models -> ModelsScreen(onBack = { screenName = Screen.Settings.name })
            Screen.Help -> CommandScreen(
                title = "Help",
                command = "help",
                onBack = { screenName = Screen.Chat.name },
            )
            Screen.Feedback -> CommandScreen(
                title = "Help and feedback",
                command = "feedback",
                onBack = { screenName = Screen.Settings.name },
            )
            Screen.Privacy -> CommandScreen(
                title = "Privacy policy",
                command = "privacy",
                onBack = { screenName = Screen.Settings.name },
            )
            Screen.Limits -> LimitsScreen(onBack = { screenName = Screen.Settings.name })
        }
    }
}

/** A dollar amount in his terms: 0.025 dollars, or 0.04 dollars for a round one. */
private fun money(value: Double, places: Int = 3): String {
    val text = String.format(java.util.Locale.US, "%." + places + "f", value)
    return text + " dollars"
}

@Composable
private fun Heading(text: String) {
    Text(
        text = text,
        style = MaterialTheme.typography.titleLarge,
        modifier = Modifier.semantics { heading() },
    )
}

@Composable
private fun ChatScreen(
    ready: Boolean,
    version: String,
    problem: String?,
    onSettings: () -> Unit,
    onModels: () -> Unit,
    onHelp: () -> Unit,
) {
    val context = LocalContext.current
    var command by rememberSaveable { mutableStateOf("") }
    var answer by rememberSaveable { mutableStateOf("") }
    var transcript by rememberSaveable { mutableStateOf("") }
    var working by remember { mutableStateOf(false) }
    var readAloud by rememberSaveable { mutableStateOf(false) }
    var audioSpeaking by remember { mutableStateOf(false) }
    // True when the words in the field came from dictation, so the answer can
    // say "corrected" the way the desktop does.
    var fromDictation by remember { mutableStateOf(false) }
    // The permission prompt lives further down the screen than the code that
    // needs it, so it is reached through a holder rather than by moving the
    // Compose declaration out of order.
    val askLocationRef = remember { mutableStateOf<((String) -> Unit)?>(null) }
    var misses by remember { mutableStateOf(0) }
    var status by rememberSaveable { mutableStateOf("") }
    var conversing by rememberSaveable { mutableStateOf(false) }

    // The loop outlives a recomposition, so the ears and the runner are held
    // in state rather than recreated on every keystroke.
    val ears = remember { mutableStateOf<Listener?>(null) }
    val runner = remember { mutableStateOf<(String) -> Unit>({}) }

    fun invite() {
        if (!conversing) return
        status = "I am listening."
        // The cue is said with the microphone still shut, and the microphone
        // opens only when the voice has finished, so nothing talks into it.
        Voice.say("Tell me, I am listening.") {
            if (!conversing) return@say
            Voice.hold()
            ears.value?.start()
        }
    }

    fun closeConversation(said: String) {
        conversing = false
        ears.value?.cancel()
        Voice.release()
        if (said.isNotBlank()) {
            status = said
            Voice.say(said)
        }
    }

    fun runChecked(text: String) {
        Engine.run(text) { reply: Reply ->
            working = false
            answer = reply.text.ifBlank { reply.spoken }
            transcript = (transcript + "You: " + text + "\n\nAssistant: " + answer + "\n\n").trim()
            command = ""
            fromDictation = false
            status = if (reply.ok) "" else "That did not work."
            if (reply.opened.isNotBlank()) {
                try {
                    context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(reply.opened)))
                } catch (t: Throwable) {
                    status = "The page could not be opened: " + (t.message ?: "no browser answered")
                }
            }
            val spoken = reply.spoken.ifBlank { reply.text }
            if (readAloud && spoken.isNotBlank()) {
                // The answer, then straight back to listening: no button between turns.
                // A hosted voice is heard, not read: the screen reader stays quiet
                // so the answer is not said twice at once.
                if (Voice.hosted()) audioSpeaking = true
                Voice.say(spoken) {
                    audioSpeaking = false
                    invite()
                }
            } else {
                invite()
            }
        }
    }

    fun runLine(line: String) {
        val text = line.trim()
        if (text.isEmpty() || working) return
        working = true
        status = "Working."
        // What was said is checked before it is run, the same way it will be run.
        // A transcript that reaches no command is not run at all, and a good one
        // is confirmed with one word rather than a paragraph.
        Engine.checkLine(text) { maps, commandName, rebuilt ->
            if (!maps) {
                working = false
                misses += 1
                if (fromDictation) {
                    status = "I did not understand that. The words are still in the box; " +
                        "correct them and press Send again."
                    Voice.say("I did not understand that. Correct it and press Send.")
                } else if (misses <= 1) {
                    status = "I did not understand that."
                    Voice.say("I did not understand that.")
                } else {
                    status = "I did not understand that."
                }
                return@checkLine
            }
            misses = 0
            if (fromDictation) Voice.say("corrected")
            val wanted = rebuilt.ifBlank { text }
            if (commandName == "weather") {
                // The weather is asked about the phone's own place, and the answer
                // says which place that was, or why it had to fall back.
                if (!Here.allowed(context)) {
                    Voice.say("To answer the weather for your own district, allow location " +
                        "for this app.")
                    askLocationRef.value?.invoke(Manifest.permission.ACCESS_COARSE_LOCATION)
                }
                Here.refresh(context) { runChecked(wanted) }
            } else {
                runChecked(wanted)
            }
        }
    }

    SideEffect { runner.value = { line: String -> runLine(line) } }

    LaunchedEffect(Unit) {
        if (ears.value == null) {
            ears.value = Listener(
                context = context,
                onHeard = { words, level ->
                    Voice.release()
                    val said = words.trim()
                    if (isStop(said)) {
                        closeConversation("Closed. Nothing is listening now.")
                    } else if (said.isNotEmpty()) {
                        // A turn that reaches no command is noise: nothing is said
                        // and the microphone simply opens again. A turn too quiet to
                        // be speech is treated the same way, whatever it looked like
                        // to the recogniser.
                        if (level < -2f && !conversing) {
                            status = "I did not hear anything."
                        } else {
                            command = said
                            runner.value(said)
                        }
                    }
                },
                onQuiet = {
                    if (conversing) {
                        closeConversation("I did not hear anything, so the microphone is closed.")
                    } else {
                        status = "I did not hear anything."
                    }
                },
                onTrouble = { said -> closeConversation(said) },
            )
        }
    }

    DisposableEffect(Unit) {
        onDispose {
            conversing = false
            ears.value?.destroy()
            ears.value = null
            Voice.release()
        }
    }

    val askMicrophone = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            conversing = true
            invite()
        } else {
            conversing = false
            status = "The microphone is not allowed for this app, so the conversation cannot " +
                "start. Typing and Dictate still work."
            Voice.say(status)
        }
    }

    val askLocation = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        // Either way the place is worked out again: a grant gives a fix, a refusal
        // sends the reason, and the answer says which place was used.
        if (granted) Here.refresh(context) { } else Here.refresh(context) { }
    }

    SideEffect { askLocationRef.value = { permission -> askLocation.launch(permission) } }

    val dictate = rememberLauncherForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        // The microphone is closed again, so the voice may speak.
        Voice.release()
        val words = result.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
        if (!words.isNullOrBlank()) {
            command = words
            fromDictation = true
            // One beep, then one word. The words themselves go into the field and
            // are not announced, so the screen reader does not read the screen back.
            Beep.once()
            Voice.say("dictated")
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp)
            .verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Heading("All-in-One Assistant Pro")
        Text(
            text = if (version.isBlank()) "On the phone" else "Version " + version + ", on the phone",
            style = MaterialTheme.typography.bodyMedium,
        )
        if (problem != null) {
            Text(
                text = "The assistant did not start: " + problem +
                    ". Close the app and open it again. If it says the same thing, the " +
                    "details are in the app's own storage and nothing was changed.",
                style = MaterialTheme.typography.bodyLarge,
                color = MaterialTheme.colorScheme.error,
            )
        }
        if (!ready && problem == null) {
            Text(text = "Starting the assistant.", style = MaterialTheme.typography.bodyLarge)
        }

        Row(
            modifier = Modifier
                .fillMaxWidth()
                .toggleable(
                    value = conversing,
                    role = Role.Checkbox,
                    onValueChange = { wanted ->
                        if (wanted) {
                            val allowed = ContextCompat.checkSelfPermission(
                                context, Manifest.permission.RECORD_AUDIO
                            ) == PackageManager.PERMISSION_GRANTED
                            if (allowed) {
                                conversing = true
                                invite()
                            } else {
                                askMicrophone.launch(Manifest.permission.RECORD_AUDIO)
                            }
                        } else {
                            closeConversation("Closed. Nothing is listening now.")
                        }
                    },
                )
                .heightIn(min = 48.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Checkbox(checked = conversing, onCheckedChange = null)
            Spacer(Modifier.width(8.dp))
            Text("Conversation, a turn after a turn", style = MaterialTheme.typography.bodyLarge)
        }
        Text(
            text = "It says it is listening, listens without saying anything, answers, and then " +
                "invites the next turn by itself. Say stop to close it.",
            style = MaterialTheme.typography.bodyMedium,
        )

        OutlinedTextField(
            value = command,
            onValueChange = { command = it },
            label = { Text("Command") },
            placeholder = { Text("Type a command, for example: time") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Go),
            keyboardActions = KeyboardActions(onGo = { runLine(command) }),
        )

        Button(
            onClick = { runLine(command) },
            enabled = ready && !working,
            modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp),
        ) { Text(if (working) "Working" else "Run") }

        Button(
            onClick = {
                val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    putExtra(RecognizerIntent.EXTRA_PROMPT, "Say a command")
                }
                // Silent while listening: the voice stops before the microphone
                // opens and comes back once the words are in the field.
                Voice.hold()
                try {
                    dictate.launch(intent)
                } catch (t: Throwable) {
                    Voice.release()
                    status = "This phone has no speech recogniser set up, so typing is the way in."
                }
            },
            enabled = ready,
            modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp),
        ) { Text("Dictate one command") }

        Row(
            modifier = Modifier
                .fillMaxWidth()
                .toggleable(value = readAloud, role = Role.Checkbox, onValueChange = { readAloud = it })
                .heightIn(min = 48.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Checkbox(checked = readAloud, onCheckedChange = null)
            Spacer(Modifier.width(8.dp))
            Text("Read answers aloud", style = MaterialTheme.typography.bodyLarge)
        }

        Button(
            onClick = {
                if (Voice.hosted()) audioSpeaking = true
                Voice.say(answer) { audioSpeaking = false }
            },
            enabled = answer.isNotBlank(),
            modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp),
        ) { Text("Speak answer") }

        Text(text = "Answer", style = MaterialTheme.typography.titleMedium)
        Text(
            text = answer.ifBlank { "Nothing yet. Type a command and press Run." },
            style = MaterialTheme.typography.bodyLarge,
            modifier = Modifier
                .fillMaxWidth()
                .semantics { if (!audioSpeaking) liveRegion = LiveRegionMode.Polite },
        )

        if (status.isNotBlank()) {
            // Not a live region: the voice says the one word that matters, and a
            // live region here would read the whole line back over it.
            Text(
                text = status,
                style = MaterialTheme.typography.bodyMedium,
            )
        }

        HorizontalDivider()

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            OutlinedButton(onClick = onHelp, modifier = Modifier.heightIn(min = 48.dp)) { Text("Help") }
            OutlinedButton(onClick = onModels, modifier = Modifier.heightIn(min = 48.dp)) { Text("Models") }
            OutlinedButton(onClick = onSettings, modifier = Modifier.heightIn(min = 48.dp)) { Text("Settings") }
        }

        Button(
            onClick = {
                transcript = ""
                answer = ""
                status = "Cleared."
            },
            modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp),
        ) { Text("Clear") }

        if (transcript.isNotBlank()) {
            HorizontalDivider()
            Text(text = "Conversation", style = MaterialTheme.typography.titleMedium)
            Text(text = transcript, style = MaterialTheme.typography.bodyMedium)
        }
    }
}

@Composable
private fun SettingsScreen(
    onBack: () -> Unit,
    onModels: () -> Unit,
    onLimits: () -> Unit,
    onFeedback: () -> Unit,
    onPrivacy: () -> Unit,
) {
    var provider by rememberSaveable { mutableStateOf("") }
    var model by rememberSaveable { mutableStateOf("") }
    var baseUrl by rememberSaveable { mutableStateOf("") }
    var key by rememberSaveable { mutableStateOf("") }
    var keySet by rememberSaveable { mutableStateOf(false) }
    var message by rememberSaveable { mutableStateOf("") }
    var providers by remember { mutableStateOf(emptyList<Pair<String, String>>()) }
    var voice by rememberSaveable { mutableStateOf("android") }
    var voiceLanguage by rememberSaveable { mutableStateOf("en") }
    var chatterboxKey by rememberSaveable { mutableStateOf("") }
    var chatterboxKeySet by rememberSaveable { mutableStateOf(false) }
    var languages by remember { mutableStateOf(emptyList<Pair<String, String>>()) }
    var rate by remember { mutableStateOf(0.025) }
    var localNote by rememberSaveable { mutableStateOf("") }

    LaunchedEffect(Unit) {
        Engine.settings { current ->
            provider = current.provider
            model = current.model
            baseUrl = current.baseUrl
            keySet = current.keySet
            voice = current.voice
            voiceLanguage = current.voiceLanguage
            chatterboxKeySet = current.chatterboxKeySet
        }
        Engine.voice { info ->
            languages = info.languages
            rate = info.ratePer1000
            localNote = info.localNote
            if (voiceLanguage.isBlank()) voiceLanguage = info.language
        }
        Engine.models { _, names -> providers = names }
    }

    Column(
        modifier = Modifier.fillMaxSize().padding(16.dp).verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Heading("Settings")
        Text(
            text = if (keySet) "A key is saved for the chosen provider." else "No key is saved yet.",
            style = MaterialTheme.typography.bodyLarge,
        )

        Text(text = "Where the model runs", style = MaterialTheme.typography.titleMedium)
        providers.forEach { entry ->
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .selectable(
                        selected = provider == entry.first,
                        role = Role.RadioButton,
                        onClick = { provider = entry.first },
                    )
                    .heightIn(min = 48.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                RadioButton(selected = provider == entry.first, onClick = null)
                Spacer(Modifier.width(8.dp))
                Text(text = entry.first + ": " + entry.second, style = MaterialTheme.typography.bodyMedium)
            }
        }

        OutlinedTextField(
            value = model,
            onValueChange = { model = it },
            label = { Text("Model name") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
        )
        OutlinedTextField(
            value = baseUrl,
            onValueChange = { baseUrl = it },
            label = { Text("Address, only for a gateway of your own") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
        )
        OutlinedTextField(
            value = key,
            onValueChange = { key = it },
            label = { Text("API key") },
            singleLine = true,
            visualTransformation = PasswordVisualTransformation(),
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
            modifier = Modifier.fillMaxWidth(),
        )

        HorizontalDivider()
        Text(text = "The voice", style = MaterialTheme.typography.titleMedium)
        Text(
            text = "This phone's own voice speaks at once and sends nothing anywhere. " +
                "Chatterbox over the internet sounds like the Chatterbox voice on the " +
                "computer, and the answer is sent to fal.ai to be spoken.",
            style = MaterialTheme.typography.bodyMedium,
        )
        listOf(
            "android" to "This phone's own voice",
            "chatterbox-api" to "Chatterbox over the internet, paid per character",
            "chatterbox" to "Chatterbox downloaded to the phone - cannot run on a phone",
        ).forEach { entry ->
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .selectable(
                        selected = voice == entry.first,
                        role = Role.RadioButton,
                        onClick = {
                            if (entry.first == "chatterbox") {
                                // Offered like the other two, and honest about
                                // itself: it cannot run here, so the choice stays
                                // where it was and the reason is said plainly.
                                message = if (localNote.isNotBlank()) {
                                    localNote
                                } else {
                                    "Chatterbox downloaded to the phone cannot run here: it " +
                                        "needs PyTorch and about 3.2 GB of weights. The phone's " +
                                        "own voice stays in place."
                                }
                            } else {
                                voice = entry.first
                                message = ""
                            }
                        },
                    )
                    .heightIn(min = 48.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                RadioButton(selected = voice == entry.first, onClick = null)
                Spacer(Modifier.width(8.dp))
                Text(text = entry.second, style = MaterialTheme.typography.bodyMedium)
            }
        }
        if (localNote.isNotBlank()) {
            Text(
                text = localNote,
                style = MaterialTheme.typography.bodyMedium,
            )
        }

        if (voice == "chatterbox-api") {
            Text(
                text = "It is paid by the character: " + money(rate) + " for a thousand. " +
                    "A long answer of fifteen hundred characters costs about " +
                    money(rate * 1.5, 2) + ". Nothing is spent unless you choose this voice.",
                style = MaterialTheme.typography.bodyMedium,
            )
            Text(
                text = if (chatterboxKeySet) {
                    "A Chatterbox key is saved."
                } else {
                    "No Chatterbox key is saved yet. Get one at fal.ai and put it here."
                },
                style = MaterialTheme.typography.bodyMedium,
            )
            OutlinedTextField(
                value = chatterboxKey,
                onValueChange = { chatterboxKey = it },
                label = { Text("Chatterbox key from fal.ai") },
                singleLine = true,
                visualTransformation = PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                modifier = Modifier.fillMaxWidth(),
            )
            Text(text = "The language it speaks", style = MaterialTheme.typography.titleSmall)
            languages.forEach { entry ->
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .selectable(
                            selected = voiceLanguage == entry.first,
                            role = Role.RadioButton,
                            onClick = { voiceLanguage = entry.first },
                        )
                        .heightIn(min = 48.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    RadioButton(selected = voiceLanguage == entry.first, onClick = null)
                    Spacer(Modifier.width(8.dp))
                    Text(text = entry.second, style = MaterialTheme.typography.bodyMedium)
                }
            }
        }

        Button(
            onClick = {
                val payload = JSONObject()
                payload.put("provider", provider)
                payload.put("model", model)
                payload.put("base_url", baseUrl)
                if (key.isNotBlank()) payload.put("key", key)
                payload.put("voice", voice)
                payload.put("voice_language", voiceLanguage)
                if (chatterboxKey.isNotBlank()) payload.put("chatterbox_key", chatterboxKey)
                Engine.saveSettings(payload.toString()) { ok, said ->
                    message = said
                    if (ok) {
                        keySet = keySet || key.isNotBlank()
                        key = ""
                        chatterboxKeySet = chatterboxKeySet || chatterboxKey.isNotBlank()
                        chatterboxKey = ""
                        // The engine reads the voice setting, so it is told the
                        // change now rather than at the next launch.
                        Voice.refresh()
                    }
                }
            },
            modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp),
        ) { Text("Save") }

        if (message.isNotBlank()) {
            Text(
                text = message,
                style = MaterialTheme.typography.bodyLarge,
                modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite },
            )
        }

        OutlinedButton(onClick = onModels, modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp)) {
            Text("Every model, and both routes")
        }
        OutlinedButton(onClick = onFeedback, modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp)) {
            Text("Help and feedback")
        }
        OutlinedButton(onClick = onPrivacy, modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp)) {
            Text("Privacy policy")
        }
        OutlinedButton(onClick = onLimits, modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp)) {
            Text("What the phone cannot do")
        }
        Button(onClick = onBack, modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp)) { Text("Back") }
    }
}

@Composable
private fun ModelsScreen(onBack: () -> Unit) {
    var models by remember { mutableStateOf(emptyList<Model>()) }
    var message by rememberSaveable { mutableStateOf("") }
    var loading by remember { mutableStateOf(true) }

    LaunchedEffect(Unit) {
        Engine.models { list, _ ->
            models = list
            loading = false
        }
    }

    Column(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Heading("Models")
        Text(
            text = "Every model the desktop app knows, with the same routes it offers: a " +
                "download where that is possible, the provider's own name over an API, or both.",
            style = MaterialTheme.typography.bodyMedium,
        )
        if (message.isNotBlank()) {
            Text(
                text = message,
                style = MaterialTheme.typography.bodyLarge,
                modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite },
            )
        }
        if (loading) {
            Text("Reading the model list.", style = MaterialTheme.typography.bodyLarge)
        }
        LazyColumn(modifier = Modifier.weight(1f)) {
            itemsIndexed(models) { _, item ->
                Column(modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp)) {
                    Text(text = item.key, style = MaterialTheme.typography.titleMedium)
                    Text(text = item.requirement, style = MaterialTheme.typography.bodyMedium)
                    Text(text = item.routesLine, style = MaterialTheme.typography.bodyMedium)
                    if (item.weights.isNotBlank()) {
                        Text(text = item.weights, style = MaterialTheme.typography.bodyMedium)
                    }
                    if (item.apiNote.isNotBlank()) {
                        // Said in the row itself, so the API route is never
                        // mistaken for the copy that runs on the phone.
                        Text(text = item.apiNote, style = MaterialTheme.typography.bodyMedium)
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        if (item.routes.any { it.route == "download" }) {
                            OutlinedButton(
                                onClick = {
                                    Engine.run("use download " + item.key) { reply ->
                                        message = reply.text
                                    }
                                },
                                modifier = Modifier.heightIn(min = 48.dp),
                            ) { Text("Use the download") }
                        }
                        val apiRoute = item.routes.firstOrNull { it.route == "api" }
                        if (apiRoute != null) {
                            Button(
                                onClick = {
                                    // The row's own name: when the API route is a
                                    // stand-in, the bridge switches to the model it
                                    // names and says which one that is.
                                    Engine.run("use api " + item.key) { reply ->
                                        message = reply.text
                                    }
                                },
                                modifier = Modifier.heightIn(min = 48.dp),
                            ) { Text("Use the API") }
                        }
                    }
                    HorizontalDivider()
                }
            }
        }
        Button(onClick = onBack, modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp)) { Text("Back") }
    }
}

/** Any screen that is one command's answer, in full: help, feedback, privacy. */
@Composable
private fun CommandScreen(title: String, command: String, onBack: () -> Unit) {
    var text by remember { mutableStateOf("Reading " + title.lowercase() + ".") }
    LaunchedEffect(command) {
        Engine.run(command) { reply -> text = reply.text.ifBlank { reply.spoken } }
    }
    Column(
        modifier = Modifier.fillMaxSize().padding(16.dp).verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Heading(title)
        Text(text = text, style = MaterialTheme.typography.bodyMedium)
        Button(onClick = onBack, modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp)) { Text("Back") }
    }
}

@Composable
private fun LimitsScreen(onBack: () -> Unit) {
    var lines by remember { mutableStateOf(emptyList<String>()) }
    LaunchedEffect(Unit) {
        Engine.limits { found -> lines = found }
    }
    Column(
        modifier = Modifier.fillMaxSize().padding(16.dp).verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Heading("What the phone cannot do")
        Text(
            text = "Everything the desktop app can do, this app can do, with these exceptions, " +
                "said plainly instead of hidden behind a control that does nothing:",
            style = MaterialTheme.typography.bodyLarge,
        )
        lines.forEach { line ->
            Text(text = line, style = MaterialTheme.typography.bodyMedium)
        }
        Button(onClick = onBack, modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp)) { Text("Back") }
    }
}
