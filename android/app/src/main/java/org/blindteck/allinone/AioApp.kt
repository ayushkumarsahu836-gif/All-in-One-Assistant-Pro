package org.blindteck.allinone

import android.app.Application

/**
 * The app itself. The brain is started once, here, so the first screen never
 * waits for Python to wake up twice.
 */
class AioApp : Application() {
    override fun onCreate() {
        super.onCreate()
        Engine.start(this) { /* the screen shows the problem if there is one */ }
    }
}
