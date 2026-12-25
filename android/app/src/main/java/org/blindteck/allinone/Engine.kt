package org.blindteck.allinone

import android.content.Context
import android.os.Handler
import android.os.Looper
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.util.concurrent.Executors

/** One answer from the brain, in the words the console would have shown. */
data class Reply(
    val ok: Boolean,
    val text: String,
    val spoken: String,
    val opened: String,
    val exit: Boolean,
)

/** What the settings screen shows. The key itself never crosses the bridge. */
data class Settings(
    val provider: String,
    val model: String,
    val baseUrl: String,
    val keySet: Boolean,
    val weight: String,
    val voice: String = "android",
    val voiceLanguage: String = "en",
    val chatterboxKeySet: Boolean = false,
)

/** Which voice the phone speaks with, and what it needs to work. */
data class VoiceInfo(
    val engine: String,
    val language: String,
    val languageName: String,
    val keySet: Boolean,
    val languages: List<Pair<String, String>>,
    val ratePer1000: Double,
    val localNote: String = "",
)

/** One answer, cut into the pieces the hosted voice accepts. */
data class VoicePlan(
    val ok: Boolean,
    val pieces: List<String>,
    val language: String,
    val characters: Int,
    val cost: Double,
    val keySet: Boolean,
    val url: String,
    val exaggeration: Double,
    val cfgScale: Double,
    val message: String,
)

/** One route to a model: a download here, or the provider's own name over an API. */
data class Route(val route: String, val provider: String, val name: String)

/** One model, exactly as the desktop catalogue describes it. */
data class Model(
    val key: String,
    val weight: String,
    val runs: String,
    val requirement: String,
    val routes: List<Route>,
    val routesLine: String,
    val weights: String,
    val apiNote: String = "",
)

/**
 * The one door between Kotlin and the Python package the app carries. Every
 * call runs on a worker thread and answers on the main thread, so a slow model
 * never freezes the screen and a screen reader never waits on the network.
 */
object Engine {
    private val worker = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())

    @Volatile private var module: PyObject? = null
    @Volatile var ready: Boolean = false
        private set
    @Volatile var version: String = ""
        private set

    fun start(context: Context, done: (String?) -> Unit) {
        if (ready) {
            main.post { done(null) }
            return
        }
        worker.execute {
            var problem: String? = null
            try {
                if (!Python.isStarted()) Python.start(AndroidPlatform(context.applicationContext))
                val m = Python.getInstance().getModule("androidbridge")
                val folder = File(context.filesDir, "assistant").absolutePath
                val info = JSONObject(m.callAttr("start", folder).toString())
                version = info.optString("version")
                module = m
                ready = true
            } catch (t: Throwable) {
                problem = t.message ?: t.toString()
            }
            val answer = problem
            main.post { done(answer) }
        }
    }

    fun run(line: String, done: (Reply) -> Unit) {
        val m = module
        if (m == null) {
            main.post { done(Reply(false, "The assistant is still starting.", "", "", false)) }
            return
        }
        worker.execute {
            val reply = try {
                val o = JSONObject(m.callAttr("run", line).toString())
                Reply(
                    ok = o.optBoolean("ok", false),
                    text = o.optString("text"),
                    spoken = o.optString("spoken"),
                    opened = o.optString("opened"),
                    exit = o.optBoolean("exit", false),
                )
            } catch (t: Throwable) {
                Reply(false, "That did not work: " + (t.message ?: "unknown error"), "", "", false)
            }
            main.post { done(reply) }
        }
    }

    fun settings(done: (Settings) -> Unit) {
        val m = module
        if (m == null) {
            main.post { done(Settings("", "", "", false, "light")) }
            return
        }
        worker.execute {
            val value = try {
                val o = JSONObject(m.callAttr("settings").toString())
                Settings(
                    provider = o.optString("provider"),
                    model = o.optString("model"),
                    baseUrl = o.optString("base_url"),
                    keySet = o.optBoolean("key_set"),
                    weight = o.optString("weight", "light"),
                    voice = o.optString("voice", "android"),
                    voiceLanguage = o.optString("voice_language", "en"),
                    chatterboxKeySet = o.optBoolean("chatterbox_key_set", false),
                )
            } catch (t: Throwable) {
                Settings("", "", "", false, "light")
            }
            main.post { done(value) }
        }
    }

    fun saveSettings(payload: String, done: (Boolean, String) -> Unit) {
        val m = module
        if (m == null) {
            main.post { done(false, "The assistant is still starting.") }
            return
        }
        worker.execute {
            val pair = try {
                val o = JSONObject(m.callAttr("save_settings", payload).toString())
                Pair(o.optBoolean("ok", false), o.optString("message"))
            } catch (t: Throwable) {
                Pair(false, "That did not work: " + (t.message ?: "unknown error"))
            }
            main.post { done(pair.first, pair.second) }
        }
    }

    fun models(done: (List<Model>, List<Pair<String, String>>) -> Unit) {
        val m = module
        if (m == null) {
            main.post { done(emptyList(), emptyList()) }
            return
        }
        worker.execute {
            val models = ArrayList<Model>()
            val providers = ArrayList<Pair<String, String>>()
            try {
                val o = JSONObject(m.callAttr("catalog").toString())
                val list = o.optJSONArray("models") ?: JSONArray()
                for (i in 0 until list.length()) {
                    val item = list.getJSONObject(i)
                    val routes = ArrayList<Route>()
                    val raw = item.optJSONArray("routes") ?: JSONArray()
                    for (j in 0 until raw.length()) {
                        val r = raw.getJSONObject(j)
                        routes.add(Route(r.optString("route"), r.optString("provider"), r.optString("name")))
                    }
                    models.add(
                        Model(
                            key = item.optString("key"),
                            weight = item.optString("weight"),
                            runs = item.optString("runs"),
                            requirement = item.optString("requirement"),
                            routes = routes,
                            routesLine = item.optString("routes_line"),
                            weights = item.optString("weights"),
                            apiNote = item.optString("api_note"),
                        )
                    )
                }
                val providerList = o.optJSONArray("providers") ?: JSONArray()
                for (i in 0 until providerList.length()) {
                    val p = providerList.getJSONObject(i)
                    providers.add(Pair(p.optString("id"), p.optString("description")))
                }
            } catch (t: Throwable) {
                // An empty list is honest: the screen says nothing could be read.
            }
            main.post { done(models, providers) }
        }
    }

    fun voice(done: (VoiceInfo) -> Unit) {
        val m = module
        if (m == null) {
            main.post { done(VoiceInfo("android", "en", "English", false, emptyList(), 0.025)) }
            return
        }
        worker.execute {
            val info = try {
                val o = JSONObject(m.callAttr("voice").toString())
                val languages = ArrayList<Pair<String, String>>()
                val list = o.optJSONArray("languages") ?: JSONArray()
                for (i in 0 until list.length()) {
                    val item = list.getJSONObject(i)
                    languages.add(Pair(item.optString("code"), item.optString("name")))
                }
                VoiceInfo(
                    engine = o.optString("engine", "android"),
                    language = o.optString("language", "en"),
                    languageName = o.optString("language_name", "English"),
                    keySet = o.optBoolean("key_set", false),
                    languages = languages,
                    ratePer1000 = o.optDouble("rate_per_1000", 0.025),
                    localNote = o.optString("local_note"),
                )
            } catch (t: Throwable) {
                VoiceInfo("android", "en", "English", false, emptyList(), 0.025)
            }
            main.post { done(info) }
        }
    }

    fun voicePlan(text: String, done: (VoicePlan) -> Unit) {
        val m = module
        val empty = VoicePlan(false, emptyList(), "english", 0, 0.0, false, "", 0.5, 0.5,
            "The assistant is still starting.")
        if (m == null) {
            main.post { done(empty) }
            return
        }
        worker.execute {
            val plan = try {
                val o = JSONObject(m.callAttr("voice_plan", text).toString())
                val pieces = ArrayList<String>()
                val list = o.optJSONArray("pieces") ?: JSONArray()
                for (i in 0 until list.length()) pieces.add(list.getString(i))
                VoicePlan(
                    ok = o.optBoolean("ok", false),
                    pieces = pieces,
                    language = o.optString("language", "english"),
                    characters = o.optInt("characters", 0),
                    cost = o.optDouble("cost", 0.0),
                    keySet = o.optBoolean("key_set", false),
                    url = o.optString("url"),
                    exaggeration = o.optDouble("exaggeration", 0.5),
                    cfgScale = o.optDouble("cfg_scale", 0.5),
                    message = o.optString("message"),
                )
            } catch (t: Throwable) {
                empty
            }
            main.post { done(plan) }
        }
    }

    fun voiceKey(done: (String) -> Unit) {
        val m = module
        if (m == null) {
            main.post { done("") }
            return
        }
        worker.execute {
            val key = try {
                JSONObject(m.callAttr("voice_key").toString()).optString("key")
            } catch (t: Throwable) {
                ""
            }
            main.post { done(key) }
        }
    }

    /** Hand the phone's place, or the reason there is none, to the assistant. */
    fun setHere(payload: String, done: (String) -> Unit) {
        val m = module
        if (m == null) {
            main.post { done("") }
            return
        }
        worker.execute {
            val source = try {
                JSONObject(m.callAttr("set_here", payload).toString()).optString("source")
            } catch (t: Throwable) {
                ""
            }
            main.post { done(source) }
        }
    }

    /**
     * Does this sentence reach a command, and which one? The same chain a run
     * uses, so a dictated line is checked the way it will be run.
     */
    fun checkLine(line: String, done: (Boolean, String, String) -> Unit) {
        val m = module
        if (m == null) {
            main.post { done(false, "", line) }
            return
        }
        worker.execute {
            var maps = false
            var command = ""
            var rebuilt = line
            try {
                val o = JSONObject(m.callAttr("check_line", line).toString())
                maps = o.optBoolean("maps", false)
                command = o.optString("command")
                rebuilt = o.optString("line", line)
            } catch (t: Throwable) {
                maps = false
            }
            main.post { done(maps, command, rebuilt) }
        }
    }

    fun limits(done: (List<String>) -> Unit) {
        val m = module
        if (m == null) {
            main.post { done(emptyList()) }
            return
        }
        worker.execute {
            val lines = ArrayList<String>()
            try {
                val array = JSONArray(m.callAttr("limits").toString())
                for (i in 0 until array.length()) lines.add(array.getString(i))
            } catch (t: Throwable) {
                // Nothing to add; the screen shows its own sentence.
            }
            main.post { done(lines) }
        }
    }
}
