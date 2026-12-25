package org.blindteck.allinone

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.location.Geocoder
import android.location.Location
import android.location.LocationManager
import android.os.Build
import android.os.CancellationSignal
import android.os.Handler
import android.os.Looper
import android.util.Log
import androidx.core.content.ContextCompat
import java.util.Locale

/**
 * The phone's own place, worked out here because only Android can ask for it.
 *
 * The assistant used to send an empty place to the weather service, which then
 * guessed from the network address and named a town he is not in. So the phone
 * finds a real fix, names the district from it, and hands both to the assistant,
 * which asks the weather for those coordinates and says which place it used.
 *
 * When there is no fix the reason is sent instead - permission refused, location
 * switched off, or no answer in time - so the assistant can say plainly that it
 * fell back rather than answering confidently about the wrong place.
 */
object Here {
    private const val WAIT_MILLIS = 8000L
    private val main = Handler(Looper.getMainLooper())

    fun allowed(context: Context): Boolean =
        ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED

    /**
     * Find the place and tell the assistant. [done] is called on the main thread
     * with the reason that was sent: "fix", "denied", "off", "timeout" or "none".
     */
    fun refresh(context: Context, done: ((String) -> Unit)? = null) {
        val app = context.applicationContext
        if (!allowed(app)) {
            send(app, "denied", done)
            return
        }
        val manager = app.getSystemService(Context.LOCATION_SERVICE) as? LocationManager
        if (manager == null) {
            send(app, "none", done)
            return
        }
        val enabled = try {
            manager.isProviderEnabled(LocationManager.GPS_PROVIDER) ||
                manager.isProviderEnabled(LocationManager.NETWORK_PROVIDER)
        } catch (t: Throwable) {
            false
        }
        if (!enabled) {
            send(app, "off", done)
            return
        }
        val known = lastKnown(manager)
        if (known != null) {
            describeAndSend(app, known, done)
            return
        }
        askOnce(app, manager, done)
    }

    private fun lastKnown(manager: LocationManager): Location? {
        for (provider in listOf(LocationManager.NETWORK_PROVIDER, LocationManager.GPS_PROVIDER)) {
            try {
                val found = manager.getLastKnownLocation(provider)
                if (found != null) return found
            } catch (t: Throwable) {
                // A provider that refuses is simply skipped; another may answer.
            }
        }
        return null
    }

    private fun askOnce(app: Context, manager: LocationManager, done: ((String) -> Unit)?) {
        var answered = false
        fun finish(location: Location?) {
            if (answered) return
            answered = true
            if (location == null) {
                send(app, "timeout", done)
            } else {
                describeAndSend(app, location, done)
            }
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                manager.getCurrentLocation(
                    LocationManager.NETWORK_PROVIDER,
                    CancellationSignal(),
                    app.mainExecutor,
                ) { location -> finish(location) }
            } else {
                @Suppress("DEPRECATION")
                manager.requestSingleUpdate(LocationManager.NETWORK_PROVIDER, { location ->
                    finish(location)
                }, Looper.getMainLooper())
            }
        } catch (t: Throwable) {
            finish(null)
            return
        }
        main.postDelayed({ finish(null) }, WAIT_MILLIS)
    }

    private fun describeAndSend(app: Context, location: Location, done: ((String) -> Unit)?) {
        val label = nameOf(app, location)
        val payload = org.json.JSONObject()
            .put("lat", location.latitude)
            .put("lon", location.longitude)
            .put("label", label)
            .put("source", "fix")
            .toString()
        Engine.setHere(payload) { sent ->
            main.post { done?.invoke(if (sent.isBlank()) "fix" else sent) }
        }
    }

    /** The town and the district, in the words a person would use for them. */
    private fun nameOf(app: Context, location: Location): String {
        try {
            val geocoder = Geocoder(app, Locale.getDefault())
            @Suppress("DEPRECATION")
            val found = geocoder.getFromLocation(location.latitude, location.longitude, 1)
            val address = found?.firstOrNull()
            if (address != null) {
                val town = address.locality ?: address.subAdminArea ?: address.adminArea
                val district = address.subAdminArea ?: address.adminArea
                val parts = listOfNotNull(town, district).distinct()
                if (parts.isNotEmpty()) return parts.joinToString(", ")
            }
        } catch (t: Throwable) {
            Log.d("allinone", "the place could not be named: " + (t.message ?: "no reason given"))
        }
        return ""
    }

    private fun send(app: Context, source: String, done: ((String) -> Unit)?) {
        val payload = org.json.JSONObject().put("source", source).toString()
        Engine.setHere(payload) { sent ->
            main.post { done?.invoke(if (sent.isBlank()) source else sent) }
        }
    }
}
