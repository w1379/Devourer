"""Ring-facing unloading head. Local modelling units are kilometres."""
from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Vector

from freight_districts import palette, DARK, IRON, DECK, EDGE, RUBBER, OCHRE, RUST, BONE, PATCH, WARM, COLD
from intake_detail import Works


def socket(metal, lights, y, z, x, r):
    """An open flange stepped back to a dark blind valve, mounted in a wall."""
    axis = Vector((0,1,0))
    depth_profile = ((0,1.07),(.34,1.10),(.51,.97),(.89,1.0),(1.05,.90),
                     (1.05,.76),(.82,.70),(.18,.68),(.01,.62))
    rows = []
    for depth,radius in depth_profile:
        rows.append(metal.vertices((y+r*radius*cos(tau*i/40), z+r*depth,
                                    x+r*radius*sin(tau*i/40)) for i in range(40)))
    for k,(a,b) in enumerate(zip(rows,rows[1:])):
        for j in range(40):
            jj=(j+1)%40
            metal.face((a+j,b+j,b+jj,a+jj), (DECK,IRON,DARK,EDGE,IRON,EDGE,RUBBER,DARK)[k],True)
    # Interrupted keys break up the highlights of the concentric sealing face.
    for j in (0,1,3,5,6,8):
        ang=tau*j/9+.12
        cen=Vector((y+r*1.025*cos(ang),z+r*.25,x+r*1.025*sin(ang)))
        metal.girder(cen,cen+axis*r*.57,.19,.27,EDGE if j in (3,8) else IRON)
    p=Vector((y-r*1.18,z+.24,x+r*.82))
    lights.girder(p,p+axis*.39,.19,.13,WARM)


def service_berth(steel, services, lights):
    # A docked pressure-service tender gives the outer berth its own scale.
    # The locking fork, air bridge and lower cradle are all on the quay.
    y,z,x=15.8,55.3,26.0
    steel.deck(y,z,24.14,4.65,9.6,.56,DARK,.30)
    for dz in (-1.83,1.55):
        steel.girder((y-1.16,z+dz,24.63),(y-.58,z+dz,x+.13),.26,.33,IRON)
        steel.girder((y+1.16,z+dz,24.63),(y+.58,z+dz,x+.13),.26,.33,IRON)
    sections=[]
    for dz,w,lo,hi in ((-3.05,.62,-.44,.54),(-2.59,.92,-.59,.80),(-1.75,1.04,-.60,1.03),
                        (1.38,.97,-.57,.94),(2.14,.76,-.44,.73),(2.93,.30,-.27,.34)):
        outline=((-w*.62,lo),(w*.62,lo),(w,lo+.28),(w,hi*.53),
                 (w*.56,hi),(-w*.60,hi),(-w,hi*.50),(-w,lo+.28))
        sections.append(services.vertices((y+a,z+dz,x+b) for a,b in outline))
    for k,(a,b) in enumerate(zip(sections,sections[1:])):
        for i in range(8):
            j=(i+1)%8
            mat=RUBBER if k==3 and i in (3,4,5) else (BONE if i in (2,3,4,5) else IRON)
            services.face((a+i,b+i,b+j,a+j),mat)
    services.face(tuple(sections[-1]+i for i in range(8)),DARK)
    services.face(tuple(sections[0]+i for i in reversed(range(8))),IRON)
    for side in (-1,1):
        yy=y+side*.46
        services.profile((yy,z-3.42,x+.16),(yy,z-2.88,x+.16),((0,.34),(.17,.33),(.70,.24),(1,.30)),DARK,14)
        for k in range(5):
            lights.deck(y+side*1.025,z-.98+k*.34,x+.42,.045,.16,.10,COLD,.16)
    services.deck(y-.04,z-.22,x+.96,.70,2.1,.20,PATCH,.3)
    steel.girder((13.45,z-.43,26.15),(y-.84,z-.43,26.15),.52,.55,DECK)


def canopy_lights(group):
    mats=[]
    for name,rgb,power in (('Assembly hall',(.94,.52,.25),8.0),('Transfer lock',(.58,.77,.91),5.5)):
        mat=bpy.data.materials.new('Berth | '+name+' canopy')
        mat.use_nodes=True
        t=mat.node_tree
        b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value=(.11,.10,.08,1)
        b.inputs['Emission Color'].default_value=(*rgb,1)
        b.inputs['Emission Strength'].default_value=power
        mats.append(mat)
    grid=Works(mats)
    grid.frame(Vector((0,0,0)),tuple(Vector(v) for v in ((0,1,0),(0,0,1),(1,0,0))))
    for cy,cz,h,w,m in ((-5.7,56.55,28.63,11.1,0),(-6.4,55.7,31.03,9.3,0),
                          (-5.0,55.82,33.66,12.6,1),(8.8,55.42,32.34,8.3,1)):
        for k in range(5):
            y=cy+(k-2)*w/5
            i=grid.vertices((y+dy,cz+dz,h) for dy,dz in ((-w*.078,-.26),(-w*.078,.26),
                                                          (w*.078,.26),(w*.078,-.26)))
            grid.face((i,i+1,i+2,i+3),m)
    grid.finish('Berth | Recessed working lights below the canopies',group)


def install(shot):
    master = shot.objects['Film 04 | H01 · Atlantic water and ore'].instance_collection
    name = 'Pelagic | Ring-terminal unloading berth'
    if name in master.children:
        return
    group=bpy.data.collections.new(name)
    master.children.link(group)
    materials=palette()
    steel, services, lights = [Works(materials) for _ in range(3)]
    # The berth is built in plan (Y across the vessel / Z towards the terminal).
    # X is deck height. Attach it to the forward equipment house, above the bogie.
    for g in (steel,services,lights):
        g.frame(Vector((0,0,0)),tuple(Vector(v) for v in ((0,1,0),(0,0,1),(1,0,0))))
    rng=Random(57382)
    steel.deck(1.4,54.8,23.2,31.0,10.8,1.19,IRON,.17)
    steel.deck(.6,52.7,24.3,28.8,2.4,10.4,DARK,.10)
    # Stagger the deep gallery floors. From the camera the shadowed cross-section
    # of the quay stays visible above the first traction crosshead.
    steel.deck(1.0,55.4,24.43,30.5,11.0,.40,DECK,.17)
    steel.deck(-5.85,55.4,28.65,14.75,8.9,.53,IRON,.16)
    steel.deck(-5.85,55.3,31.05,14.1,7.5,.36,DECK,.16)
    steel.deck(-4.15,53.85,33.68,18.6,6.9,.61,IRON,.18)
    steel.deck(8.7,53.9,32.36,10.8,5.2,.67,DECK,.16)
    for yy,height in ((-12.6,8.9),(-6.7,8.8),(.5,8.7),(3.3,7.6),(13.4,7.65)):
        steel.girder((yy,56.8,24.8),(yy,55.9,24.8+height),.43,.68,IRON)
        steel.girder((yy,56.8,25.0),(yy,59.7,23.7),.31,.37,DARK)
        steel.girder((yy,55.9,23.7+height),(yy,54.0,24.6+height),.32,.37,DECK)
    # The quayside trunks run back to the two pressure manifolds. Independently
    # replaceable clamps, slotted metal gratings and a wet return occupy one wing.
    for k,(yy,r,xx) in enumerate(((9.1,1.85,28.15),(5.8,.82,27.15),(-9.0,1.08,26.59))):
        socket(services,lights,yy,53.93,xx,r)
        route=[(yy,53.15,xx),(yy,50.5,xx),(yy+2.8,47.9,xx+.15),
               (yy+2.8,45.7,xx+2.8),(yy+2.8,43.0,xx+3.9)]
        services.path(route,r*.55,IRON,16)
    for side in (-1,1):
        yy=-5.9+side*5.6
        for zz in (54.7,56.4,58.0):
            steel.girder((yy,zz,29.15),(yy,zz-.3,30.98),.19,.21,IRON)
    for j in range(22):
        yy=-11.0+j*.55
        steel.deck(yy,58.32,28.88,.21,2.62,.18,DECK,.09)
        if j%7 not in (2,3):
            lights.deck(yy,53.98,29.58,.33,.08,.26,WARM if j%8 else COLD,.18)
    # An offset handling rail and its parked bogie under the smaller canopy.
    for yy in (7.2,11.1):
        steel.girder((yy,53.45,31.9),(yy,59.7,31.9),.22,.28,EDGE)
    steel.deck(9.15,57.76,31.22,4.5,.89,.50,IRON,.16)
    services.girder((8.9,57.73,31.2),(8.9,57.73,29.97),.19,.23,DECK)
    for yy,mat in ((-8.9,DARK),(-6.8,PATCH),(-3.25,IRON)):
        steel.deck(yy,58.5,24.88,1.25,1.80,.70,mat,.20)
        steel.deck(yy+.13,58.41,25.56,1.15,1.13,.25,RUST,.20)
    for j in range(23):
        yy=-13.0+j*1.28
        if j%9 in (3,4):continue
        steel.deck(yy,59.85,24.80,1.18,.37,.13,RUST if j%7==0 else DECK,.18)
        if j%4==0:
            lights.deck(yy+.15,59.85,24.93,.24,.13,.04,WARM,.12)
    for yy,zz,xx,length in ((-6.0,59.68,28.62,13.6),(-6.0,58.96,30.99,13.0),
                            (-4.1,57.15,33.69,16.3),(8.7,56.31,32.36,9.6)):
        # Cut-off shutters leave a broken line of work light at each deck lip.
        bays=round(length/.54)
        for k in range(bays):
            y=yy+((k+.5)/bays-.5)*length
            if (k+int(xx))%11 in (3,4,9):continue
            lights.deck(y,zz,xx-.22,.28 if k%3 else .39,.15,.18,
                        COLD if k%9 in (0,1) else WARM,.08)
    for yy,zz,xx,width,length in ((-4.15,53.65,34.29,17.6,5.9),(8.7,54.,33.04,9.0,4.5)):
        for row in range(3):
            for k in range(9):
                if (k+row*3)%15==2:continue
                pos=yy+width*(k-4)/9
                dz=zz+length*(row-1)/3
                steel.deck(pos,dz,xx,width/9-.085,length/3-.13,rng.uniform(.055,.13),
                           rng.choice((DECK,IRON,DECK,DARK)),.10)
        for k in range(5):
            steel.girder((yy-width*.27,zz-1+k*.31,xx+.16),(yy+width*.11,zz-1+k*.31,xx+.16),
                         .10,.13,EDGE)
    # Machinery behind interrupted windows at the far lip makes the large
    # aperture legible in silhouette, without lighting the whole pressure hull.
    for j in range(17):
        yy=-11.6+j*.79
        h=rng.uniform(.32,.78)
        services.deck(yy,54.0,31.54,.52,.49,h,DECK if j%3 else PATCH,.19)
        if j%7 not in (2,4):lights.deck(yy,54.28,31.65,.24,.08,.17,COLD if j%4==0 else WARM,.12)
    service_berth(steel,services,lights)
    steel.finish('Berth | Staggered loading galleries and forward service quays',group)
    services.finish('Berth | Recessed transfer sockets and return headers',group)
    lights.finish('Berth | Occupied drifts and dockside signals',group)
    canopy_lights(group)
