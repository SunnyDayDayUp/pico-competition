// Shared outline in millimetres for the water, the bank and the reeds.
export function shore(u){
 const z=186-425*u
 const left=248+28*Math.max(0,(z-139)/47)
 const right=left+(104+21*Math.sin(12*u)+9*Math.cos(33*u))*Math.sin(Math.PI*u)**.43
 return {left,right,z}
}
