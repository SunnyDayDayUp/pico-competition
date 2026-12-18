"""Additional IK cycles for e2-neck. Foot motion is in metres relative to the ground."""
def bake(env):
    import math
    sin,cos,pi,rad=math.sin,math.cos,math.pi,math.radians
    act,loc,rot,linear,feet,forward,up,side,pose,blend=[env[k] for k in (
        'new_action','set_loc','set_rot','linear','FEET','FWD','UP','SIDE','pant_pose','blend')]
    def tail(t,amount):
        for i in range(4):
            rot('Tail.0'+str(i+1),[(forward,rad(amount*(1-i*.15))*sin(t-i*.54))],f)
    def mouth(opening):
        for part in ('Jaw','Tongue'):
            shift,q=blend(part,opening)
            env['pb'][part].location=shift
            env['pb'][part].keyframe_insert('location',frame=f)
            rot(part,[],f,local=q)
    run=act('Run')
    # Flight trot. Two diagonal stance pairs. 1.85 m/s, 0.4 s per stride.
    contact=.37
    stride=1.85*contact*.4
    for f in range(13):
        t=f/12
        w=2*pi*t
        for name in feet:
            front='Front' in name
            p=(t+(.5 if front==name.endswith('.L') else 0))%1
            swing=max(0,(p-contact)/(1-contact))
            lift=sin(pi*swing)
            if p<=contact:
                x=stride*(.5-p/contact)
            else:
                # Hermite curve keeps the paws moving backwards at toe-off and touch-down.
                x=stride*(-.5+env['smooth'](swing)-swing*(1-swing)*(1-2*swing)*(1-contact)/contact)
            loc(name,forward*(x+(.018 if front else 0))+up*((.082 if front else .069)*lift),f)
            rot(name,[(side,rad(46 if front else 28)*lift*(1.35-swing))],f)
            if front:loc('Scapula'+name[-2:],forward*.28*x+up*.009*lift,f)
        bob=-cos(2*w-2*pi*contact)
        loc('Pelvis',up*(-.007+.015*bob)+side*.004*sin(w),f)
        rot('Pelvis',[(up,rad(4)*cos(w)),(side,.026*bob)],f)
        rot('Spine',[(up,-.07*cos(w)),(side,-.022*bob)],f)
        rot('Chest',[(forward,.05*sin(w)),(up,-.054*cos(w))],f)
        rot('Neck',[(side,.09+.04*sin(2*w))],f)
        rot('Head',[(side,-.086-.036*sin(2*w+.5))],f)
        for sign in ('.L','.R'):rot('Ear'+sign,[(side,-.12+.055*sin(2*w))],f)
        tail(w,10)
        mouth(.68+.05*bob)
    linear(run)
    jump=act('Jump')
    for f in range(19):
        t=f/18
        flex=sin(pi*t)**1.2
        extend=sin(2*pi*t)
        loc('Pelvis',up*(-.022*abs(extend)+.018*flex),f)
        rot('Pelvis',[(side,-.11*extend)],f)
        rot('Spine',[(side,.05*flex)],f)
        rot('Neck',[(side,-.14*extend)],f)
        rot('Head',[(side,.105*extend)],f)
        for name in feet:
            front='Front' in name
            bend=sin(pi*min(1,max(0,(t+(0 if front else -.14))/.86)))**1.15
            loc(name,up*(.097*bend)+forward*((.04*flex-.05*extend) if front else (-.07*extend+.034*flex)),f)
            rot(name,[(side,rad(43 if front else 28)*bend)],f)
        for i in range(4):rot('Tail.0'+str(i+1),[(side,.095*extend)],f)
        mouth(.42*flex)
    linear(jump)
    # Lower the shoulders and curve the neck towards the ball, keeping all
    # four feet grounded through the existing wrist and hock IK chains.
    pick=act('Pick')
    for f in range(25):
        t=f/24
        k=sin(pi*t)**2
        env['rest_feet'](f)
        for foot in feet:
            if 'Front' in foot:loc(foot,up*(.017*k),f)
        loc('Pelvis',up*(-.023*k),f)
        for bone,a in [('Spine',.132),('Chest',.128),('Neck',.91),('Nape',.46),('Head',-.32)]:
            rot(bone,[(side,a*k)],f)
        tail(2*pi*t,7)
        mouth(.94*k)
    linear(pick)
    return run,jump,pick
