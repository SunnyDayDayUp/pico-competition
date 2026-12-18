package com.example.virtualdogwalk.p4e7a91c2.park.autonomy

import com.example.virtualdogwalk.p4e7a91c2.park.*

/** Intent is separate from the current motion. Investigating, for example,
 * includes approaching a landmark, stopping and then sniffing. */
enum class Intent { OBSERVE, EXPLORE, INVESTIGATE, SNIFF, RUN, JUMP, VISIT, INVITE, RETRIEVE, REST, DIRECTED }
enum class Motivation { START, OPEN_GROUND, NEW_SCENT, CURIOUS, ENERGETIC, PLATFORM, FAR,
    COMPANY, PLAYFUL, TOY, TIRED, BREAK, NO_ROUTE, USER, CATCH_UP, ZOOMIES }

class AutonomousBehavior(
    val seed:Int,
    private val profile:BehaviorProfile=BehaviorProfile()
) {
    val drives=Drives(profile)
    private val random=DecisionRandom(seed)
    private val sense=Perception(profile,random)
    private val available=mutableMapOf<Intent,Double>()
    private var next=.0
    private var recovering=profile.initialFatigue>=profile.restAt
    private var sniffOnArrival=false
    private var lookingBack=false
    private var lastOwner:Vec?=null
    private var leaving=.0
    private var lastPlay=.0
    var intent=Intent.OBSERVE; private set
    var reason=Motivation.START; private set
    var landmark:Kind?=null; private set
    var target:Vec?=null; private set
    var decisions=0; private set

    fun resume(now:Double) {
        next=now+.68
        leaving=.0
        lastOwner=null
        set(Intent.OBSERVE,Motivation.START)
    }
    fun directed(now:Double) {
        next=now+1.2
        lastPlay=now
        set(Intent.DIRECTED,Motivation.USER)
    }

    private fun set(action:Intent,why:Motivation,point:Vec?=null,kind:Kind?=null){
        intent=action;reason=why;target=point;landmark=kind
        sniffOnArrival=action==Intent.INVESTIGATE
        lookingBack=action==Intent.SNIFF
    }

    /** Call after each fixed simulation tick, even in demo/manual mode.
     * Observing is read-only until the host grants control. */
    fun tick(d:DogSimulation,dt:Double,enabled:Boolean,landmarks:List<Fixture>){
        drives.update(d,dt)
        if(!enabled)return
        val now=d.clock
        val distance=d.position.distance(d.owner)
        // Measure only the owner's contribution to separation. An exploring
        // dog moving away from a stationary person shouldn't recall itself.
        val receding=lastOwner?.let { distance-d.position.distance(it) }?:.0
        lastOwner=d.owner
        leaving=(leaving+receding-.30*dt).coerceIn(.0,.65)
        if(d.task==Task.RECALL && intent==Intent.VISIT)target=d.owner
        if(d.pet || d.task==Task.INVITE || d.task==Task.RELEASE)lastPlay=now
        // A user request, landing or return with a ball always completes.
        if(d.pet || (intent==Intent.DIRECTED && d.task!=Task.REST))return
        if(d.task!=Task.REST && d.task!=Task.GREET && d.task!=Task.GO && d.task!=Task.SPRINT)return
        val catching=distance>profile.catchUpRange && leaving>=.45 && !recovering
        if((distance>profile.ownerRange || catching) && now>=next){
            val why=if(distance>profile.ownerRange)Motivation.FAR else Motivation.CATCH_UP
            leaving=.0
            decide(d,Choice(Intent.VISIT,why,1.0,d.owner))
            return
        }
        if(d.task==Task.GO || d.task==Task.SPRINT || d.speed>.01)return
        if(sniffOnArrival && d.task==Task.GREET){
            sense.remember(d)
            d.command(Cue.SNIFF)
            set(Intent.SNIFF,Motivation.NEW_SCENT,target,landmark)
            available[Intent.SNIFF]=now+profile.cooldowns.sniff
            return
        }
        if(drives.fatigue>=profile.restAt)recovering=true
        if(lookingBack && !recovering && d.task==Task.REST){
            // Finish lifting the nose and check for the owner before setting off.
            next=maxOf(next,now+.60)
            lookingBack=false
        }
        if(now<next || (d.task==Task.GREET && d.elapsed<.74))return
        if(intent==Intent.EXPLORE || intent==Intent.RUN)sense.remember(d)
        if(recovering && drives.fatigue<=profile.resumeAt)recovering=false
        if(recovering){
            if(intent!=Intent.REST || reason!=Motivation.TIRED)
                decide(d,Choice(Intent.REST,Motivation.TIRED,1.0))
            return
        }
        decide(d,choose(d,distance,sense.survey(d,landmarks)))
    }

    private data class Choice(val action:Intent,val why:Motivation,val weight:Double,
                              val point:Vec?=null,val kind:Kind?=null,val via:Vec?=null)
    private fun choose(d:DogSimulation,distance:Double,view:Options):Choice {
        val list=mutableListOf<Choice>()
        val w=profile.weights
        val e=drives.excitement
        val f=drives.fatigue
        val c=drives.curiosity
        val b=drives.bond
        val energy=(1-f)*(1-f)
        fun add(a:Intent,why:Motivation,weight:Double,point:Vec?=null,kind:Kind?=null){
            if(weight<=.0 || d.clock<(available[a]?:.0))return
            val repeat=if(a==intent).15 else 1.0
            list+=Choice(a,why,weight*repeat,point,kind)
        }
        if(view.walk!=null)add(Intent.EXPLORE,Motivation.OPEN_GROUND,w.explore*(.38+1.2*c)*(1-.55*f),view.walk)
        if(d.clock>=(available[Intent.SNIFF]?:.0)){
            if(view.scent!=null)add(Intent.INVESTIGATE,Motivation.NEW_SCENT,w.sniff*(.28+1.9*c*c),
                view.scent.point,view.scent.kind)
            else add(Intent.SNIFF,Motivation.CURIOUS,w.sniff*(.08+.78*c*c))
        }
        val burst=e>=profile.burstExcitement && f<profile.burstFatigueLimit
        if(view.lane!=null && f<.58)add(Intent.RUN,Motivation.ENERGETIC,
            w.run*(.22+3*e*e)*energy*(if(burst)1.65 else 1.0),view.lane)
        if(view.deck!=null && f<.54)add(Intent.JUMP,Motivation.PLATFORM,w.jump*(.32+c+e)*energy,view.deck)
        if(view.toy!=null && f<.68)add(Intent.RETRIEVE,Motivation.TOY,w.retrieve*(.4+e)*(1-f),view.toy)
        if(distance>1.65) {
            val separation=distance/profile.ownerRange
            add(Intent.VISIT,Motivation.COMPANY,w.visit*(.20+b)*( .16+3.8*separation*separation),d.owner)
        }else if(f<.65){
            val waiting=ramp(profile.inviteAfter,profile.inviteAfter+12.0,d.clock-lastPlay)
            add(Intent.INVITE,Motivation.PLAYFUL,w.invite*(.28+e)*(1+1.5*b)*(1+1.6*waiting),d.owner)
        }
        add(Intent.REST,Motivation.BREAK,w.rest*(.09+2.35*f*f+.24*(1-e)))
        if(list.isEmpty())return Choice(Intent.REST,Motivation.NO_ROUTE,1.0)
        var sample=random.unit()*list.sumOf { it.weight }
        for(option in list){
            sample-=option.weight
            if(sample<0){
                if(option.action==Intent.RUN && burst){
                    val arc=sense.bend(d,option.point!!)
                    if(arc!=null)return option.copy(why=Motivation.ZOOMIES,point=arc.end,via=arc.pivot)
                }
                return option
            }
        }
        return list.last()
    }
    private fun decide(d:DogSimulation,c:Choice){
        decisions++
        val now=d.clock
        val cd=profile.cooldowns
        val delay=when(c.action){
            Intent.SNIFF,Intent.INVESTIGATE -> cd.sniff
            Intent.RUN -> cd.run
            Intent.JUMP -> cd.jump
            Intent.VISIT -> cd.visit
            Intent.RETRIEVE -> cd.retrieve
            Intent.INVITE -> cd.invite
            else -> .0
        }
        available[c.action]=now+delay
        val accepted=when(c.action){
            Intent.EXPLORE,Intent.INVESTIGATE -> d.goExploring(c.point!!,c.action==Intent.INVESTIGATE)
            Intent.SNIFF -> d.command(Cue.SNIFF)
            Intent.RUN -> if(c.via!=null)d.sprintVia(c.via,c.point!!) else d.command(Cue.SPRINT,c.point)
            Intent.VISIT -> d.command(Cue.CALL)
            Intent.INVITE -> d.command(Cue.INVITE)
            Intent.RETRIEVE -> d.command(Cue.RETRIEVE)
            Intent.JUMP -> d.command(Cue.JUMP)
            else -> d.command(Cue.WAIT)
        }
        if(!accepted){
            d.command(Cue.WAIT)
            set(Intent.REST,Motivation.NO_ROUTE)
            next=now+1.8
            return
        }
        set(c.action,c.why,c.point,c.kind)
        next=now+when(c.action){
            Intent.REST -> if(recovering).0 else 1.9+random.unit()*2.6
            else -> .85+random.unit()*.75
        }
    }
}
