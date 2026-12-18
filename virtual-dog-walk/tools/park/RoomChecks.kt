import com.example.virtualdogwalk.p4e7a91c2.park.*
import com.example.virtualdogwalk.p4e7a91c2.room.*
import kotlin.math.*

fun checkRoom(){
    val owner=Vec(0.0,1.6)
    val front=Vec(0.0,-1.0)
    fun tile(x1:Double,z1:Double,x2:Double,z2:Double,y:Double,label:Surface)=Patch(
        arrayOf(P3(x1,y,z1),P3(x2,y,z1),P3(x2,y,z2),P3(x1,y,z2)),
        intArrayOf(0,1,2,0,2,3),Array(4){label})
    val floor=tile(-3.5,-3.0,3.5,3.0,.05,Surface.FLOOR)
    val table=tile(-.85,-.52,.85,.52,.82,Surface.SOLID)
    val wall=Patch(arrayOf(P3(-1.5,.0,-3.0),P3(-1.5,.0,1.0),P3(-1.5,2.3,-3.0)),
        intArrayOf(0,1,2),Array(3){Surface.SOLID})
    fun scan(vararg data:Patch)=RoomFloor.build(data.toList(),owner)
    check(scan().spawn(owner,front)==null)
    check(scan(table).spawn(owner,front)==null)
    check(scan(tile(-.5,-1.0,.5,1.0,.7,Surface.UNKNOWN)).spawn(owner,front)==null)
    val open=scan(floor)
    val map=scan(wall,table,floor)
    check(abs(map.level-.05)<.001)
    check(map.landing==null && map.clear(owner) && !map.clear(Vec(.0,.0)))
    check(!map.clear(Vec(-2.0,.5),Vec(-1.0,.5)) && !map.clear(Vec(3.4,.0)))
    check(!map.clearThrow(owner,Vec(.0,-2.0)))
    val spawn=checkNotNull(map.spawn(owner,front))
    check(map.clear(spawn))
    val goal=Vec(.0,-1.8)
    val route=checkNotNull(Navigator(map).route(owner,goal))
    check(route.size>1 && route.last()==goal)
    var last=owner
    for(p in route){check(map.clear(last,p));last=p}
    val blocked=RoomSession(open,owner,goal)
    check(blocked.dog.command(Cue.GO,goal))
    check(blocked.update(map) && blocked.dog.route.isEmpty())
    check(!blocked.update(scan()))
    val play=RoomSession(open,Vec(1.0,.0),owner)
    check(play.request(Cue.FETCH,front))
    repeat(900){play.advance(1.0/90,owner)}
    check(play.dog.retrieved==1)
    val room=RoomSession(map,spawn,owner)
    var maxSpeed=.0
    val tasks=mutableSetOf<Task>()
    repeat(90*90){step->
        if(step%90==0)check(room.update(map))
        room.advance(1.0/90,owner)
        val dog=room.dog
        check(map.clear(dog.position) && dog.motion.pose.packed.all{ it.isFinite() })
        tasks.add(dog.task)
        maxSpeed=max(maxSpeed,dog.speed)
    }
    check(room.dog.distance>4 && maxSpeed>1 && Task.GO in tasks)
    check(room.request(Cue.WAIT,front))
    repeat(270){room.advance(1.0/90,owner)}
    check(!room.free && room.dog.speed==.0)
    check(room.request(Cue.EXPLORE,front) && room.free)
    checkPats(map,owner,goal)
    println("Room: 90s, travel=${room.dog.distance}, peak=$maxSpeed, tasks=$tasks. Blocked edges, detour, rescan, fetch, stop and resume passed.")
}

private fun checkPats(map:RoomFloor,owner:Vec,goal:Vec) {
    val index=P3(-.035,.0,-.078)
    val little=P3(.035,.0,-.073)
    val tip=P3(.0,.0,-.171)
    check(PatDetector.openDown(false,P3(),index,little,tip))
    check(PatDetector.openDown(true,P3(),little,index,tip))
    check(!PatDetector.openDown(true,P3(),index,little,tip))
    check(!PatDetector.openDown(false,P3(),index,little,tip*.36))
    check(!PatDetector.openDown(false,P3(),index,little,P3(.0,.16,.0)))
    for(hz in listOf(30,60,90)){
        val session=RoomSession(map,owner,owner)
        val dog=session.dog
        var t=.0
        val hits=mutableListOf<Boolean>()
        fun feed(p:P3?,left:Boolean){
            t+=1.0/hz
            session.hands(t,if(left)p else null,if(left)null else p)?.let { hits+=it }
        }
        fun pat(pt:Vec,left:Boolean=true,base:Double=.083,span:Double=.146){
            val n=hz*2/5
            repeat(n){ i->
                val y=base+span*(1+cos(2*PI*i/n))*.5
                feed(P3(pt.x+.009*sin(i.toDouble()),map.level+y,pt.z),left)
            }
        }
        repeat(2){pat(goal,base=.47)} // high wave
        repeat(2){pat(goal,span=.025)} // jitter
        pat(goal);pat(goal,false)
        feed(null,true);feed(null,false)
        pat(goal);pat(goal+Vec(.33,.0))
        feed(null,true);pat(goal)
        t+=.3;pat(goal)
        check(hits.isEmpty() && session.free)
        t+=1.0;repeat(2){pat(Vec(.0,.0))}
        check(hits==listOf(false) && session.free) // the scanned table
        t+=1.5;repeat(4){pat(goal,false)}
        check(hits==listOf(false,true) && !session.free && dog.task==Task.PLACE && dog.route.size>1)
        val clips=mutableSetOf<String>()
        repeat(12*hz){
            session.advance(1.0/hz,owner)
            check(map.clear(dog.position))
            clips+=dog.clip
        }
        check(dog.position.distance(goal)<.012 && dog.clip=="Lie" && "Watch" in clips && "LieDown" in clips)
        check(!session.request(Cue.PAT,Vec(.0,.0),Vec(.0,.0)) && dog.clip=="Lie")
        t+=12.0
        val head=dog.motion.pose.pos[6]
        val touch=dog.position+head.flat().rot(dog.yaw)
        repeat(hz/4){ feed(P3(touch.x,session.y+head.y+.05,touch.z),true) }
        check(dog.clip=="Pet" && dog.lie==1.0)
        repeat(hz){session.advance(1.0/hz,owner)}
        check(dog.motion.squint>.5 && dog.position.distance(goal)<.012)
        repeat(4*hz){session.advance(1.0/hz,owner)}
        check(dog.clip=="Lie")
        check(session.request(Cue.EXPLORE,Vec(.0,-1.0)) && session.free)
        session.advance(.06,owner)
        check(dog.clip=="Rise" && dog.speed==.0)
        repeat(hz){session.advance(1.0/hz,owner)}
        check(dog.lie==.0 && dog.task!=Task.SETTLE)
    }
    println("Room gesture: both hands, orientation, hand loss, cooldown, reachable floor, lie, pet and release passed at 30/60/90 Hz.")
}
