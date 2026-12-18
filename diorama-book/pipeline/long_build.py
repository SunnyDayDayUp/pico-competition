from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from long_stage import Stage
from valley_stage import valley

for page in map(int,sys.argv[sys.argv.index('--')+1:]):
    stage=Stage(page)
    if page==8:
        from grove07 import grove
        grove(stage)
    elif page in range(4,9):
        from memories import memory
        memory(stage)
    else:valley(stage)
    if page in (1,2,3,9,10,11,12):
        # Keep the low ink strokes clear of the actors' path and writing desk.
        for v in stage.p[19].data.vertices:
            x,y,z=v.co*100
            if -20<x<-.35 and -13<y<-1.5:
                v.co.z*=.76
    if page==2:
        from layers07 import alarm
        alarm(stage)
    if page==4:
        from town07 import town
        town(stage)
    if page in (1,2,4,9,11):
        from footwork import bake
        import bpy
        if page==4:bake(stage,bpy.data.objects['li'])
        else:
            bake(stage,bpy.data.objects['Attendant'])
            if page!=9:bake(stage,bpy.data.objects['Horse.001' if page==11 else 'Horse'],True)
    stage.finish()
