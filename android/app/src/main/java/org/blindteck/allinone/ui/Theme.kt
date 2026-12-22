package org.blindteck.allinone.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

/**
 * Big type and strong contrast, on purpose. This app is read by ear, and a
 * large, plain screen also helps anyone with partial sight. Every size here is
 * in sp, so the phone's own font-size setting still wins.
 */
private val Dark = darkColorScheme(
    primary = Color(0xFF9EC1FF),
    onPrimary = Color(0xFF00224A),
    background = Color(0xFF101014),
    surface = Color(0xFF101014),
    onBackground = Color(0xFFF2F3F7),
    onSurface = Color(0xFFF2F3F7),
)

private val Light = lightColorScheme(
    primary = Color(0xFF0B3D91),
    onPrimary = Color.White,
    background = Color.White,
    surface = Color.White,
    onBackground = Color(0xFF111114),
    onSurface = Color(0xFF111114),
)

private val Big = Typography(
    titleLarge = TextStyle(fontSize = 26.sp, lineHeight = 34.sp, fontWeight = FontWeight.SemiBold),
    titleMedium = TextStyle(fontSize = 21.sp, lineHeight = 28.sp, fontWeight = FontWeight.SemiBold),
    bodyLarge = TextStyle(fontSize = 19.sp, lineHeight = 28.sp),
    bodyMedium = TextStyle(fontSize = 17.sp, lineHeight = 25.sp),
    labelLarge = TextStyle(fontSize = 18.sp, fontWeight = FontWeight.Medium),
)

@Composable
fun AioTheme(dark: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = if (dark) Dark else Light,
        typography = Big,
        content = content,
    )
}
