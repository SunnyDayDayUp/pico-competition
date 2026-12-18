"""Black-and-tan double coat painted in two perspective charts.
Distances are centimetres, the drawing coordinates are in portrait pixels.
Only vector landmarks and procedural grain enter the atlas.
"""
import numpy as np
from anatomy import coordinates, smooth, bell

def portrait(p):
    x,f,z=np.moveaxis(p,-1,0)
    # The frontal drawing and a profile drawing are pinned to the neutral
    # skull, so coat markings move with the skin through all six head axes.
    a=np.radians(5.7)
    q=24.6/(1-((f-25)*np.cos(a)+(z-46.7)*np.sin(a))/63)
    return np.abs(x)*q,350+q*((f-25)*np.sin(a)-(z-46.7)*np.cos(a))

def pigment(p,fiber,under,tip):
    world=coordinates(p)
    x,f,z=np.moveaxis(p,-1,0);x=np.abs(x)
    u,v=portrait(world)
    def edge(d,w):return smooth(.5+d/w)
    def ramp(t,pairs):
        xs,ys=zip(*pairs)
        return np.interp(t,xs,ys)
    def lay(rgb,alpha):
        nonlocal c
        c=c+(np.array(rgb)-c)*np.clip(alpha,0,1)[...,None]
    jitter=(fiber-.5)*4.61+(under-.5)*4.11+(tip-.5)*1.42
    a=u+.62*jitter;b=v+.86*jitter
    c=np.zeros_like(p)+[.085,.089,.107]
    # Frontal fur ridge and two separate tan rosettes. Hair at the outer
    # corner sweeps laterally, at the medial edge it points straight up.
    lay([.159,.161,.18],bell(a,22,16)*bell(b,281,65)*.55)
    lay([.048,.049,.06],bell(a,0,6)*bell(b,273,41)*.68)
    lay([.189,.199,.221],bell(a,0,42)*bell(b,375,37)*.76)
    orbit=bell(a,78,39)*bell(b,348,32)
    lay([.249,.25,.269],orbit)
    glints=edge(.75*fiber+.44*under+.24*tip-.797,.26)
    lay([.53,.52,.528],orbit*glints*.46)
    outer=bell(a,96,15)*bell(b,364-.46*(a-93),7.5)+.44*bell(a,78,17)*bell(b,370,6.2)
    lay([.699,.682,.675],outer*(.63+.53*glints))
    brow_x0=ramp(b,[(282,43),(293,35),(305,30),(317,31),(334,35),(343,39)])
    brow_x1=ramp(b,[(282,55),(293,60),(303,72),(311,73),(322,65),(341,47)])
    brow=edge(a-brow_x0,14)*edge(brow_x1-a,14)*edge(b-294,15)*edge(345-b,19)
    brow*=edge(f-29,2.5)*edge(z-45.1,1.0)
    lay([.678,.551,.426],brow*(.765+.156*under))
    lay([.772,.670,.564],brow*bell(b,302,14)*(.29+.26*glints))
    # A dark bridge comes down to the upper edge of the nose. Behind it
    # the warm band has a black notch followed by a higher ivory point.
    stop=ramp(a,[(0,411),(32,412),(43,410),(53,402),(65,409),(82,411),
                 (103,411),(123,415),(133,426),(137,390),(142,376),(151,383),(173,402)])
    # Flank chart compensates for the foreshortened far edge of the ruff.
    side_z=ramp(f,[(22,39.5),(26,41.71),(28.13,43.7),(29.76,44.14),
                  (30.55,44.31),(30.96,42.74),(31.79,43.45),(34.3,43.28),
                  (36.5,43.26),(38.9,43.47),(40,43.89)])
    side_weight=edge(x-4.79,2.16)*edge(36.4-f,4.1)
    delta=(b-stop)*(1-side_weight)+(side_z-z+.032*jitter)*23*side_weight
    cream=edge(delta+.78*jitter,17)*edge(f-27.40,2.46)
    lower=edge(z-35.48-.685*x+.074*jitter,2.38)
    chin=lower*edge(f-27.14,2.02)*edge(41.4-z,1.85)
    cream=np.maximum(cream*lower,chin*edge(3.59-x,2.23))
    lay([.713,.685,.657],cream)
    lay([.823,.788,.744],cream*edge(z-41.35,2.4)*.67)
    # Cream hairs overlap the tan undercoat. The ochre is restricted to
    # the front of the pad and does not continue into the rear cheek.
    gold=bell(delta,7.5,12.8)*edge(f-32.9,2.4)*edge(a-40,24)
    lay([.665,.491,.342],gold*.83)
    lay([.84,.763,.672],cream*edge(f-33,3.8)*bell(delta,31,20)*.54)
    lay([.827,.737,.626],cream*bell(f,29.7,1.8)*bell(z,42.9,1.5)*.62)
    # Smoke-grey lip roots and nasal fold, fading into pale lateral fur.
    lay([.427,.386,.378],edge(f-37.65,2.51)*edge(42-a,49)*edge(43.65-z,.95)*.79)

    lay([.275,.219,.223],bell(b,495,14)*bell(a,16,43)*edge(f-37,2)*.57)
    lay([.12,.115,.12],bell(a,0,2.91)*edge(b-457,7)*edge(f-37.2,1.25))
    # The nose bridge is a wedge of charcoal hairs, narrowing just behind
    # the pale break above the nose leather. Work in muzzle coordinates so
    # the dark stripe is also continuous from the three-quarter and top views.
    limit=ramp(f,[(32.3,3.3),(34,3.18),(35.6,3.02),(37,2.58),
                  (37.84,2.39),(38.8,2.18),(39.17,1.99),(39.48,1.6)])
    crown=ramp(f,[(32,45.1),(34,44.53),(35,44.07),(36,43.91),
                  (37.45,43.88),(38.4,43.79),(39.52,43.6)])
    depth=(z-crown)+.026*jitter
    shoulder=edge(f-32.37,2.19)*edge(39.34-f+.058*jitter+.091*x,.45)
    shoulder*=edge(46.01-z,1.44)
    blanket=edge(limit-x+.023*jitter,.68)*edge(depth,.53)*shoulder
    line=bell(x,0,.876)
    mask=np.stack((.116+.041*line,.114+.048*line,.139+.052*line),axis=-1)
    fade=.967+.033*edge(37-f,2.52)
    lay(mask,blanket*fade)
    lay([.741,.694,.637],bell(f,39.29+.036*x,.131)*edge(1.85-x,.85)*edge(depth,.42)*.52)
    # Short silvery flecks at the upper lid follow the orbital arch.
    arch=bell(a,81,23)*bell(b,326+.024*(a-73)**2,5.3)
    lay([.56,.548,.565],arch*(.14+.38*glints))
    lay([.704,.528,.35],bell(a,59,12)*bell(b,417,12)*edge(f-34,2)*.69)
    lay([.79,.74,.668],bell(a,82,22)*bell(b,434,13)*edge(f-34,2)*.44)
    lay([.81,.735,.656],bell(f,30.2,1.80)*bell(z,43.42,1.05)*.65)
    lay([.49,.444,.419],bell(a,34,29)*bell(b,482,20)*edge(f-37,2)*.43)
    lay([.70,.655,.608],bell(a,78,41)*bell(b,438,22)*edge(f-33.5,2)*.41)
    lay([.137,.135,.146],edge(f-33,3)*bell(b,392,13)*edge(45-a,32)*.5)
    lay([.175,.168,.178],bell(a,143,24)*bell(b,395,15)*.16)
    lay([.742,.659,.543],bell(f,30.37,1.12)*bell(z,43.4,1.65)*.66)
    lay([.198,.192,.211],bell(a,11,18)*bell(b,335,38)*.49)
    lay([.092,.088,.108],bell(f,31.73,.48)*bell(z,43.39,.86)*.80)
    lay([.188,.162,.163],bell(f,30.0,1.8)*bell(z,40.17,1.05)*.35)
    lay([.649,.492,.348],bell(f,36.67,1.48)*bell(z,43.56,.46)*.84)
    lay([.482,.459,.439],bell(a,18,31)*bell(b,402,5.6)*edge(f-37.7,2.37)*.63)
    lay([.745,.685,.594],bell(f,30.1,1.54)*bell(z,43.27,1.34)*.57)
    lay([.16,.146,.148],bell(f,28.8,2.2)*bell(z,39.85,1.33)*.26)
    lay([.171,.177,.205],bell(a,0,37)*bell(b,366,49)*.30)
    # Separate pale sideburns from the cheek and thin the bib at the throat.
    notch=bell(f,30.91,.47)*bell(x,6.26,1.19)*bell(z,43.57,1.21)
    lay([.091,.098,.124],notch*.87)
    lay([.083,.088,.111],bell(a,122,8)*bell(b,409,23)*edge(f-28,1.8)*.79)
    lay([.15,.153,.176],bell(a,21,15)*bell(b,347,39)*.22)
    # Darker below the cheek, with a pale pointed tuft immediately under the chin.
    jawline=edge(39.32-z+.27*x,1.82)*edge(29.57-f,3.35)*edge(f-24.,2.87)
    throat=edge(27.79-f+.13*jitter,2.53)*edge(40.06-z,2.73)
    lay([.057,.060,.074],np.maximum(throat*.97,jawline*.58))
    flash=bell(a,5.,56.)*edge(39.38-z,.96)*edge(z-36.1,2.36)*edge(f-27.6,1.91)
    lay([.799,.759,.709],flash*.92)
    # Pale hairs continue diagonally from the cheek point towards the chin.
    sideburn=edge(x-1.18,1.75)*edge(f-27.22-.19*x+.063*jitter,1.89)
    sideburn*=edge(42.2-z+.09*x,1.61)*edge(34.18-f,3.38)
    sideburn*=edge(z-35.71-.733*x+.059*jitter,2.73)
    lay([.773,.734,.692],sideburn*.838)
    # A warm thin border at the junction of the cream pad and the charcoal bridge.
    lay([.679,.517,.369],bell(depth,-.086,.264)*edge(f-35.5,1.5)*edge(38.51-f,1.74)*edge(x-1.53,.33)*.49)
    lay([.161,.171,.202],bell(a,20,16)*bell(b,385,27)*.41)
    lay([.215,.217,.245],bell(f,37.21,1.97)*edge(depth,.56)*bell(x,0,1.32)*.49)
    lay([.118,.119,.135],edge(28.57-f+.08*jitter,2.1)*edge(40.91-z+.06*x,2.14)*.85)
    lay([.775,.706,.653],bell(a,14,39)*bell(z,37.46,1.58)*edge(f-27.78,2.3)*.67)
    return c
