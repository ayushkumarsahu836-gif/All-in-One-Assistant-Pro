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
