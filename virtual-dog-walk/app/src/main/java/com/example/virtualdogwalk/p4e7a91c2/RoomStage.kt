package com.example.virtualdogwalk.p4e7a91c2

import android.content.pm.PackageManager
import android.util.Log
import android.app.Activity
import android.content.ContextWrapper
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import com.example.virtualdogwalk.p4e7a91c2.park.*
import com.example.virtualdogwalk.p4e7a91c2.room.*
import com.pico.spatial.core.ecs.*
import com.pico.spatial.core.ecs.event.AnimationEvents
import com.pico.spatial.core.ecs.event.SceneEvents
import com.pico.spatial.core.ecs.resource.PhysicsMaterialResource
import com.pico.spatial.core.ecs.resource.ShapeResource
import com.pico.spatial.core.math.*
import com.pico.spatial.tracking.hmd.HMDTrackingProvider
import com.pico.spatial.tracking.hand.HandTrackingProvider
import com.pico.spatial.tracking.hand.HandTrackingData
import com.pico.spatial.tracking.hand.HandPose
import com.pico.spatial.tracking.hand.HandJoint.Index
import com.pico.spatial.ui.design.Button
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.foundation.content.SpatialView
import com.pico.spatial.ui.foundation.gesture.TargetEntity
import com.pico.spatial.ui.foundation.gesture.detectSpatialTapGesture
import kotlinx.coroutines.delay
import java.util.concurrent.ConcurrentLinkedQueue
import java.util.concurrent.atomic.AtomicReference
import kotlin.math.*

private const val permission="com.picovr.permission.SPATIAL_DATA"
private const val handPermission="com.picovr.permission.HAND_TRACKING"
private fun HandPose.openPalm(left:Boolean):P3?{
    fun p(joint:Index)=get(joint).position.let { P3(it.x.toDouble(),it.y.toDouble(),it.z.toDouble()) }
    if(!PatDetector.openDown(left,p(Index.WRIST),p(Index.INDEX_PROXIMAL),p(Index.LITTLE_PROXIMAL),
            p(Index.MIDDLE_TIP)))return null
    return p(Index.PALM)
}
private fun Vec.stage(y:Double)=Vector3(x.toFloat(),y.toFloat(),z.toFloat())
private fun Entity.pose()=requireNotNull(components[TransformComponent::class.java])
private fun turnY(angle:Double)=Quat(0f,sin(angle*.5).toFloat(),0f,cos(angle*.5).toFloat())

@Composable
fun RoomStage(){
    val context=LocalContext.current
    val activity=remember(context) {
        generateSequence(context) { (it as? ContextWrapper)?.baseContext }
            .filterIsInstance<Activity>().firstOrNull()
    }
    val scan=remember { RoomScan() }
    val hmd=remember { HMDTrackingProvider() }
    val hands=remember { AtomicReference<HandTrackingData?>(null) }
    var handEnabled by remember { mutableStateOf(false) }
    var handAccess by remember { mutableStateOf(false) }
    val commands=remember { ConcurrentLinkedQueue<Cue>() }
    val contacts=remember { mutableMapOf<Entity,Cue>() }
    var message by remember { mutableStateOf("请看向前方空地，缓慢环视地板和家具") }
    var access by remember { mutableStateOf(false) }
    var ask by remember { mutableIntStateOf(0) }
    fun authorized()=ContextCompat.checkSelfPermission(context,permission)==PackageManager.PERMISSION_GRANTED
    LaunchedEffect(activity,ask) {
        if(!authorized() && activity!=null){
            Log.i(TAG,"request spatial data")
            ActivityCompat.requestPermissions(activity,arrayOf(permission),471)
        }
        while(true){
            val granted=authorized()
            if(access!=granted)Log.i(TAG,"permission=$granted")
            access=granted
            handAccess=ContextCompat.checkSelfPermission(context,handPermission)==PackageManager.PERMISSION_GRANTED
            delay(450)
        }
    }
    if(access)LaunchedEffect(scan){ scan.track() }
    // The scene subscription outlives the first composition / permission prompt.
    val patting by rememberUpdatedState(access && handAccess && handEnabled)
    if(patting){
        val provider=remember { HandTrackingProvider() }
        DisposableEffect(provider){
            provider.start()
            onDispose { provider.stop();hands.set(null) }
        }
        LaunchedEffect(provider){provider.dataFlow.collect { hands.set(it) }}
    }
    DisposableEffect(hmd){
        hmd.start()
        onDispose { hmd.stop();contacts.clear() }
    }
    LaunchedEffect(hmd){
        hmd.dataFlow.collect {
            val p=it.hmdPose.position
            val v=it.hmdPose.rotation.rotateVector(Vector3(0f,0f,-1f))
            val dir=Vec(v.x.toDouble(),v.z.toDouble())
            if(dir.length()>.06)scan.head.set(Head(Vec(p.x.toDouble(),p.z.toDouble()),p.y.toDouble(),dir.dir()))
        }
    }
    SpatialView(
        modifier=Modifier.pointerInput(Unit){
            detectSpatialTapGesture(context,TargetEntity.any()){ hit ->
                contacts[hit.targetEntity]?.let { commands.offer(it) }
            }
        },
        attachments={
            AttachmentPanel(id="room-controls"){
                Column(modifier=Modifier.background(Color(0xe11a392f),RoundedCornerShape(24.dp)).padding(16.dp),
                    verticalArrangement=Arrangement.spacedBy(8.dp)){
                    Text(if(access)"小柴到家  ·  $message" else "请允许使用空间数据，识别地面和家具",
                        color=Color.White,fontSize=20.sp)
                    if(!access){
                        Button(onClick={ask++}){Text("允许空间识别")}
                    }else{
                        Row(horizontalArrangement=Arrangement.spacedBy(8.dp)){
                            Button(onClick={
                                handEnabled=!patting
                                if(!handAccess && activity!=null)
                                    ActivityCompat.requestPermissions(activity,arrayOf(handPermission),472)
                            }){Text(if(patting)"关闭拍地" else "开启拍地")}
                            Text(if(patting)"掌心向下，在同一片空地上方轻拍两次" else "拍地后，小柴会过去卧下",
                                color=Color.White,fontSize=16.sp)
                        }
                        Row(horizontalArrangement=Arrangement.spacedBy(6.dp)){
                            for((name,cue) in listOf("召回" to Cue.CALL,"摸摸" to Cue.PET,"扔球" to Cue.FETCH,
                                "快跑" to Cue.SPRINT,"闻闻" to Cue.SNIFF,"等候" to Cue.WAIT,"自主" to Cue.EXPLORE)){
                                Button(onClick={commands.offer(cue)}){Text(name)}
                            }
                        }
                    }
                }
            }
        },
        initial={content,attachments->
            val root=Entity()
            content.addEntity(root)
            fun place(t:TransformComponent,p:Vec,y:Double)=t.setPosition(root.convertPositionFrom(p.stage(y),null))
            fun rotate(t:TransformComponent,q:Quat)=t.setQuaternion(root.convertRotationFrom(q,null))
            val menu=attachments.entity("room-controls")
            menu?.let { it.pose().setPosition(Vector3(.0f,1.22f,-1.6f));root.addChild(it) }
            val pet=Entity.loadSuspend("asset://park/shiba.glb")
            val ball=Entity.loadSuspend("asset://park/ball.glb")
            ball.enabled=false
            root.addChild(pet);root.addChild(ball)
            fun light(pitch:Double,yaw:Double,power:Float){
                val l=Entity()
                l.components.set(DirectionalLightComponent(Color4.WHITE,power,false))
                val a=pitch*.5;val b=yaw*.5
                l.pose().setQuaternion(Quat((sin(a)*cos(b)).toFloat(),(cos(a)*sin(b)).toFloat(),
                    (-sin(a)*sin(b)).toFloat(),(cos(a)*cos(b)).toFloat()))
                root.addChild(l)
            }
            light(-.94,-.73,1600f);light(-.48,2.44,750f);light(1.08,.32,380f)
            fun hit(cue:Cue,size:Vector3):Entity{
                val entity=Entity()
                entity.components.set(InteractableComponent())
                entity.components.set(CollisionComponent(collisionShape=listOf(ShapeResource.createBox(size)),
                    physicsMaterial=PhysicsMaterialResource()))
                entity.enabled=false
                contacts[entity]=cue
                root.addChild(entity)
                return entity
            }
            val petHit=hit(Cue.PET,Vector3(.47f,.53f,.65f))
            val ballHit=hit(Cue.FETCH,Vector3(.22f,.20f,.22f))
            // Look up and bind before hiding for scanning. Disabled descendants
            // are omitted by the SDK's default mesh query.
            val skins=pet.findSkinnedMeshEntity(includeDisabled=true).map { mesh ->
                val pose=SkeletonPoseComponent()
                mesh.components.set(pose)
                val names=pose.getJointNames()
                check("Head" in names)
                Triple(pose,names.map{jointNames.indexOf(it)},pose.getJointTransforms())
            }
            pet.enabled=false
            Log.i(TAG,"ready skins=${skins.size} menu=${menu!=null} activity=${activity!=null}")
            val transforms=Array(jointNames.size){ Transform() }
            val unit=Vector3(1f,1f,1f)
            var session:RoomSession?=null
            var floor:RoomFloor?=null
            var last:Task?=null
            var nextLog=.0
            var until=.0
            var posed=false
            var panelPos:Vec?=null
            var panelY=.0
            var refreshLabel=.0
            var direction=""
            content.subscribe(AnimationEvents.PostSystemUpdate::class.java){
                val data=session?.dog?.motion?.pose?.packed ?:return@subscribe
                for(i in transforms.indices){
                    val j=i*7
                    transforms[i]=Transform(Vector3(data[j].toFloat(),data[j+1].toFloat(),data[j+2].toFloat()),
                        Quat(data[j+3].toFloat(),data[j+4].toFloat(),data[j+5].toFloat(),data[j+6].toFloat()),unit)
                }
                var applied=0
                for((pose,order,rest) in skins){
                    if(pose.setJointTransforms(order.mapIndexed{ j,i->if(i<0)rest[j] else transforms[i] }))applied++
                }
                if(!posed && applied>0){
                    posed=applied==skins.size
                    Log.i(TAG,"skeleton applied=$applied/${skins.size}")
                }
            }
            content.subscribe(SceneEvents.Update::class.java){e->
                val head=scan.head.get()?:return@subscribe
                val at=head.point
                val aim=head.forward
                val elapsed=e.deltaTime.toDouble()
                val wanted=at+aim*1.52+Vec(-aim.z,aim.x)*.32
                val anchor=panelPos
                if(anchor==null || anchor.distance(wanted)>.72 || abs(head.height-.26-panelY)>.36){
                    panelPos=wanted
                    val panelAngle=(at-wanted).yaw()
                    panelY=head.height-.26
                    menu?.pose()?.let { place(it,wanted,panelY);rotate(it,turnY(panelAngle)) }
                }
                if(!access){
                    session=null;floor=null
                }else{
                    val fresh=scan.pending.getAndSet(null)
                    if(fresh!=null){
                        floor=fresh
                        if(session?.update(fresh)==false)session=null
                    }
                    val room=floor
                    if(room!=null && session==null){
                        room.spawn(at,aim)?.let { spot->
                            session=RoomSession(room,spot,at)
                            nextLog=.0;refreshLabel=.0;until=.0;last=null
                            Log.i(TAG,"spawn floorCells=${room.floorCells} range=${spot.distance(at)}")
                        }
                    }
                }
                val live=session
                if(live==null){
                    hands.set(null)
                    pet.enabled=false;petHit.enabled=false;ball.enabled=false;ballHit.enabled=false
                    commands.clear()
                    message=if((floor?.floorCells?:0)>0)"请环视较宽的连续空地" else "请缓慢环视前方地板和家具"
                    return@subscribe
                }
                val dog=live.dog
                // Consume each new capture at most once. The same world space
                // is used for HMD, hand joints and floor anchors.
                val sample=hands.getAndSet(null)
                if(patting && sample!=null){
                    val now=android.os.SystemClock.elapsedRealtimeNanos()*1e-9
                    val pat=live.hands(now,sample.left?.openPalm(true),sample.right?.openPalm(false))
                    if(pat!=null){
                        message=if(pat)"听到了，正在过去" else "请在已识别的空地上方拍两次"
                        until=dog.clock+1.35
                    }
                }else if(!patting)live.clearHands()
                while(true){
                    val cue=commands.poll()?:break
                    val ok=live.request(cue,aim)
                    Log.i(TAG,"cue=$cue ok=$ok")
                    if(!ok){until=dog.clock+1.7;message="这里空间不够，请换个方向"}
                }
                live.advance(elapsed,at)
                if(!dog.space.clear(dog.position)){
                    session=null;pet.enabled=false;petHit.enabled=false;ball.enabled=false;ballHit.enabled=false
                    Log.w(TAG,"rescan required")
                    return@subscribe
                }
                place(pet.pose(),dog.position,live.y)
                place(petHit.pose(),dog.position,live.y+.26-.10*dog.lyingChest)
                val q=turnY(dog.yaw)
                rotate(pet.pose(),q);rotate(petHit.pose(),q)
                pet.enabled=true;petHit.enabled=true
                val toy=dog.ball
                ball.enabled=toy!=null;ballHit.enabled=toy!=null && !dog.carrying
                if(toy!=null){
                    place(ball.pose(),toy,live.y+dog.ballY)
                    place(ballHit.pose(),toy,live.y+dog.ballY)
                    val r=dog.ballRotation
                    rotate(ball.pose(),Quat(r.x.toFloat(),r.y.toFloat(),r.z.toFloat(),r.w.toFloat()))
                }
                // Help find a dog outside the narrow field of view, without
                // drawing a virtual floor or a marker on top of real objects.
                if(dog.clock>=refreshLabel){
                    refreshLabel=dog.clock+.35
                    val delta=dog.position-at
                    val angle=atan2(-aim.z*delta.x+aim.x*delta.z,aim.x*delta.x+aim.z*delta.z)
                    val where=when {
                        delta.length()<.57->"脚边"
                        abs(angle)>2.37->"身后"
                        angle>.61->"右边"
                        angle<-.61->"左边"
                        else->"前方"
                    }
                    direction="  ·  "+where+" "+(delta.length()*10).roundToInt()/10.0+" m"
                }
                if(until<=dog.clock)message=when(dog.task){
                    Task.RECALL->"正在跑向你"
                    Task.SPRINT->"快跑"
                    Task.SNIFF->"正在闻闻"
                    Task.GO->"四处逛逛"
                    Task.PLACE->"跑向拍地的位置"
                    Task.SETTLE->when(dog.clip){
                        "Pet"->"享受摸摸"
                        "LieDown"->"正在卧下"
                        "Rise"->"正在起身"
                        "Lie"->"卧着等摸摸"
                        else->"在等你摸摸"
                    }
                    Task.INVITE->"想和你玩"
                    Task.PICK,Task.FETCH,Task.RETURN,Task.RELEASE->"捡球中"
                    Task.GREET->if(dog.pet)"享受摸摸" else "看着你"
                    else->if(live.free)"自主活动中" else "在等你"
                }+direction
                if(last!=dog.task || dog.clock>=nextLog){
                    Log.i(TAG,"task=${dog.task} motion=${dog.clip} distance=${dog.distance} speed=${dog.speed} safe=${dog.space.clear(dog.position)}")
                    last=dog.task;nextLog=dog.clock+if(dog.route.isNotEmpty()).64 else 4.0
                }
            }
        })
}
