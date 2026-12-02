"""Shipyard refit of H01 for the six-second freight shot. All dimensions are km."""
from math import ceil, cos, pi, sin, tau
from random import Random

import bpy
from mathutils import Vector

from intake_detail import Works


LOCAL_MASTER = 'Film 04 | Pelagic shipyard fit'
DISTRICTS = 'Pelagic | Cargo containment and transfer works'
X, Y, Z = (Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
DARK, IRON, DECK, EDGE, RUBBER, OCHRE, RUST, BONE, CERAMIC, PATCH, WARM, COLD = range(12)
FURNACE_GLASS, SHOP_GLASS = 12,13


def palette():
    names = ('Pelagic finish | Manganese rail steel', 'Pelagic finish | Forged and heat-treated iron',
             'Pelagic finish | Removable mill covers', 'Pelagic finish | Turned flange edges',
             'Pelagic finish | Phenolic seal and lubrication channel', 'Pelagic finish | Fired ochre safety enamel',
             'Pelagic finish | Exposed red-brown primer', 'HW / Freight | weathered bone ceramic',
             'HW / Vessels | abraded ceramic', 'HW / Vessels | replacement cladding',
             'Pelagic finish | Slit amber', 'Pelagic finish | Service white')
    mats=[bpy.data.materials[n] for n in names]
    # The bright rolled metal belongs on the chafing edges. Thick immersed
    # ceramic and long-weathered sacrificial plates reflect a much wider lobe.
    for index, label, color, metal, rough in (
            (BONE,'Lime-grey fired insulation',(.35,.36,.324),.16,.66),
            (CERAMIC,'Exhaust-stained pressure tiles',(.24,.257,.244),.19,.73),
            (PATCH,'Replacement silicate faces',(.47,.457,.395),.20,.61),
            (OCHRE,'Depleted ochre jacket paint',(.316,.146,.066),.32,.65)):
        name='Pelagic refit | '+label
        if existing:=bpy.data.materials.get(name):
            mats[index]=existing
            continue
        m=bpy.data.materials[names[BONE if index==OCHRE else index]].copy()
        m.name=name
        b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        b.inputs['Metallic'].default_value=metal
        b.inputs['Roughness'].default_value=rough
        ramp=b.inputs['Base Color'].links[0].from_node.color_ramp
        for e,factor in zip(ramp.elements,(.55,.90,1.09)):
            e.color=(*(c*factor for c in color),1)
        mats[index]=m
    for title,rgb,strength in (('Kiln-side workshop glazing',(1,.49,.18),5.2),
                               ('Occupied deck glazing',(.72,.84,.86),4.4)):
        name='Pelagic refit | '+title
        m=bpy.data.materials.get(name)
        if m is None:
            m=bpy.data.materials.new(name);m.use_nodes=True
            b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            b.inputs['Base Color'].default_value=(.09,.11,.10,1)
            b.inputs['Emission Color'].default_value=(*rgb,1)
            b.inputs['Emission Strength'].default_value=strength
        mats.append(m)
    return mats


def facade(g,rng,center,along,up,width,rows,phase=0):
    """Glazed bays in work blocks. Several 18–34 m panes per maintenance bay."""
    center,along,up=Vector(center),Vector(along).normalized(),Vector(up).normalized()
    normal=along.cross(up)
    def rectangle(p,w,h,mat):
        q=g.vertices(p+along*(s*w)+up*(t*h) for s,t in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)))
        g.face((q,q+1,q+2,q+3),mat)
    height=rows*.097+.11
    rectangle(center,width,height,RUBBER)
    groups=max(2,int(width/.47))
    for j in range(groups):
        occupancy=rng.uniform(.30,.91)
        for row in range(rows):
            for i in range(5):
                if rng.random()>occupancy:continue
                x=((j+.13+.146*i)/groups-.5)*width
                y=(row-(rows-1)*.5)*.097
                p=center+along*x+up*y+normal*.019
                rectangle(p,.058 if i%3 else .035,.029 if i%4 else .018,
                          FURNACE_GLASS if (j+row+phase)%7 in (0,1) else SHOP_GLASS)


class Shell:
    """Developed pressure-vessel surface, with distance along the circumference in km."""
    def __init__(self, x, y, z, r, length):
        self.x, self.y, self.z, self.r, self.length = x, y, z, r, length

    def surface(self, u, v, h):
        # The endcaps taper towards the axial transfer valve. Follow the
        # actual spun profile, rather than projecting flat tiles across it.
        end = .5 - abs(v) / self.length
        radius = self.r
        for (a, ra), (b, rb) in zip(self.section, self.section[1:]):
            if end < b:
                radius *= ra + (rb - ra) * max(0., (end-a)/(b-a))
                break
        ang = u / self.r
        return (self.x+(radius+h)*cos(ang), self.y+(radius+h)*sin(ang), self.z+v)

    section = ((0.,.25),(.018,.54),(.053,.84),(.09,.975),(.13,1.),(.51,1.))

    def slab(self,g,u0,u1,v0,v1,base,top,mat,cut=.10):
        """Relieved ends and a curved face, with a narrow dark vertical edge."""
        chamfer = min(cut, (u1-u0)*.19, (v1-v0)*.2)
        count = max(1, ceil((u1-u0)/1.4))
        xs = [u0] + [u0+chamfer+(u1-u0-2*chamfer)*i/count for i in range(count+1)] + [u1]
        start = g.vertices(self.surface(u, v, h) for i,u in enumerate(xs)
                           for inset in [chamfer if i in (0,len(xs)-1) else 0.]
                           for v,h in ((v0+inset,base),(v0+inset,top),(v1-inset,top),(v1-inset,base)))
        for i in range(len(xs)-1):
            a = start + i*4
            g.face((a+1,a+5,a+6,a+2),mat,True)
            g.face((a,a+4,a+5,a+1),IRON)
            g.face((a+2,a+6,a+7,a+3),IRON)
        g.face(tuple(start+i for i in (0,1,2,3)),IRON)
        g.face(tuple(start+4*(len(xs)-1)+i for i in (3,2,1,0)),IRON)


def pressure_fields(skin,structure,marks,sh,bank,rng):
    # Seven bulkheads are the large-scale rhythm. The individual insulator
    # courses cross their subdivisions. Leave longitudinal access lanes between
    # adjacent fields and expose selected galleries down to their dark floors.
    count=16 if bank==2 else 18
    step=tau*sh.r/count
    bottom,top=-.369*sh.length,.369*sh.length
    bounds=[bottom+(top-bottom)*t for t in (0,.126,.273,.409,.595,.732,.894,1.)]
    phase=(.17,.41,.12)[bank]
    for bay,(v0,v1) in enumerate(zip(bounds,bounds[1:])):
        half=(v0+v1)*.5
        for j in range(count):
            start=sh.r*phase+j*step
            # The dark under-jacket remains visible between floating insulators.
            sh.slab(skin,start,start+step,v0,v1,.40,.69,DARK,.045)
            if (j in (2,6,12) and bay in (1,2,3,4,5)) or (j in (0,8) and bay in (2,5)):
                # Open cells of the thermal bypass: louver roof, inspection
                # access and side walls cast distinct kilometre-scale shadows.
                sh.slab(structure,start+.13,start+.44,v0+.14,v1-.18,.69,1.21,DECK,.085)
                sh.slab(structure,start+step-.53,start+step-.19,v0+.18,v1-.14,.69,1.09,EDGE,.08)
                blades=max(3,round((v1-v0)/.98))
                for n in range(blades):
                    v=v0+(n+.5)*(v1-v0)/blades
                    sh.slab(structure,start+.55,start+step-.71,v-.17,v+.15,.70,1.02,IRON,.09)
                if bay in (2,4) and j not in (8,12):
                    for n in range(5):
                        v=v0+.76+n*.48
                        sh.slab(marks,start+.19,start+.37,v,v+.25,1.205,1.23,WARM if n==0 else COLD,.02)
                continue
            broad = rng.choice((BONE,BONE,BONE,CERAMIC,DECK,PATCH))
            # The old ochre cargo bands become a limited set of removable
            # valve-bay covers; their subdivisions still carry the old colour.
            striped = bay == (2 if bank==2 else 1) and (j+bank)%7!=5
            broad = OCHRE if striped else broad
            cuts=[v0+.22]
            axial=3 if v1-v0 > 8.8 else 2
            for row in range(1,axial):
                cuts.append(v0+(v1-v0)*(row+rng.uniform(-.16,.16))/axial)
            cuts.append(v1-.22)
            for row,(a,b) in enumerate(zip(cuts,cuts[1:])):
                edge=start+step*rng.uniform(.37,.68)
                pieces=[(start+.12,edge-.045),(edge+.045,start+step-.11)] if (j+row+bay)%4 else [(start+.12,start+step-.11)]
                for k,(ul,ur) in enumerate(pieces):
                    m=broad if rng.random()<.83 else (RUST if striped else rng.choice((BONE,CERAMIC,DECK)))
                    h=.79+rng.uniform(.015,.20)
                    sh.slab(skin,ul,ur,a+.052,b-.052,.67,h,m,.145)
                    if (j+bay+row+k)%8==2 and ur-ul>1.45 and b-a>1.9:
                        sh.slab(marks,ul+.26,ul+.43,a+.37,a+1.13,h,h+.024,IRON,.025)
                        sh.slab(marks,ul+.50,ul+.59,a+.37,a+.87,h,h+.024,CERAMIC,.017)
            if (j+bay)%4==0:
                sh.slab(structure,start+.55,start+step-.3,half-.11,half+.14,.96,1.11,DECK,.06)
        # Hoop belts transmit load between the bulkheads and the docking ribs.
        for j in range(count):
            start=sh.r*phase+j*step
            sh.slab(structure,start+.04,start+step-.06,v0-.17,v0+.15,.74,1.04,EDGE if j%5==0 else DECK,.05)


def dome_manifolds(skin,structure,marks,sh,bank,rng):
    # Field-welded petals and groups of slender meridional ribs continue down
    # the tapered shoulders, and terminate in a multitube transfer face.
    for end in (-1,1):
        radial_courses=(.370,.408,.445,.470,.482)
        for band,(near,far) in enumerate(zip(radial_courses,radial_courses[1:])):
            sectors=20 if band<2 else 16
            for j in range(sectors):
                u0=sh.r*tau*((j/ sectors)+band*.009)
                u1=u0+sh.r*tau/sectors
                a,b=sorted((end*sh.length*near,end*sh.length*far))
                mat=rng.choice((CERAMIC,CERAMIC,BONE,DECK,PATCH))
                az=((u0+u1)*.5/sh.r)%tau
                opened=end>0 and (
                    (bank==1 and band in (0,1,2) and .60<az<1.57) or
                    (bank==2 and band in (1,2,3) and 1.00<az<2.26) or
                    (bank==0 and band==2 and .08<az<1.2))
                if opened:
                    sh.slab(skin,u0+.035,u1-.045,a+.055,b-.055,.19,.32,DARK,.12)
                    # The hatches step down the shoulder in different sized
                    # groups. A dark well carries valve tubes and a grille.
                    for k in range(6):
                        u=u0+(u1-u0)*(k+.45)/6
                        sh.slab(structure,u,u+.12,a+.20,b-.16,.31,.67,DECK if k%4 else EDGE,.03)
                    sh.slab(structure,u0+.1,u1-.09,b-.42,b-.13,.35,.73,IRON,.08)
                else:
                    h=.44+rng.uniform(0,.14)
                    # Small arc sheets follow the petal rather than one large
                    # bare checker. Adjacent replacement sectors share a tone.
                    split=(u0+u1)*.5+rng.uniform(-.22,.22)
                    for k,(l,r) in enumerate(((u0+.035,split-.037),(split+.037,u1-.04))):
                        sh.slab(skin,l,r,a+.055,b-.055,.19,h,mat if k==0 or j%4 else CERAMIC,.10)
                    if end>0 and (band+j)%3==0:
                        for k in range(5):
                            u=u0+.43+k*.19
                            sh.slab(marks,u,u+.075,a+.24,a+.76+(k==2)*.22,h,h+.028,IRON,.018)
                if j%4 in (0,1):
                    sh.slab(structure,u0+.17,u0+.47,a+.08,b-.10,.47,.79,DECK,.065)
        if end<0:continue
        # Illuminated maintenance arc with structural breaks on a forward
        # shoulder. Normal and up follow the real tangent plane of the dome.
        f=.437 if bank!=2 else .402
        for j,ang in enumerate((.48,.88,1.28,1.68,2.08)):
            u=sh.r*ang
            v=sh.length*f
            sh.slab(structure,u-1.38,u+1.38,v-.38,v+.40,.43,.82,IRON,.13)
            p=Vector(sh.surface(u,v,.94))
            horiz=(Vector(sh.surface(u+.012,v,.94))-p).normalized()
            rising=(Vector(sh.surface(u,v+.012,.94))-p).normalized()
            facade(marks,rng,p,horiz,rising,1.78 if j%2 else 2.37,4+(j+bank)%3,j)
        z=sh.z+sh.length*.5
        axis=Vector((sh.x,sh.y,z))
        r=sh.r
        structure.profile(axis+Z*2.42,axis+Z*2.85,
                          [(0,r*.423),(.18,r*.445),(.9,r*.438),(1,r*.412)],DARK,48)
        structure.hoop(axis+Z*2.87,Z,r*.37,.11,EDGE,52)
        # Pressure-header block with three cylinders and splayed clamp jaws.
        for i in range(3):
            angle=tau*i/3+.46*bank
            dx,dy=r*.177*cos(angle),r*.177*sin(angle)
            p=axis+Vector((dx,dy,2.82))
            outer=r*.132
            structure.profile(p,p+Z*.29,[(0,outer),(.3,outer*1.08),(1,outer)],IRON,20)
            structure.hoop(p+Z*.42,Z,outer*.89,.14,DECK,24)
            for k in range(-2,3):
                x=k*outer*.25
                dist=((outer*.71)**2-x**2)**.5
                structure.girder(p+Vector((x,-dist,.33)),p+Vector((x,dist,.33)),.12,.14,RUBBER)
        for j in range(18):
            ang=tau*j/18
            p=axis+Vector((r*.395*cos(ang),r*.395*sin(ang),2.86))
            structure.girder(p,p+Z*.14,.23,.30,EDGE)
            if j in (4,5,12):
                marks.girder(p+Z*.15,p+Z*.19,.16,.18,WARM)


def saddle_girders(g,sh,bank):
    """Paired forked pressure saddles. Their open webs transfer load into the keel."""
    for station,skew in ((-.232,1.),(.197,-1.)):
        frames=[]
        for j in range(27):
            t=j/26
            # The converging rails collect on the outer springline and spread
            # to separate shoes at the sill, rather than encircling the tank.
            angle=(-.49+3.41*t) if bank!=0 else (-2.72+3.24*t)
            u=angle*sh.r
            v=sh.length*station+skew*(3.8*sin(pi*t)-2.2*t)
            width=1.46+2.48*(.5+.5*cos(t*tau+.37))**1.3
            height=1.71+1.04*sin(pi*t)**.7
            a,b=sh.surface(u,v-width/2,height),sh.surface(u,v+width/2,height)
            feet=(sh.surface(u,v-width/2,.91),sh.surface(u,v+width/2,.91))
            frames.append((a,b,*feet))
            if j%3==0:
                g.girder(a,feet[0],.46,.45,IRON)
                g.girder(b,feet[1],.46,.45,IRON)
                g.girder(a,b,.58,.29,DECK)
            if j and j%4==0:
                g.girder(frames[-2][0],b,.38,.22,IRON)
        for i,(prev,following) in enumerate(zip(frames,frames[1:])):
            for side in (0,1):
                g.girder(prev[side],following[side],.49,.55,DECK if (i+1)%9 else EDGE)
                g.girder(prev[side+2],following[side+2],.41,.46,IRON)
                g.girder(prev[side],following[side+2],.22,.23,IRON)


def transfer_gallery(g,lights,sh,bank):
    """Bypass trunk, isolation bays and traffic deck laid along the outer wall."""
    # A heavy crooked collector with a roof and visible underside differentiates
    # the white storage mass from the structure that empties it at the terminal.
    layout=(
        ((-.32,1.83),(-.24,1.83),(-.17,1.67),(.13,1.67),(.195,1.80),(.307,1.80)),
        ((-.33,1.06),(-.235,1.06),(-.162,.89),(.086,.89),(.154,1.13),(.323,1.13)),
        ((-.275,.54),(-.212,.54),(-.133,.77),(.074,.77),(.162,.59),(.294,.59))
    )[bank]
    rows=[]
    for f,angle in layout:
        v,u=f*sh.length,angle*sh.r
        rows.append([Vector(sh.surface(u+w,v,h)) for w,h in
                     ((-1.64,.89),(-1.56,2.12),(-.96,2.62),(1.43,2.62),(1.78,2.10),(1.74,.89))])
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        for j in range(5):
            k=g.vertices((a[j],a[j+1],b[j+1],b[j]))
            g.face((k,k+1,k+2,k+3),DARK if j in (0,4) else (IRON if j==2 else DECK))
        # High shadow casting roof lips and an exposed outside highline.
        for j in (1,3):
            g.girder(a[j],b[j],.27,.33,EDGE if j==1 else RUST)
        length=(b[1]-a[1]).length
        bays=max(2,round(length/1.25))
        for j in range(bays):
            t=(j+.44)/bays
            low=a[0].lerp(b[0],t)
            crown=a[1].lerp(b[1],t)
            g.girder(low,crown,.24,.19,DECK)
            if (j+2*i)%5 not in (0,1):continue
            p=low.lerp(crown,.58)
            along=(b[0]-a[0]).normalized()
            lights.girder(p-along*.19,p+along*.19,.17,.14,WARM if i==2 else COLD)
    for p,ang in (layout[0],layout[-1]):
        v,u=p*sh.length,ang*sh.r
        sh.slab(g,u-2.35,u+2.35,v-1.2,v+1.2,.86,2.96,IRON,.54)
        sh.slab(g,u-1.62,u+1.58,v-.85,v+.83,2.91,3.25,DECK,.37)
        for j in range(6):
            w=u-1.32+j*.48
            sh.slab(g,w,w+.16,v-.58,v+.56,3.23,3.41,EDGE,.05)


def collector_quay(g,lights,rng):
    # Frame is built from the actual two tank axes. Positive transverse points
    # to the Atlantic reservoir, negative transverse to the service vessel.
    u=Vector((-16.,11.8,0)).normalized()
    n=u.cross(Z).normalized()
    origin=Vector((44,5.9,0))+n*10.45
    for geom in (g,lights):geom.frame(origin,(u,Z,n))
    # A deep side truss crosses the valley diagonally, with the lower chord
    # expressed in silhouette along the exposed edge. Leave the bays open:
    # looking towards +Z one can see the cargo plumbing through both levels.
    spine=((-3.8,-24.),(-3.8,-16.),(-1.55,-10.),(-1.55,10.4),(.75,16.1),(.75,31.2))
    def across_chain(width,offset,z):
        return [Vector((x+offset*width,y,z)) for x,y in spine]
    for sign in (-1,1):
        upper=across_chain(2.75,sign,3.10)
        lower=across_chain(2.52,sign,-1.52)
        for a,b,c,d in zip(lower,lower[1:],upper,upper[1:]):
            g.girder(a,b,.56,.50,DARK)
            g.girder(c,d,.69,.50,DECK)
            bays=max(2,round((b-a).length/2.6))
            for j in range(bays):
                f=j/bays;h=(j+1)/bays
                g.girder(a.lerp(b,f),c.lerp(d,f),.33,.34,IRON)
                g.girder(a.lerp(b,f) if j%2==0 else c.lerp(d,f),
                         c.lerp(d,h) if j%2==0 else a.lerp(b,h),.37,.38,DECK)
                if (j%3)!=1:
                    p=c.lerp(d,(f+h)*.5)
                    lights.girder(p+Vector((sign*.34,-.22,-.39)),
                                  p+Vector((sign*.34,.22,-.39)),.19,.18,COLD if j%5 else WARM)
    for shift in (-.67,.95):
        pts=[(x+shift,y,.27) for x,y in spine]
        g.path(pts,.67 if shift>0 else .48,IRON if shift>0 else RUST,14)
        for a,b in zip(pts,pts[1:]):
            a,b=Vector(a),Vector(b)
            d=(b-a).normalized()
            for t in (.18,.73):
                p=a.lerp(b,t)
                r=.79 if shift>0 else .63
                g.profile(p,p+d*.23,[(0,r*.86),(.2,r),(.82,r),(1,r*.86)],EDGE,16)
    # Two cross-gallery pipe bridges, landed on dissimilar transfer wells.
    # Asymmetrical girder depth and roof cover make each depot recognizable.
    for station,left,right,dy,roof in ((-17.5,-10.8,8.8,4.2,2.05),(19.4,-8.7,11.2,-3.3,2.75)):
        a,b=Vector((left,station,roof)),Vector((right,station+dy,roof))
        for sign in (-1,1):
            side=Vector((0,sign*1.77,0))
            lo=a+side-Vector((0,0,2.09));hi=b+side-Vector((0,0,2.09))
            g.girder(a+side,b+side,.56,.54,DECK)
            g.girder(lo,hi,.46,.48,DARK)
            for j in range(9):
                f=j/9;h=(j+1)/9
                p=lo.lerp(hi,f);q=(a+side).lerp(b+side,h)
                g.girder(p,q,.27,.31,IRON)
        for k in (-1,1):
            side=Vector((0,k*.65,-1.12))
            g.rod(a+side,b+side,.46 if k==1 else .35,DECK if k==1 else RUST,14)
        for x,yy,low in ((left,station,-2.03),(right,station+dy,-.32)):
            g.deck(x,yy,low-.32,4.9,6.55,.61,IRON,.41)
            for side in (-1,1):
                g.deck(x,yy+side*2.3,low,3.65,.88,roof-low+.64,IRON,.26)
            g.deck(x-.22,yy,roof+.56,4.44,6.01,.69,DECK,.31)
            g.profile((x+.24,yy+.30,roof+1.21),(x+.24,yy+.30,roof+2.06),
                      [(0,1.31),(.25,1.51),(.66,1.42),(1,1.06)],IRON,16)
            for j in range(3):
                g.deck(x-.76+j*.34,yy+.24,roof+2.03,.16,1.39,.17,EDGE)
    # The separating station sits on only one side of the trough. Its
    # cantilevered sheds leave deep black apertures above the pressure cells.
    for plant,(x,yy,w,ln,height) in enumerate(((-1.43,-18.8,7.5,9.65,4.12),(-.88,6.54,7.45,13.32,4.65),
                             (1.76,25.16,6.04,8.12,3.38))):
        g.deck(x,yy,1.78,w+.57,ln,.52,DARK,.26)
        for sign in (-1,1):
            side=x+sign*(w*.5-.61)
            for j in range(5):
                pos=yy+ln*(j-2)*.19
                g.deck(side,pos,2.24,1.13,.59,height-1.05,IRON,.27)
            for z in (3.0,3.81):
                g.deck(side,yy,z,.99,ln-.38,.22,DECK,.16)
                for j in range(14):
                    if (j in (4,5,11)) or rng.random()<.20:continue
                    pos=yy+(j-6.5)*ln*.062
                    lights.deck(side+sign*.52,pos,z+.20,.08,.24,.15,COLD if (j+int(yy))%7 else WARM,.06)
        # The camera approaches these forward ends. Service floors on both
        # the ends and the roof wells survive the long-angle view into the hub.
        for row in range(2):
            h=3.15+row*.76
            g.deck(x,yy+ln*.443,h-.33,w*.86,.58,.71,IRON,.14)
            facade(lights,rng,(x,yy+ln*.443+.303,h),-X,Z,w*.77,5,row+plant)
        if plant==0:
            # A partly open unloading shed. A bridge crane lifts the small
            # transfer cassette clear of an open bay; the gantry is triangulated.
            g.deck(x+w*.24,yy,height+.84,w*.52,ln+.56,.47,DECK,.34)
            for sx in (-1,1):
                for sy in (-1,1):
                    base=Vector((x+sx*w*.43,yy+sy*ln*.34,height+.44))
                    crown=base+Vector((-.54*sx,0,2.91))
                    g.girder(base,crown,.27,.34,IRON)
                    g.girder(base+Vector((0,-.65*sy,0)),crown,.21,.23,DECK)
                g.girder((x+sx*(w*.43-.54),yy-ln*.39,height+3.36),
                         (x+sx*(w*.43-.54),yy+ln*.39,height+3.36),.35,.30,DECK)
            g.frame_truss((x-w*.43+.47,yy+1.2,height+3.56),(x+w*.43-.47,yy+1.2,height+3.56),
                          .72,.72,.71,7,.10,DECK,False)
            g.deck(x-.79,yy+1.2,height+3.1,.94,.83,.26,IRON,.22)
            g.rod((x-.79,yy+1.2,height+3.10),(x-.79,yy+1.2,height+1.18),.069,EDGE,8)
            g.deck(x-.79,yy+1.2,height+.51,1.29,2.43,.73,RUST,.44)
        elif plant==1:
            g.deck(x,yy,height+.84,w+.23,ln+.56,.43,DECK,.36)
            for j in range(6):
                pos=yy+(j-2.5)*ln*.138
                # Shallow sloping roof with an exposed glazed end, rather than
                # three prominent identical ribs across the roof.
                ax=x+.47 if j<2 else x-.39
                h=height+1.27
                p=g.vertices(((ax-w*.32,pos-.75,h),(ax+w*.27,pos-.75,h),
                              (ax+w*.27,pos+.65,h+.62),(ax-w*.32,pos+.65,h+.62)))
                g.face((p,p+1,p+2,p+3),DECK if j%4 else CERAMIC)
                facade(lights,rng,(ax-.16,pos+.67,h+.30),-X,Z,w*.56,4,j)
        else:
            # The forward plenum has a stepped circular seal, offset valves
            # and two short vertical expansion stacks on a low plated deck.
            g.deck(x,yy,height+.84,w+.23,ln+.56,.52,IRON,.36)
            p=Vector((x-.58,yy+.46,height+1.33))
            g.profile(p,p+Z*.87,[(0,1.71),(.18,1.83),(.40,1.30),(.87,1.29),(1,1.17)],DECK,28)
            g.hoop(p+Z*.83,Z,1.10,.087,EDGE,32)
            for k in range(5):
                g.girder(p+Vector((-.75+k*.34,-.56,.91)),p+Vector((-.75+k*.34,.56,.91)),.11,.13,IRON)
            for k in range(2):
                loc=Vector((x+1.11+k*.69,yy-1.71,height+1.34))
                g.profile(loc,loc+Z*(1.57-.46*k),[(0,.52),(.18,.56),(.26,.40),(.8,.36),(.94,.45),(1,.40)],DECK,16)
                g.rod(loc+Z*.31,loc+Vector((0,1.43,.31)),.19,RUST,12)
            for j in range(7):
                g.deck(x+.26+j*.22,yy+2.81,height+1.36,.09,1.30,.17,DECK,.05)
    # Windows at the service-vessel and reservoir bridgeheads mark the scale
    # of the cross bridges, with warm and cool shifts occupying adjacent decks.
    for x,yy in ((-10.8,-17.5),(8.8,-13.3),(-8.7,19.4),(11.2,16.1)):
        facade(lights,rng,(x,yy+2.76,1.72),-X,Z,2.95,4,int(abs(yy)))
    for geom in (g,lights):geom.frame()


def dorsal_port(structure,marks,rng):
    # A continuous transfer deck and two open rail bridges replace the reading
    # of a handle on the pressure case. Its three works have different plans.
    for g in (structure,marks):
        g.frame(Vector((61.7,0,0)),(Y,Z,X))
    for terminal,(y,length,width,rise) in enumerate(((-15.,15.,9.0,3.0),(5.,15.,7.7,3.65),(31.4,18.8,8.7,3.2))):
        structure.deck(0,y,-.38,width+1.9,length+1.5,1.13,DARK,.28)
        structure.deck(-.20,y+.25,.72,width-.05,length,.48,DECK,.20)
        for side in (-1,1):
            x=side*(width*.5-.9)
            for k in range(5):
                yy=y+(k-2)*length*.168
                structure.deck(x,yy,1.12,1.43,length*.112,rise-1.08,IRON,.21)
                if k<4:
                    marks.deck(x+side*.34,yy+.48,1.80,.48,.45,.24,COLD if k%3 else WARM)
        for level in (1.52,2.19):
            structure.deck(-.10,y,level,width+.31,length-.12,.21,DECK,.24)
        structure.deck(-.22,y,rise-.12,width-.31,length-.58,.65,DECK,.28)
        structure.deck(-.62,y-.59,rise+.53,width*.69,length*.63,.48,CERAMIC,.24)
        if terminal==0:
            for side in (-1,1):
                for k in range(5):
                    xx=-.65+side*width*.125
                    pos=y-length*.21+k*length*.085
                    p=Vector((xx,pos,rise+.99))
                    structure.hoop(p+Z*.16,Z,.50,.10,DECK,16)
                    structure.girder(p-X*.38+Z*.15,p+X*.38+Z*.15,.108,.12,DECK)
        elif terminal==1:
            for j in range(2):
                for k in range(13):
                    xx=-1.44+j*1.72
                    pos=y-length*.21+k*length*.041
                    structure.deck(xx,pos,rise+1.0,width*.18,.14,.16,IRON,.18)
        else:
            for j in range(5):
                xx=-1.83+j*.51
                structure.path([(xx,y-length*.22,rise+1.11),(xx,y+length*.02,rise+1.11),
                                (xx+.46,y+length*.06,rise+1.11),(xx+.46,y+length*.19,rise+1.11)],
                               .16 if j==0 else .10,EDGE if j in (1,3) else IRON)
        for level in (2.04,2.85):
            structure.deck(-.13,y+length*.46,level-.32,width*.67,.44,.61,IRON,.2)
            facade(marks,rng,(-.13,y+length*.46+.24,level),-X,Z,width*.57,4,terminal)
        # One taller distribution house per quay, deliberately off-centre.
        x=-width*.19
        yy=y+length*.30
        structure.deck(x,yy,rise+.47,width*.45,length*.22,1.51,IRON,.28)
        structure.deck(x+.19,yy+.19,rise+1.97,width*.40,length*.19,.39,DECK,.30)
        for k in range(5):
            if rng.random()<.22:continue
            marks.deck(x+width*.228,yy+(.20*k-.43)*length*.18,rise+.96,.09,.18,.25,WARM if k==0 else COLD)
    for y0,y1 in ((-7.65,-2.4),(12.45,22.15)):
        for side in (-1,1):
            x=side*3.1
            for h in (1.32,3.05):
                structure.girder((x,y0,h),(x,y1,h),.34,.29,DECK)
            for i in range(4):
                a=y0+i*(y1-y0)/4
                b=y0+(i+1)*(y1-y0)/4
                structure.girder((x,a,1.32 if i%2==0 else 3.05),(x,b,3.05 if i%2==0 else 1.32),.21,.22,IRON)
    for g in (structure,marks):
        g.frame()


def install(shot):
    hero=shot.objects['Film 04 | H01 · Atlantic water and ore']
    master=hero.instance_collection
    if master.children.get(DISTRICTS):
        return master
    master=master.copy()
    master.name=LOCAL_MASTER
    hero.instance_collection=master
    group=bpy.data.collections.new(DISTRICTS)
    master.children.link(group)
    rng=Random(4937)
    mats=palette()
    skin,structure,marks=(Works(mats) for _ in range(3))
    tanks=((36,-11.8,-3,10.7,93),(36,11.8,-3,10.7,93),(52,0,10,8.8,76))
    for bank,tank in enumerate(tanks):
        shell=Shell(*tank)
        pressure_fields(skin,structure,marks,shell,bank,rng)
        dome_manifolds(skin,structure,marks,shell,bank,rng)
        saddle_girders(structure,shell,bank)
        transfer_gallery(structure,marks,shell,bank)
    dorsal_port(structure,marks,rng)
    collector_quay(structure,marks,rng)
    skin.finish('Pelagic | Insulated fields and petalled vessel shoulders',group)
    structure.finish('Pelagic | Open thermal bypasses, longitudinal port and transfer headers',group)
    marks.finish('Pelagic | Work galleries, survey marks and operating lights',group)
    group['Fabrication units']='km; paired 93 km reservoirs and 76 km service vessel'
    group['Construction']='Seven containment fields per vessel; independently supported insulation, exposed thermal bypasses and an elevated transfer port.'
    return master
