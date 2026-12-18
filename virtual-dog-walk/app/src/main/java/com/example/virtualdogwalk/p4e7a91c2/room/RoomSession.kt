package com.example.virtualdogwalk.p4e7a91c2.room

import com.example.virtualdogwalk.p4e7a91c2.park.*
import com.example.virtualdogwalk.p4e7a91c2.park.autonomy.*

internal class RoomSession(floor:RoomFloor,place:Vec,owner:Vec){
    val dog=DogSimulation(floor,place,owner,emptyList())
    val mind=AutonomousBehavior(7319,BehaviorProfile(compactSpace=true,ownerRange=4.9,
        catchUpRange=2.55,weights=BehaviorProfile.Weights(run=1.42,jump=.0)))
    var free=true;private set
    var y=floor.level;private set
    private val leftPat=PatDetector()
    private val rightPat=PatDetector()
    private var lastPat=-2.0
    private var touchStart=-1.0
    private var lastTouch=-1.0
    internal fun clearHands(){
        leftPat.reset();rightPat.reset()
        touchStart=-1.0
    }
    /** Null means no new destination. The head gets priority over the floor. */
    internal fun hands(now:Double,left:P3?,right:P3?):Boolean?{
        if(dog.task==Task.SETTLE && dog.clip!="Rise"){
            val head=dog.motion.pose.pos[6]
            val centre=dog.position+head.flat().rot(dog.yaw)
            fun touching(p:P3?)=p!=null && p.flat().distance(centre)<.117 && p.y-y-head.y in -.018.. .142
            if(touching(left) || touching(right)){
                leftPat.reset();rightPat.reset()
                if(touchStart<0 || now-lastTouch>.14)touchStart=now
                lastTouch=now
                if(now-touchStart>=.13 && !dog.pet)request(Cue.PET,Vec(.0,.0))
                return null
            }
        }
        touchStart=-1.0
        val a=leftPat.sample(now,y,left)
        val b=rightPat.sample(now,y,right)
        val point=a?:b?:return null
        if(now-lastPat<=1.25)return null
        lastPat=now
        return request(Cue.PAT,Vec(.0,.0),point)
    }
    init {
        dog.mood=mind.drives
        mind.resume(dog.clock)
    }
    fun update(floor:RoomFloor):Boolean{
        if(!floor.clear(dog.position))return false
        y+=.35*(floor.level-y)
        if(!dog.refreshSpace(floor))mind.resume(dog.clock)
        return true
    }
    fun request(cue:Cue,forward:Vec,point:Vec?=null):Boolean{
        if(cue==Cue.EXPLORE){
            dog.releaseContinuousCommand()
            free=true
            mind.resume(dog.clock)
            return true
        }
        val accepted=dog.command(cue,if(cue==Cue.FETCH)dog.owner+forward*3.5 else point)
        if(accepted){
            if(cue==Cue.WAIT || cue==Cue.PAT)free=false
            mind.directed(dog.clock)
        }
        return accepted
    }
    fun advance(dt:Double,owner:Vec){
        dog.owner=owner
        dog.advance(dt.coerceAtMost(.09)){
            mind.tick(dog,DogSimulation.STEP,free,emptyList())
        }
    }
}
