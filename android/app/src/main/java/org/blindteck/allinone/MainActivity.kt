package org.blindteck.allinone

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import org.blindteck.allinone.ui.AioRoot
import org.blindteck.allinone.ui.AioTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Talk.start(this)
        setContent {
            AioTheme {
                AioRoot()
            }
        }
    }

    override fun onDestroy() {
        Talk.stop()
        super.onDestroy()
    }
}
