package com.example.gesturecamera.p9b56714c.settings

import android.content.Context
import android.content.SharedPreferences
import android.util.Log
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.snapshotFlow
import com.example.gesturecamera.p9b56714c.AppState
import com.example.gesturecamera.p9b56714c.ProSettings
import com.example.gesturecamera.p9b56714c.RectAspect
import com.example.gesturecamera.p9b56714c.card.CardSettings
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.drop

private const val TAG = "GestureCam"

/** The persisted part of [AppState]. The capture mode is not persisted: every launch starts in 手势. */
private data class PersistedSettings(val lockLevel: Boolean, val rectAspect: RectAspect, val pro: ProSettings)

/**
 * Settings persistence in SharedPreferences (a handful of scalar values read once at start-up;
 * DataStore's async flow would leave the first frames on defaults). [init] loads into [AppState]
 * before any container composes; [SettingsAutoSave] writes every later change.
 */
object SettingsStore {
    private const val FILE = "settings"
    private var prefs: SharedPreferences? = null

    fun init(context: Context) {
        if (prefs != null) return
        val p = context.getSharedPreferences(FILE, Context.MODE_PRIVATE).also { prefs = it }
        val defaults = ProSettings()
        AppState.lockLevel = p.getBoolean("lockLevel", false)
        AppState.rectAspect = enumOr(p.getString("rectAspect", null), RectAspect.R3_2)
        AppState.pro =
            ProSettings(
                exposureEv = p.getFloat("pro.exposureEv", defaults.exposureEv).coerceIn(-2f, 2f),
                whiteBalance = enumOr(p.getString("pro.whiteBalance", null), defaults.whiteBalance),
                grid = enumOr(p.getString("pro.grid", null), defaults.grid),
                levelIndicator = p.getBoolean("pro.levelIndicator", defaults.levelIndicator),
                timerSeconds = p.getInt("pro.timerSeconds", defaults.timerSeconds).takeIf { it in TIMER_OPTIONS } ?: 0,
                burstCount = p.getInt("pro.burstCount", defaults.burstCount).takeIf { it in BURST_OPTIONS } ?: 1,
                bracketing = p.getBoolean("pro.bracketing", defaults.bracketing),
            )
        CardSettings.cableShots = p.getInt("card.cableShots", 0)
        Log.i(TAG, "SETTINGS loaded cableShots=${CardSettings.cableShots}  lockLevel=${AppState.lockLevel} rectAspect=${AppState.rectAspect} pro=${AppState.pro}")
    }

    /** Counts one cable-release shot (for the first-use hint), persisted immediately. */
    fun countCableShot() {
        CardSettings.cableShots++
        prefs?.edit()?.putInt("card.cableShots", CardSettings.cableShots)?.apply()
    }

    private fun save(s: PersistedSettings) {
        val p = prefs ?: return
        p.edit()
            .putBoolean("lockLevel", s.lockLevel)
            .putString("rectAspect", s.rectAspect.name)
            .putFloat("pro.exposureEv", s.pro.exposureEv)
            .putString("pro.whiteBalance", s.pro.whiteBalance.name)
            .putString("pro.grid", s.pro.grid.name)
            .putBoolean("pro.levelIndicator", s.pro.levelIndicator)
            .putInt("pro.timerSeconds", s.pro.timerSeconds)
            .putInt("pro.burstCount", s.pro.burstCount)
            .putBoolean("pro.bracketing", s.pro.bracketing)
            .apply()
        Log.i(TAG, "SETTINGS saved $s")
    }

    internal suspend fun autoSave() {
        snapshotFlow { PersistedSettings(AppState.lockLevel, AppState.rectAspect, AppState.pro) }
            .distinctUntilChanged()
            .drop(1) // the value just loaded by init
            .collect { save(it) }
    }

    private inline fun <reified E : Enum<E>> enumOr(name: String?, fallback: E): E =
        name?.let { n -> enumValues<E>().firstOrNull { it.name == n } } ?: fallback
}

/** Self-timer options (s) and burst counts offered in the settings window. */
internal val TIMER_OPTIONS = listOf(0, 3, 10)
internal val BURST_OPTIONS = listOf(1, 3, 5)

/**
 * Saves settings whenever they change, from whichever window changed them. Place it in a
 * composition that lives as long as the app (the Stage).
 */
@Composable
fun SettingsAutoSave() {
    LaunchedEffect(Unit) { SettingsStore.autoSave() }
}
