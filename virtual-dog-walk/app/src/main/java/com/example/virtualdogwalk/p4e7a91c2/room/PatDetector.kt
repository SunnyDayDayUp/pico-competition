package com.example.virtualdogwalk.p4e7a91c2.room

import com.example.virtualdogwalk.p4e7a91c2.park.*
import kotlin.math.*

/** One detector per hand. Distances are in stage metres, times in seconds.
 * Track two local minima followed by a rebound, not two low video frames. */
internal class PatDetector {
    private var last=-1.0
    private var highest=.0
    private var highAt=.0
    private var low:P3?=null
    private var lowAt=.0
    private var first:Vec?=null
    private var firstAt=.0
    private var cooldown=.0

    fun reset(){
        first=null;low=null;highest=.0;last=-1.0
    }
    fun sample(now:Double,level:Double,palm:P3?):Vec?{
        if(now<cooldown || palm==null || !palm.x.isFinite() || !palm.z.isFinite() ||
            palm.y-level !in -.045.. .55){
            reset()
            return null
        }
        if(now-last>.14 || now<=last)reset()
        last=now
        if(now-firstAt>.84)first=null
        val y=palm.y-level
        val bottom=low
        if(bottom==null){
            if(y>=highest || now-highAt>.42){highest=y;highAt=now}
            if(y<=.235 && highest-y>=.078){
                low=palm;lowAt=now
            }
            return null
        }
        if(now-highAt>.61 || palm.flat().distance(bottom.flat())>.16){
            reset()
            return null
        }
        if(palm.y<bottom.y){low=palm;lowAt=now}
        if(palm.y-bottom.y<.042)return null
        val at=bottom.flat()
        low=null;highest=y;highAt=now
        val prior=first
        if(prior!=null && lowAt-firstAt in .16.. .78 && prior.distance(at)<=.19){
            cooldown=now+1.25
            reset()
            return (prior+at)*.5
        }
        first=at;firstAt=lowAt
        return null
    }

    companion object {
        // Winding reverses between hands. Check both palm orientation
        // and finger extension to exclude a closed fist or a waving hand.
        fun openDown(left:Boolean,wrist:P3,index:P3,little:P3,tip:P3):Boolean{
            val normal=(index-wrist).cross(little-wrist).unit()
            return normal.y*(if(left)1 else -1)>.66 && (tip-wrist).length()>.116 &&
                abs(tip.y-wrist.y)<.085
        }
    }
}
