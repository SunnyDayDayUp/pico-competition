package com.example.gesturecamera.p9b56714c.platform

import android.app.Application
import com.example.gesturecamera.p9b56714c.mainApp
import com.example.gesturecamera.p9b56714c.AppState
import com.example.gesturecamera.p9b56714c.photos.PhotoStore
import com.example.gesturecamera.p9b56714c.pro.ProPostProcessor
import com.example.gesturecamera.p9b56714c.settings.SettingsStore
import com.pico.spatial.ui.foundation.dsl.launch

class SpatialApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        // Before any container composes: the control window and the album read PhotoStore.photos.
        PhotoStore.init(this)
        // Pro mode: exposure / white balance / bracketing are applied when a photo is saved.
        PhotoStore.postProcessor = ProPostProcessor({ AppState.pro })
        // Settings into AppState before the Stage builds its recognizers.
        SettingsStore.init(this)
        launch(::mainApp)
    }
}
