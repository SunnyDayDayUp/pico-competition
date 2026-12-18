@file:OptIn(ExperimentalJsExport::class)
import com.example.virtualdogwalk.p4e7a91c2.park.*
import com.example.virtualdogwalk.p4e7a91c2.park.autonomy.BehaviorProfile

private var session=ParkSession()

@JsExport
fun issue(action:String, x:Double, z:Double, initial:DoubleArray?=null): Boolean {
    if(action=="RESET" || action=="AUTONOMY"){
        if(action=="AUTONOMY" && (!x.isFinite() || x<1 || x>999999 || x!=x.toInt().toDouble()))return false
        if(initial!=null && (initial.size!=4 || initial.any { it !in .0..1.0 }))return false
        val profile=if(initial==null || action=="RESET")BehaviorProfile() else BehaviorProfile(
            initialExcitement=initial[0],initialFatigue=initial[1],initialCuriosity=initial[2],initialBond=initial[3])
        session=ParkSession(if(x.isFinite() && x>=1 && x<=999999)x.toInt() else 1,profile)
        if(action=="AUTONOMY")session.enableAutonomy()
        return true
    }
    if(action=="RESUME_AI"){session.enableAutonomy();return true}
    val p=Vec(x,z)
    if(action=="OWNER"){
        if(!session.map.clearOwner(p))return false
        session.dog.owner=p
        return true
    }
    val cue=Cue.valueOf(action)
    if(cue==Cue.GO && session.map.ground(p)==Ground.PLATFORM) return session.request(Cue.JUMP)
    return session.request(cue,if(x.isFinite() && z.isFinite()) p else null)
}

@JsExport
fun frame(dt:Double):Array<Any> {
    session.advance(dt)
    val s=session.dog
    val q=s.ballRotation
    val m=session.mind
    val v=m.drives
    // Fresh immutable-by-convention snapshot per rendered frame for scrubbing.
    val telemetry=js("({})")
    telemetry.mode=if(session.autonomous)"autonomy" else if(session.automatic)"demo" else "manual"
    telemetry.seed=m.seed
    telemetry.excitement=v.excitement
    telemetry.fatigue=v.fatigue
    telemetry.curiosity=v.curiosity
    telemetry.bond=v.bond
    telemetry.intent=m.intent.name
    telemetry.reason=m.reason.name
    telemetry.landmark=m.landmark?.name
    telemetry.ownerDistance=s.position.distance(s.owner)
    telemetry.decisions=m.decisions
    telemetry.targetX=m.target?.x
    telemetry.targetZ=m.target?.z
    return arrayOf(s.position.x,s.height,s.position.z,s.yaw,s.speed,s.task.name,s.clip,s.motion.pose.packed,
        s.ball?.x?:0.0,s.ballY,s.ball?.z?:0.0,s.ball!=null,s.carrying,s.distance,s.jumps,s.retrieved,
        s.owner.x,s.owner.z,s.clock,session.automatic,s.reason,s.route.flatMap { listOf(it.x,it.z) }.toTypedArray(),
        doubleArrayOf(q.x,q.y,q.z,q.w),s.swatAge,s.motion.lids,s.staying,s.motion.squint,telemetry)
}

@JsExport
fun joints():Array<String> = jointNames.toTypedArray()
