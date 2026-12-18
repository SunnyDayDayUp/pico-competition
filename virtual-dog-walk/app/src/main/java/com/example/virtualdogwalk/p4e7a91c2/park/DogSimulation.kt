package com.example.virtualdogwalk.p4e7a91c2.park

import kotlin.math.*
import com.example.virtualdogwalk.p4e7a91c2.park.autonomy.*

enum class Task { REST, SNIFF, GO, ROAM, RECALL, FETCH, PICK, RETURN, RELEASE, APPROACH, UP, PERCH, DOWN, GREET, DAZED, SPRINT, INVITE, PLACE, SETTLE }
enum class Cue { EXPLORE, GO, CALL, FETCH, JUMP, WAIT, PET, SNIFF, SWAT, SPRINT, MOUNT, RETRIEVE, INVITE, PAT }
data class Request(val cue:Cue, val point:Vec?=null)

/**
 * World-space simulation. Seconds, metres, +Y up and yaw 0 along +Z. The host owns
 * input and rendering. A new environment snapshot can replace the authored park.
 */
class DogSimulation(space:WalkSpace, spawn:Vec, var owner:Vec, private val circuit:List<Vec>) {
    var space=space;private set
    private var nav=Navigator(space)
    /** Install one complete rescan between ticks, retaining gait and drives.
     * Revalidate all segments, including the small forward steps while sniffing. */
    internal fun refreshSpace(floor:WalkSpace):Boolean {
        require(floor.clear(position))
        space=floor
        nav=Navigator(floor)
        var prev=position
        for(p in route){
            if(!floor.clear(prev,p)){
                command(Cue.WAIT)
                return false
            }
            prev=p
        }
        if(task==Task.SNIFF && sniffOrigin!=null && !floor.clear(position,position+face(yaw)*.205)){
            sniffOrigin=position
            sniffStep=.0
        }
        return true
    }
    var position=spawn; private set
    var yaw=0.0; private set
    var height=0.0; private set
    var speed=0.0; private set
    var task=Task.REST; private set
    var ball:Vec?=null; private set
    var ballY=0.0; private set
    var carrying=false; private set
    var retrieved=0; private set
    var jumps=0; private set
    var distance=0.0; private set
    var clock=0.0; private set
    var reason=""; private set
    var route:List<Vec> = emptyList(); private set
    internal var investigating=false;private set
    private var exploring=false
    private var recallOwner=owner
    private var lastPlan=.0
    internal val pursuing get()=task==Task.RECALL && mood!=null && position.distance(owner)>2.55
    val airborne get()=task==Task.UP || task==Task.DOWN
    companion object {
        const val STEP=1.0/90
        const val RADIUS=.029
        const val REACH=.297
    }
    internal var mood:Drives?=null
    internal val motion=ShibaMotion()
    internal var elapsed=.0; private set
    internal var turnGoal=.0; private set
    internal var pet=false; private set
    internal var lie=.0; private set
    private var waitingSince=.0
    internal val lyingChest get()=ramp(.0,.76,lie)
    internal val lyingHip get()=ramp(.28,1.0,lie)
    internal var mount=false; private set
    private var leave=false
    val staying get()=mount && task==Task.PERCH && !leave && pending==null
    private var launchPoint=spawn
    internal val loadTime get()=if(task!=Task.UP).255 else if(mount).277 else .311
    internal val flightTime get()=if(task!=Task.UP).513 else if(mount).468 else .536
    internal var lead=1.0; private set
    private var nextLead:Double?=null
    private var resumeCircuit=false
    private var sniffOrigin:Vec?=null
    private var sniffStep=.0
    private var turnSpeed=.0
    private var still=.0
    private var pending:Request?=null
    // The first reflex is immediate, even while finishing a jump or putting
    // the ball down. Only the standing pose has to wait for stable support.
    private var swatAt=.0
    internal val swatAge get()=if(task==Task.DAZED || pending?.cue==Cue.SWAT) clock-swatAt else -1.0
    private var circuitIndex=0
    private var carryTime=.0
    internal var ballRotation=Q(); private set
    private var gripRotation:Q?=null
    private var drop:Vec?=null
    private var dropTime=.0
    private var perchStart=.0
    private var turnSide=1.0
    // Finish the last walking step with the toes about 20 cm inside the rim.
    private val deckStep get()=((deck?.let { it.approach.distance(it.top) }?:.0)-1.05).coerceAtLeast(.0)
    private val lip get()=deck!!.top+Vec(.0,deckStep)
    internal fun deckAngle(seconds:Double):Double {
        // The short hop finishes broadside, like the bench reference.
        // Ease to a stop there. A later command completes the other half.
        val k=if(!mount)ramp(.21,1.61,seconds)
            else .5*ramp(.02,.98,seconds)+(if(staying).0 else .5*ramp(.98,1.66,seconds))
        // Momentary reduction in angular speed between the three main steps.
        return turnSide*(PI*k-.044*sin(6*PI*k))
    }
    internal fun onDeckAt(seconds:Double):Vec{
        val k=deckAngle(seconds)/(turnSide*PI)
        return deck!!.top+Vec(-turnSide*.152*sin(PI*k).pow(2),-.082*sin(2*PI*k)+deckStep*ramp(1.54,2.28,seconds))
    }
    val clip get()=when {
        task==Task.DAZED -> when {
            swatAge<.30 -> "Flinch"
            elapsed<2.68 -> "Dazed"
            else -> "Recover"
        }
        airborne -> if(elapsed<loadTime)"Crouch" else if(elapsed<loadTime+flightTime)"Leap" else "Land"
        task==Task.SNIFF -> "Sniff"
        task==Task.PICK -> "Pick"
        task==Task.RELEASE -> "Drop"
        task==Task.SETTLE -> when {
            pending!=null -> "Rise"
            pet -> "Pet"
            lie>=1 -> "Lie"
            lie>.0 -> "LieDown"
            else -> "Watch"
        }
        speed<.38 && abs(motion.speedOfTurn)>.34 -> "Turn"
        motion.sprinting -> "Gallop"
        speed>.9 -> "Trot"
        speed>.06 -> "Walk"
        pet && task==Task.GREET -> "Pet"
        task==Task.GREET || task==Task.PERCH -> "Pant"
        else -> "Idle"
    }
    private var launch=Vec(0.0,0.0)
    private var target=Vec(0.0,0.0)
    private var flight=0.0
    private var flightDuration=0.0
    private var ballLive=false
    val looseBall get()=if(!ballLive && !carrying && (drop==null || clock-dropTime>=.64))ball else null
    internal fun placeToy(at:Vec){
        if(clock==.0 && ball==null && space.clear(at)){ball=at;ballY=RADIUS}
    }
    private var accumulator=0.0
    private val deck get()=space.landing
    init { require(space.clear(spawn));motion.sample(this,STEP) }
    private fun enter(next:Task) {
        elapsed=0.0
        task=next
        if(next!=Task.GREET)pet=false
    }
    internal fun releaseContinuousCommand(){
        // A long-running instruction can also be queued behind a landing.
        if(pending?.cue==Cue.EXPLORE || pending?.cue==Cue.MOUNT || pending?.cue==Cue.PAT)pending=null
        if(task==Task.ROAM || (task==Task.SNIFF && resumeCircuit) || staying ||
            task==Task.PLACE || task==Task.SETTLE ||
            (mount && (task==Task.UP || task==Task.APPROACH)))command(Cue.WAIT)
    }
    fun command(cue:Cue, point:Vec?=null):Boolean {
        if (point!=null && !(point.x.isFinite() && point.z.isFinite())) return false
        if ((cue==Cue.JUMP || cue==Cue.MOUNT) && deck==null) {reason="no-platform";return false}
        if (cue==Cue.GO && point==null) return false
        // A pat refers to this exact spot. Never silently snap to another
        // patch on the far side of an obstacle, or abandon an existing stay.
        if(cue==Cue.PAT && (point==null || !space.clear(point,point,.41) ||
                (!airborne && task!=Task.PERCH && nav.route(position,point)==null)))return false
        if(cue==Cue.SWAT)swatAt=clock
        if(task==Task.SETTLE){
            if(cue==Cue.PET){
                pending=null
                pet=true
                elapsed=.0
                return true
            }
            if(lie>.0){
                pending=Request(cue,point)
                pet=false
                return true
            }
        }
        if(staying && (cue==Cue.MOUNT || cue==Cue.JUMP)){
            leave=true  // Finish the turn before leaving the platform.
            return true
        }
        if (airborne || task==Task.PERCH || task==Task.PICK || task==Task.RELEASE) {
            pending=Request(cue,point)
            return true
        }
        // Complete a safe set-down before obeying a new instruction.
        if (carrying) {
            pending=Request(cue,point)
            route=emptyList()
            return true
        }
        reason=""
        resumeCircuit=false
        exploring=false
        investigating=false
        nextLead=null
        route=emptyList()
        return when(cue){
            Cue.SWAT -> {enter(Task.DAZED);true}
            Cue.WAIT -> {enter(Task.REST);true}
            Cue.SNIFF -> {sniffOrigin=null;enter(Task.SNIFF);true}
            Cue.PET -> {enter(Task.GREET);pet=true;true}
            Cue.CALL -> recall(Task.RECALL)
            Cue.GO -> go(point!!,Task.GO)
            Cue.PAT -> go(point!!,Task.PLACE)
            Cue.EXPLORE -> tour()
            Cue.INVITE -> {enter(Task.INVITE);true}
            Cue.RETRIEVE -> retrieve()
            Cue.SPRINT -> if(point==null)sprint() else if(space.clear(position,point))go(point,Task.SPRINT) else fail()
            Cue.JUMP, Cue.MOUNT -> {
                val platform=deck!!
                mount=cue==Cue.MOUNT
                leave=false
                // Shorter hop from just outside the edge. Keep the safe
                // long approach if a scanned obstacle blocks this spot.
                val near=platform.approach+(platform.top-platform.approach).dir()*.13
                launchPoint=if(mount && space.clear(platform.approach,near))near else platform.approach
                go(launchPoint,Task.APPROACH)
            }
            Cue.FETCH -> toss(point)
        }
    }
    private fun fail():Boolean {
        reason="unreachable";route=emptyList();speed=0.0
        if(carrying){enter(Task.RELEASE);return false}
        enter(Task.REST)
        return false
    }
    private fun go(wanted:Vec,next:Task):Boolean {
        val goal=nav.nearest(wanted) ?: return fail()
        route=nav.route(position,goal) ?:return fail()
        if(speed<.30){
            val bend=wrap((route.first()-position).yaw()-yaw)
            if(abs(bend)>.06)lead=if(next==Task.SPRINT)-sign(bend) else sign(bend)
        }
        enter(next)
        return true
    }
    // Prefer an uninterrupted straight lane. Test the swept body against
    // the actual room so the same command works away from the park spawn.
    private fun sprint():Boolean {
        var best:Vec?=null
        var score=.0
        for(i in 0 until 24){
            val heading=PI/2+i*PI/12
            val ray=face(heading)
            for(step in 21 downTo 4){
                val distance=step*.5
                val merit=distance-.35*abs(wrap(heading-yaw))
                if(merit<=score)break
                val there=position+ray*distance
                if(space.clear(position,there)){
                    best=there;score=merit;break
                }
            }
        }
        return if(best!=null)go(best,Task.SPRINT) else fail()
    }
    internal fun goExploring(point:Vec,inspect:Boolean):Boolean {
        if(!command(Cue.GO,point))return false
        exploring=true
        investigating=inspect
        return true
    }
    internal fun sprintVia(pivot:Vec,goal:Vec):Boolean {
        if(!space.clear(position,pivot,.46) || !space.clear(pivot,goal,.46))return false
        if(!command(Cue.SPRINT,pivot))return false
        route=route+goal
        return true
    }
    private fun recall(next:Task):Boolean {
        recallOwner=owner
        lastPlan=clock
        val d=position-owner
        return go(if(d.length()<=.84) position else owner+d.dir()*.84,next)
    }
    private fun tour():Boolean {
        if(circuit.isEmpty())return fail()
        for(i in circuit.indices) {
            val next=circuit[circuitIndex%circuit.size]
            circuitIndex=(circuitIndex+1)%circuit.size
            if(position.distance(next)>.48 && go(next,Task.ROAM))return true
        }
        return fail()
    }
    // Launch towards a valid patch of ground. Shorten blocked throws before release.
    private fun pickupSpot(p:Vec):Vec? {
        val toward=(p-position).yaw()
        for (k in 0..11) {
            val a=toward+((k+1)/2)*(if(k%2==0) 1 else -1)*PI/6
            val v=p-Vec(sin(a),cos(a))*REACH
            if (space.clear(v,p))return v
        }
        return null
    }
    // Chase a stationary toy without throwing a second one from the owner.
    private fun retrieve():Boolean {
        val item=looseBall ?: return fail()
        val stand=pickupSpot(item) ?: return fail()
        if(!go(stand,Task.FETCH))return false
        target=item
        drop=null
        return true
    }
    private fun toss(point:Vec?):Boolean {
        launch=nav.nearest(owner) ?:return fail()
        val goal=point ?: (owner+Vec(3.6,-4.9))
        val ray=goal-launch
        var reach=min(ray.length(),8.0)
        while(reach>.8) {
            val landing=launch+ray.dir()*reach
            val stand=if(space.clear(landing) && space.clearThrow(launch,landing)) pickupSpot(landing) else null
            if(stand!=null && nav.route(position,stand)!=null){
                target=landing
                flightDuration=(.56+reach*.077).coerceAtMost(1.15)
                drop=null;flight=0.0;ballRotation=turn(ray.yaw());ball=launch;ballY=1.12;ballLive=true
                return go(stand,Task.FETCH)
            }
            reach-=.16
        }
        return fail()
    }
    private fun updateBall(dt:Double) {
        if(carrying) {
            val m=motion.socket
            ball=position+m.flat().rot(yaw)
            ballY=m.y+height
            val head=turn(yaw)*motion.pose.delta[6]
            if(gripRotation==null)gripRotation=head.inverse()*ballRotation
            ballRotation=head*gripRotation!!
        } else if(ballLive) {
            flight+=dt
            ballRotation=ballRotation*pitch(7.5*dt)
            val t=min(1.0,flight/flightDuration)
            ball=launch+(target-launch)*t
            val bounce=flight-flightDuration
            ballY=RADIUS+(1.12-RADIUS)*(1-t)+4.905*flightDuration*flightDuration*t*(1-t)
            if(bounce>0)ballY+=4.905*bounce*max(.32-bounce,0.0)
            if(bounce>=.32)ballLive=false
        } else if(drop!=null){
            // Move clear of the lower jaw after opening, then roll to rest.
            val t=ramp(.13,.64,clock-dropTime)
            val p=drop!!+face(dropHeading)*(.115*t)
            if(space.clear(drop!!,p,RADIUS)){
                val angle=ball!!.distance(p)/RADIUS
                if(angle>.0)ballRotation=turn(dropHeading)*pitch(angle)*turn(-dropHeading)*ballRotation
                ball=p
            }
            ballY=RADIUS
        }
    }
    private var dropHeading=.0
    private fun turnTo(p:Vec,dt:Double):Double {
        if(p.distance(position)<.0001)return .0
        val error=wrap((p-position).yaw()-yaw)
        turnGoal=error
        // Head starts looking into the turn before the standing body steps.
        val anticipation=if(speed<.08 && abs(error)>.52)ramp(.034,.165,elapsed) else 1.0
        val limit=((if(task==Task.FETCH)4.42 else 3.92)-.47*speed)*anticipation
        val target=sign(error)*min(limit,sqrt(30*abs(error)))
        turnSpeed+=(target-turnSpeed).coerceIn(-dt*18,dt*18)
        val step=turnSpeed*dt
        if(abs(step)>=abs(error) && step*error>=.0){
            turnSpeed=.0
            yaw+=error
        }else yaw+=step
        return abs(error)
    }
    private fun brake(dt:Double){
        val v=max(.0,speed-7.4*dt)
        val next=position+face(yaw)*((speed+v)*.5*dt)
        if(space.clear(position,next)){
            distance+=position.distance(next);position=next;speed=v
        }else speed=.0
    }
    private fun walkPath(dt:Double){
        val next=route.first()
        val d=next.distance(position)
        // Anticipate a corner, but keep a clear swept segment around furniture.
        val bend=route.getOrNull(1)
        val cut=if(task==Task.SPRINT).56*ramp(1.14,.24,d) else .31*ramp(.67,.15,d)
        val leadIn=if(bend!=null && cut>.0)next+(bend-next).dir()*cut else next
        val angle=turnTo(if(space.clear(position,leadIn))leadIn else next,dt)
        val tired=ramp(.30,.78,mood?.fatigue?:.0)
        val top=when(task) {
            Task.GO -> if(!exploring)2.23 else {
                val cruise=1.84-.91*tired
                if(investigating && bend==null)mix(.67,cruise,ramp(.17,1.18,d)) else cruise
            }
            Task.RECALL -> if(mood==null)2.23 else
                mix(1.02,3.28-.94*tired,ramp(1.02,3.95,position.distance(owner)))
            Task.SPRINT -> 3.9
            Task.FETCH -> 2.78
            Task.RETURN -> 2.08
            Task.ROAM -> 1.78+.52*(.5+.5*cos(clock*.96))
            else -> 2.23
        }
        val out=route.getOrNull(1)
        val corner=if(out!=null && d>.005)max(.0,cos(wrap((out-next).yaw()-(next-position).yaw())))*1.58 else .0
        val brakeRate=when(task){Task.RETURN,Task.RECALL->3.35; Task.FETCH,Task.SPRINT->5.35;else->4.48}
        val desired=min(top,sqrt(2*brakeRate*d+corner*corner))*ramp(1.47,.31,angle)
        speed+=(desired-speed).coerceIn(-dt*7.2,dt*4.8)
        // Aim around a bend only if BOTH the curved step and the remaining
        // corridor are clear. Exact arrival is important for the bite.
        val travel=min(d,speed*dt)
        val straight=position+(next-position).dir()*travel
        val arc=position+face(yaw)*travel
        val p=when {
            d<=travel+.00002 -> next
            angle>.05 && d>.18 && space.clear(position,arc) && space.clear(arc,next) -> arc
            angle>1.38 -> position
            else -> straight
        }
        distance+=position.distance(p)
        position=p
        if(position==next)route=route.drop(1)
        // A rounded corner deliberately misses the pivot. Retire it before
        // the look-ahead target passes behind the dog, or it will circle it.
        else if(out!=null && d<(if(task==Task.SPRINT).71 else .34) && space.clear(position,out)){
            if(task==Task.SPRINT)nextLead=if(wrap((out-position).yaw()-yaw)>.0)-1.0 else 1.0
            route=route.drop(1)
        }
    }
    private fun nextCommand(){
        val next=pending?:return
        pending=null
        // Don't replay the initial reflex after the deferred action.
        if(next.cue==Cue.SWAT)enter(Task.DAZED) else command(next.cue,next.point)
    }
    private fun leap(){
        val landing=deck!!
        val up=task==Task.UP
        val stride=jumpStride
        val start=if(up)launchPoint else lip
        val end=if(up)landing.top else landing.approach
        // Last 8 cm of travel happens after the forefeet touch, as the
        // shoulders decelerate over them. Leave space to swing the hind feet.
        val recovery=stride.land
        val z=stride.advance(start.distance(end))/start.distance(end)
        position=start+(end-start)*z
        height=stride.height(landing.height)
        if(recovery>=.305){
            position=end
            if(up){
                height=landing.height
                perchStart=yaw
                turnSide=if((owner-position).x>.0)-1.0 else 1.0
                enter(Task.PERCH)
            }else{
                height=.0;jumps++;enter(Task.GREET);nextCommand()
            }
        }
    }
    internal val jumpStride get()=JumpStride(task==Task.UP,elapsed,loadTime,flightTime)
    internal val exitDistance get()=lip.distance(deck!!.approach)
    private fun onDeck(){
        if(staying)elapsed=min(elapsed,.98)
        val t=elapsed
        val a=deckAngle(t)
        // Follow a small curved path across the deck. The head leads
        // while the outer feet travel around the load-bearing inner pair.
        yaw=perchStart+a
        turnGoal=deckAngle(t+.18)-a
        val prior=position
        position=onDeckAt(t)
        speed=if(t>=1.59)position.distance(prior)*90 else .0
        if(t>=2.51 && !staying){
            position=lip
            speed=.0
            turnGoal=.0
            enter(Task.DOWN)
        }
    }
    fun advance(seconds:Double, afterStep:(()->Unit)?=null) {
        if(!seconds.isFinite())return
        accumulator+=seconds.coerceIn(0.0,.20)
        val dt=STEP
        while(accumulator+1e-10>=dt) {
            step(dt)
            accumulator-=dt
            afterStep?.invoke()
        }
    }
    private fun step(dt:Double){
        clock+=dt
        elapsed+=dt
        turnGoal=.0
        advanceIntent(dt)
        // Swap leading paws through the supported, low-speed part of the
        // pivot. Switching at the waypoint can move a planted paw abruptly.
        if(nextLead!=null && (speed<.76 || abs(motion.speedOfTurn)>3.0)){
            lead=nextLead!!
            nextLead=null
        }
        if(turnGoal==.0)turnSpeed=.0
        motion.sample(this,dt)
        updateBall(dt)
    }
    private fun noseWork(dt:Double) {
        if(sniffOrigin==null) {
            if(speed>.0){brake(dt);elapsed=.0;return}
            sniffOrigin=position
            sniffStep=if(space.clear(position,position+face(yaw)*.205,.395)) .205 else .0
            elapsed=.0
        }
        val progress=.43*ramp(.53,1.15,elapsed)+.57*ramp(1.36,2.12,elapsed)
        val next=sniffOrigin!!+face(yaw)*(sniffStep*progress)
        speed=position.distance(next)/dt
        distance+=position.distance(next)
        position=next
        if(elapsed>2.78) {
            sniffOrigin=null
            if(resumeCircuit){resumeCircuit=false;tour()} else enter(Task.REST)
        }
    }
    private fun advanceIntent(dt:Double) {
        if(task==Task.SNIFF){noseWork(dt);return}
        if(airborne){leap();return}
        if(task==Task.PERCH){onDeck();return}
        if(task==Task.RECALL && mood!=null && clock-lastPlan>=.32 && owner.distance(recallOwner)>.56){
            if(!recall(Task.RECALL))return
        }
        if(route.isNotEmpty()) {
            walkPath(dt)
            still=.0
            if(route.isNotEmpty())return
            speed=.0
        }else if(speed>.0){
            brake(dt)
            return
        }
        still+=dt
        when(task) {
            Task.ROAM -> if(circuitIndex%4==3) {
                resumeCircuit=true;sniffOrigin=null;enter(Task.SNIFF)
            }else tour()
            Task.APPROACH -> if(turnTo(deck!!.top,dt)<.008 && still>.22 && abs(motion.speedOfTurn)<.95)enter(Task.UP)
            Task.FETCH -> if(turnTo(target,dt)<.005 && !ballLive && still>.11)enter(Task.PICK)
            Task.PICK -> {
                if(elapsed>=.54)carrying=true
                if(elapsed>=1.04) {
                    carryTime=clock
                    if(pending!=null)enter(Task.RELEASE) else recall(Task.RETURN)
                }
            }
            Task.RELEASE -> {
                if(elapsed>=.50 && carrying) {
                    carrying=false;gripRotation=null;dropTime=clock;dropHeading=yaw
                    drop=ball
                    if(position.distance(owner)<1.12)retrieved++
                }
                if(elapsed>=1.04){enter(Task.GREET);nextCommand()}
            }
            Task.RETURN -> if(clock>carryTime+.13){
                if(pending!=null)enter(Task.RELEASE)
                else if(position.distance(owner)>1.1)recall(Task.RETURN)
                else if(turnTo(owner,dt)<.008 && still>.16)enter(Task.RELEASE)
            }
            Task.RECALL -> if(position.distance(owner)>1.10) recall(Task.RECALL) else enter(Task.GREET)
            Task.PLACE -> {
                if((position.distance(owner)<.08 || turnTo(owner,dt)<.08) && abs(motion.speedOfTurn)<.38){
                    waitingSince=clock
                    enter(Task.SETTLE)
                }
            }
            Task.SETTLE -> {
                if(pending!=null){
                    lie=max(.0,lie-dt/.58)
                    if(lie==.0){ enter(Task.REST);nextCommand() }
                }else{
                    if(pet && elapsed>=2.75)pet=false
                    if(clock-waitingSince>1.08)lie=min(1.0,lie+dt/.94)
                }
            }
            Task.INVITE -> {
                turnTo(owner,dt)
                if(elapsed>=2.65)enter(Task.REST)
            }
            Task.DAZED -> if(elapsed>=3.65)enter(Task.REST)
            Task.GO, Task.SPRINT -> enter(Task.GREET)
            Task.GREET -> {
                if(elapsed>.14 && (!pet || position.distance(owner)>.25))turnTo(owner,dt)
                if(elapsed>2.75)enter(Task.REST)
            }
            else -> Unit
        }
    }
}

/** A cancellable preview tour. Manual commands always take priority. */
class ParkSession(seed:Int=1, profile:BehaviorProfile=BehaviorProfile()) {
    val map=PocketPark.map()
    val dog=DogSimulation(map,PocketPark.spawn,PocketPark.gate,listOf(
        Vec(-2.6,1.2),Vec(3.8,-2.4),Vec(8.8,-1.5),Vec(6.5,2.25),
        Vec(4.4,3.45),Vec(-5.8,3.48),Vec(-7.6,-2.1),Vec(-4.35,.68)))
    val mind=AutonomousBehavior(seed,profile)
    var autonomous=false; private set
    var automatic=true; private set
    fun enableAutonomy(){
        automatic=false
        autonomous=true
        if(dog.clock==.0)dog.placeToy(PocketPark.gate+Vec(2.85,-1.95))
        // A held platform or endless circuit needs a safe exit. Finite
        // interactions can simply finish before the next decision.
        dog.releaseContinuousCommand()
        dog.mood=mind.drives
        mind.resume(dog.clock)
    }
    private var index=0
    private var due=2.5
    private var watching=false
    fun request(c:Cue,p:Vec?=null):Boolean {
        if(!dog.command(c,p))return false
        automatic=false
        if(c==Cue.WAIT || c==Cue.MOUNT || c==Cue.EXPLORE || c==Cue.PAT)autonomous=false
        if(!autonomous)dog.mood=null
        mind.directed(dog.clock)
        return true
    }
    fun advance(dt:Double) {
        dog.advance(dt, ::schedule)
    }
    private fun schedule() {
        mind.tick(dog,DogSimulation.STEP,autonomous,map.objects)
        if(!automatic)return
        if(watching) {
            if(dog.task==Task.GREET || dog.task==Task.REST) {
                watching=false;due=dog.clock+1.45
            }
            return
        }
        if(dog.clock<due)return
        when(index++%6) {
            0 -> dog.command(Cue.JUMP)
            1 -> dog.command(Cue.FETCH,Vec(-3.1,-.68))
            2 -> dog.command(Cue.GO,Vec(-7.9,-2.29))
            3 -> dog.command(Cue.CALL)
            4 -> dog.command(Cue.FETCH,Vec(-6.8,-2.45))
            else -> dog.command(Cue.CALL)
        }
        watching=true
    }
}
