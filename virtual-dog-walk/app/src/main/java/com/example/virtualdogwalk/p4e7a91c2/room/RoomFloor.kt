package com.example.virtualdogwalk.p4e7a91c2.room

import com.example.virtualdogwalk.p4e7a91c2.park.*
import kotlin.math.*

internal enum class Surface { FLOOR, SOLID, UNKNOWN, IGNORE }
internal class Patch(val vertices:Array<P3>,val indices:IntArray,val labels:Array<Surface>){
    inline fun triangles(visit:(P3,P3,P3,Surface)->Unit){
        for(k in 2 until indices.size step 3){
            val i=indices[k-2];val j=indices[k-1];val l=indices[k]
            val a=vertices.getOrNull(i)?:continue
            val b=vertices.getOrNull(j)?:continue
            val c=vertices.getOrNull(l)?:continue
            if(!a.finite() || !b.finite() || !c.finite())continue
            val x=labels.getOrNull(i)?:Surface.UNKNOWN
            val y=labels.getOrNull(j)?:Surface.UNKNOWN
            val z=labels.getOrNull(l)?:Surface.UNKNOWN
            val kind=when{
                x==Surface.SOLID || y==Surface.SOLID || z==Surface.SOLID -> Surface.SOLID
                x==Surface.IGNORE && y==x && z==x -> Surface.IGNORE
                x==Surface.FLOOR || y==Surface.FLOOR || z==Surface.FLOOR -> Surface.FLOOR
                else -> Surface.UNKNOWN
            }
            visit(a,b,c,kind)
        }
    }
    fun P3.finite()=x.isFinite() && y.isFinite() && z.isFinite()
}

// Cells start unknown. Only a measured, near-horizontal floor can open one.
// Obstacles have priority over floor patches, independent of arrival order.
private const val CELL=.08
private const val N=176
internal class RoomFloor private constructor(
    override val bounds:Rect, val level:Double, private val clearance:IntArray,
    val floorCells:Int,val blockedCells:Int
):WalkSpace {
    override val landing:Landing?=null
    override fun ground(p:Vec)=Ground.FLOOR
    private fun index(x:Double,z:Double):Int{
        val col=floor((x-bounds.left)/CELL).toInt()
        val row=floor((z-bounds.top)/CELL).toInt()
        return if(col in 0 until N && row in 0 until N)row*N+col else -1
    }
    private fun center(i:Int)=Vec(bounds.left+(i%N+.5)*CELL,bounds.top+(i/N+.5)*CELL)
    override fun clear(a:Vec,b:Vec,radius:Double):Boolean{
        val length=a.distance(b)
        if(!length.isFinite() || length>2*N*CELL)return false
        val count=ceil(length/(CELL*.5)).toInt().coerceAtLeast(1)
        // Chebyshev distance gives a conservative square around every sample.
        val need=ceil(radius/CELL).toInt()+1
        for(i in 0..count){
            val t=i.toDouble()/count
            val k=index(a.x+t*(b.x-a.x),a.z+t*(b.z-a.z))
            if(k<0 || clearance[k]<need)return false
        }
        return true
    }
    override fun clearThrow(a:Vec,b:Vec)=clear(a,b,.18)
    fun spawn(owner:Vec,facing:Vec):Vec?{
        val target=owner+facing*1.65
        var best=Double.POSITIVE_INFINITY
        var point:Vec?=null
        for(i in clearance.indices){
            if(clearance[i]<6)continue
            val p=center(i)
            val range=p.distance(owner)
            if(range !in .65..4.75)continue
            val cost=p.distance(target)-min(12,clearance[i])*.036
            if(cost<best){point=p;best=cost}
        }
        return point
    }

    companion object {
        fun build(patches:List<Patch>,origin:Vec):RoomFloor {
            val bounds=Rect(Vec(round(origin.x),round(origin.z)),N*CELL,N*CELL)
            val bins=DoubleArray(41)
            // Heights in stage metres. Vote by projected area, not vertex density.
            for(p in patches)p.triangles { a,b,c,label ->
                if(label!=Surface.FLOOR)return@triangles
                val h=(a.y+b.y+c.y)/3
                if(abs(h)>.5 || maxOf(a.y,b.y,c.y)-minOf(a.y,b.y,c.y)>.14)return@triangles
                bins[20+(h*40).roundToInt()]+=abs((b.x-a.x)*(c.z-a.z)-(c.x-a.x)*(b.z-a.z))
            }
            val best=bins.indices.maxBy { bins[it] }
            val y=if(bins[best]>.05)(best-20)*.025 else .0
            val cells=ByteArray(N*N)
            fun mark(i:Int,j:Int,floor:Boolean){
                if(i !in 1 until N-1 || j !in 1 until N-1)return
                val k=j*N+i
                if(!floor)cells[k]=-1 else if(cells[k].toInt()==0)cells[k]=1
            }
            fun edge(a:P3,b:P3){
                val count=(max(abs(a.x-b.x),abs(a.z-b.z))*2/CELL).toInt().coerceIn(1,1024)+1
                for(n in 0..count){
                    val f=n.toDouble()/count
                    mark(floor((a.x+(b.x-a.x)*f-bounds.left)/CELL).toInt(),
                         floor((a.z+(b.z-a.z)*f-bounds.top)/CELL).toInt(),false)
                }
            }
            for(p in patches)p.triangles { a,b,c,label ->
                if(label==Surface.IGNORE)return@triangles
                val lo=minOf(a.y,b.y,c.y)-y; val hi=maxOf(a.y,b.y,c.y)-y
                if(hi<-.08 || lo>1.40)return@triangles
                val ax=(a.x-bounds.left)/CELL;val az=(a.z-bounds.top)/CELL
                val bx=(b.x-bounds.left)/CELL;val bz=(b.z-bounds.top)/CELL
                val cx=(c.x-bounds.left)/CELL;val cz=(c.z-bounds.top)/CELL
                val det=(bx-ax)*(cz-az)-(bz-az)*(cx-ax)
                val ground=label!=Surface.SOLID && lo>=-.075 && hi<.075 &&
                    (label==Surface.FLOOR || (hi-lo<.04 && abs(det)>.001 && max(abs(hi),abs(lo))<.046))
                if(!ground && hi<.065 && label!=Surface.SOLID)return@triangles
                // Wall projections can collapse to a line, including a table leg.
                if(!ground){edge(a,b);edge(b,c);edge(c,a)}
                if(abs(det)<1e-8)return@triangles
                for(j in max(1,minOf(az,bz,cz).toInt())..min(N-2,maxOf(az,bz,cz).toInt())){
                    for(i in max(1,minOf(ax,bx,cx).toInt())..min(N-2,maxOf(ax,bx,cx).toInt())){
                        val u=((i+.5-ax)*(cz-az)-(j+.5-az)*(cx-ax))/det
                        val v=((bx-ax)*(j+.5-az)-(bz-az)*(i+.5-ax))/det
                        if(u>=-1e-7 && v>=-1e-7 && u+v<=1.0000001)mark(i,j,ground)
                    }
                }
            }
            val distance=IntArray(cells.size){ if(cells[it]>0)N else 0 }
            for(k in N+1 until distance.size-N-1)if(distance[k]>0)
                distance[k]=1+minOf(distance[k-1],distance[k-N-1],distance[k-N],distance[k-N+1])
            for(k in distance.size-N-2 downTo N+1)if(distance[k]>0)
                distance[k]=min(distance[k],1+minOf(distance[k+1],distance[k+N-1],distance[k+N],distance[k+N+1]))
            return RoomFloor(bounds,y,distance,cells.count{ it>0 },cells.count{ it<0 })
        }
    }
}
