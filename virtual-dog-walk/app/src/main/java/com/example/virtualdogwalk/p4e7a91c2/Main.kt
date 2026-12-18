package com.example.virtualdogwalk.p4e7a91c2

import com.example.virtualdogwalk.p4e7a91c2.content.HomeStage
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.foundation.dsl.DefaultStage
import com.pico.spatial.ui.foundation.dsl.SpatialAppScope

fun mainApp(scope: SpatialAppScope) =
    with(scope) {
        DefaultStage {
            PicoTheme {
                when {
                    BuildConfig.ROOM_MR -> RoomStage()
                    BuildConfig.PARK_SIM -> ParkStage()
                    else -> HomeStage()
                }
            }
        }
    }

