"""Five camera-resolved concessions at the evening terminator.

Local structure dimensions are kilometres. The actual freight-curve starts
determine each draw frame. The evaluated planet supplies the foundation datum.
"""
import math
from functools import lru_cache
from random import Random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import cinematography
import harvest
import intake_detail


NAME='03.2c | Afar, Arabian and coastal transfer terminals'
SITES=[
    ('Ethiopian border | fracture-side ore exchange',37.9497,4.2885,False,1.00,'Ore exchange'),
    ('Arabian interior | sediment and salt terminus',54.4801,23.8042,False,.84,'Salt pans'),
    ('Mediterranean | submerged shelf recovery',29.1744,35.8431,False,.95,'Marine works'),
    ('Dhofar | coastal pumping station',55.9050,17.5754,True,.43,'Marine works'),
    ('Arabian Sea | brine platform',64.0654,11.8490,True,.42,'Salt pans'),
]
UP=Vector((0,0,1))


def retained_materials():
    source=bpy.data.objects.get('01 | Sea defenses and armored reclamation quays')
    if source:return list(source.data.materials)
    return intake_detail.paint()


class Ground:
    def __init__(self,globe,origin,axes):
        self.globe=globe;self.origin=origin;self.axes=axes
        self.matrix=globe.matrix_world
        self.inverse=self.matrix.inverted()

    @lru_cache(maxsize=None)
    def station(self,i,j):
        world=self.origin+self.axes@Vector((i*.004,j*.004,.15))
        ray=self.axes@(-UP)
        hit,local,_,_=self.globe.ray_cast(self.inverse@world,self.inverse.to_3x3()@ray,distance=.32)
        if not hit:raise ValueError('No surveyed bedrock below the concession')
        return ((self.matrix@local)-self.origin).dot(self.axes@UP)*1000

    def place(self,geometry,crown):
        data=np.asarray(geometry.verts,dtype=float)
        if not len(data):return
        gx,gy=data[:,0]/4,data[:,1]/4
        x0,x1=int(np.floor(gx.min())),int(np.floor(gx.max()))+1
        y0,y1=int(np.floor(gy.min())),int(np.floor(gy.max()))+1
        heights=np.array([[self.station(i,j) for i in range(x0,x1+1)] for j in range(y0,y1+1)])
        x,y=np.floor(gx).astype(int)-x0,np.floor(gy).astype(int)-y0
        fx,fy=gx-np.floor(gx),gy-np.floor(gy)
        bed=(heights[y,x]*(1-fx)+heights[y,x+1]*fx)*(1-fy)+(heights[y+1,x]*(1-fx)+heights[y+1,x+1]*fx)*fy
        t=np.clip((data[:,2]-4)/max(8,crown-13),0,1)
        data[:,2]+=bed*(1-t*t*(3-2*t))
        geometry.verts=data.tolist()


def spans(source,anchor):
    entries=[]
    for ob in source.objects:
        if ob.type!='CURVE' or ob.name.startswith('H01'):continue
        for spline in ob.data.splines:
            if len(spline.points)<2:continue
            pt=spline.points[0];p=ob.matrix_world@pt.co.xyz
            if (p.normalized()*6.371-anchor).length>.077:continue
            following=ob.matrix_world@spline.points[1].co.xyz
            entries.append((p,(following-p).normalized(),pt.radius*ob.data.bevel_depth))
    return sorted(entries,key=lambda e:-e[2])


def suppress_proxies(ob,centres,radius):
    mesh=ob.data;coords=np.empty(len(mesh.vertices)*3,dtype='f')
    mesh.vertices.foreach_get('co',coords);coords=coords.reshape(-1,3)
    mask=np.zeros(len(coords),dtype=bool);inv=ob.matrix_world.inverted()
    for center in centres:mask|=np.sum((coords-np.array(inv@center))**2,axis=1)<radius*radius
    attr=mesh.attributes.new('Original blocks superseded by surveyed works','BOOLEAN','POINT')
    attr.data.foreach_set('value',mask)
    tree=bpy.data.node_groups.new('Concessions | retain the distant anchor blocks','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    node=tree.nodes.new;link=tree.links.new
    inp=node('NodeGroupInput');inp.location=(-400,100);out=node('NodeGroupOutput');out.location=(140,100)
    tag=node('GeometryNodeInputNamedAttribute');tag.location=(-400,-60)
    tag.data_type='BOOLEAN';tag.inputs['Name'].default_value=attr.name
    hide=node('GeometryNodeDeleteGeometry');hide.domain='POINT';hide.location=(-120,100)
    link(inp.outputs[0],hide.inputs[0]);link(tag.outputs['Attribute'],hide.inputs[1]);link(hide.outputs[0],out.inputs[0])
    mod=ob.modifiers.new('Editable replacement | twilight concessions','NODES');mod.node_group=tree


def low_works(g,size,kind,rng):
    f=g['foundations'];s=g['steel'];p=g['pipeline'];l=g['lights'];m=g['machines']
    # The yard is split into separate terraces below the open draw frame.
    for side in (-1,1):
        y=side*rng.uniform(33,45)*size
        start=rng.uniform(-108,-78)*size;end=rng.uniform(35,61)*size
        for j in range(3):
            w=(12-j*2.3)*size
            f.deck((start+end)/2,y+j*side*2.2*size,(-2.4+j*2.0)*size,end-start-j*4*size,w,3.4*size,6 if j==0 else 0,.39)
        for j in range(3):
            yy=y+(j-1)*2.35*size
            p.path([(start,yy,4.2*size),(start*.41,yy,4.2*size),(start*.33,yy+side*3*size,4.2*size),
                    (end,yy+side*3*size,4.2*size)],(.67-.12*j)*size,5 if j==0 else 1,8)
        for j in range(1,15):
            x=start+(end-start)*j/15
            if j%3!=0:
                l.deck(x,y+side*5.3*size,4.6*size,rng.uniform(.55,1.30)*size,.55*size,.48*size,10 if j%4 else 11)
        for j in range(2 if size<.5 else 4):
            x=(start*.81)+(end-start)*(j+.10)/5.2
            yy=y+side*(11.5+(j%2)*4)*size
            ln=rng.uniform(19,33)*size
            f.deck(x,yy,-1.8*size,ln+6*size,13*size,4.2*size,6,.40)
            intake_detail.hall(g,x,yy,2.4*size,ln,rng.uniform(5.8,9.8)*size,rng.uniform(4.6,7.1)*size,rng)
    if kind=='Ore exchange':
        # Two fan-wise conveyor spans deliver broken rock from a crescent cut.
        for i,(x,y) in enumerate(((-120,-21),(-87,29),(-113,13))):
            toe=Vector((x*size,y*size,2.8*size));head=Vector(((-24+i*7)*size,(i-1)*10*size,(15-i*2.2)*size))
            s.frame_truss(toe,head,3.7*size,4.2*size,3.6*size,9,.58*size,2,False)
            for frac in (.22,.55,.84):
                q=toe.lerp(head,frac)
                s.girder(q,Vector((q.x,q.y,-1.8*size)),1.17*size,1.47*size,1)
        for j in range(4):
            x=-95+j*11.8;y=-21+j*5.8
            f.deck(x*size,y*size,-2*size,26*size,9*size,(3.5+j*.32)*size,0,.74)
    else:
        # Low brine fractionators and marine sediment filters have distinct plans.
        for j in range(5 if kind=='Salt pans' else 3):
            x=(-54+(j//2)*13.5)*size;y=(52+(j%2)*16)*size
            r=(5.35 if kind=='Salt pans' else 8.2)*size;h=r*rng.uniform(.7,1.35)
            m.profile((x,y,-1*size),(x,y,h),[(0,r*1.03),(.13,r*1.06),(.17,r),(.81,r),(.91,r*.93),(1,r*.19)],2,20)
            m.hoop((x,y,h*.66),UP,r,.25*size,5,18)
            p.path([(x+r,y,h*.45),(x+r+2.0*size,y,h*.45),(x+r+2.0*size,40*size,3.2*size)],.65*size,7,7)


def chafe_jacket(steel,loc,axis,r,length,phase):
    """Counterlaid overlapping armor winds away from the last compression band."""
    ex,ey,_=harvest.basis_from_z(axis)
    ends=9;steps=37
    for j in range(ends):
        rows=[]
        for k in range(steps+1):
            t=k/steps;theta=phase+2*math.pi*(j/ends+t*length/(r*7.8))
            taper=min(1,max(0,(1-t)/.17))
            row=[]
            for w,height in ((-.34,.004),(-.22,.018),(.23,.021),(.35,.004)):
                a=theta+w*2*math.pi/ends
                row.append(loc+axis*(t*length)+(ex*math.cos(a)+ey*math.sin(a))*r*(1.003+height*taper))
            rows.append(steel.vertices(row))
        for k in range(steps):
            a,b=rows[k:k+2]
            for i in range(3):
                m=2 if (j%3 or i==1) else 1
                steel.face([a+i,a+i+1,b+i+1,b+i],m,True)


def draw_frame(g,entries,size,kind,rng):
    f,s,m,p,l=(g[k] for k in ('foundations','steel','machines','pipeline','lights'))
    crown=sum((e[0] for e in entries),Vector((0,0,0)))/len(entries)
    direction=sum((e[1]*e[2] for e in entries),Vector((0,0,0))).normalized()
    ex,ey,_=harvest.basis_from_z(direction)
    group_radius=max((pos-crown-direction*(pos-crown).dot(direction)).length+r for pos,axis,r in entries)
    radius=group_radius+1.3*size
    # Opposing side bearings align with the azimuth of the real pull. All five
    # main ropes enter a single open yoke where the nearby starts interleave.
    side=Vector((0,1,0));side=(side-direction*side.dot(direction)).normalized()
    cheek=side.cross(direction).normalized()
    eye=crown-direction*4.8*size
    for a in (-1,1):
        pivot=eye+side*(a*radius)
        for b in (-1,1):
            toe=Vector((((-64 if b<0 else 42)+rng.uniform(-6,6))*size,
                        a*(32+b*2)*size,-1.8*size))
            top=pivot+cheek*(b*(radius*.43))
            f.deck(toe.x,toe.y,-2.5*size,24*size,17*size,6.8*size,6,.72)
            f.deck(toe.x,toe.y,3.7*size,17*size,12.3*size,3.0*size,0,.48)
            s.frame_truss(toe+UP*6*size,top,8.6*size,4.9*size,5.7*size,6,.90*size,1,False)
            for frac in (.21,.46,.72):
                q=toe.lerp(top,frac)
                s.deck(q.x,q.y,q.z,7.2*size,7.1*size,.85*size,2,.25)
                l.deck(q.x,q.y+a*3.17*size,q.z+.85*size,1.10*size,.50*size,.51*size,10)
            s.girder(toe+Vector((0,-a*5*size,8*size)),top-side*a*3*size,1.22*size,1.52*size,5)
        m.profile(pivot-side*4*size,pivot+side*5*size,[(0,3.4*size),(.18,5.1*size),(.33,5.0*size),(.37,3.95*size),(.75,3.95*size),(.82,4.8*size),(1,4.5*size)],2,16)
        # Pin housings reach the split tension crown; the cuts separate its cast sectors.
        q=pivot+cheek*(radius*.60)
        s.frame_truss(q,pivot-cheek*(radius*.60),3.6*size,3.6*size,2.6*size,5,.58*size,2,False)
    for j in range(3):
        w=(-5.8+j*5.3)*size
        m.hoop(eye+direction*w,direction,radius,(1.35 if j!=1 else .75)*size,1 if j!=1 else 5,40)
    for idx,(loc,axis,r) in enumerate(entries):
        # Splice casing follows the actual strand above its existing contact point.
        band=2.4+idx*4.9
        a=loc+axis*(band*size);b=a+axis*(r*1.10+size*1.25)
        m.profile(a,b,[(0,r*1.006),(.13,r*1.068),(.30,r*1.068),(.38,r*1.027),(.74,r*1.024),(.82,r*1.05),(1,r*1.037)],1 if idx%2 else 2,20)
        m.hoop(a.lerp(b,.24),axis,r*1.064,.21*size,5,24)
        if idx<2 and size>.55:
            chafe_jacket(g['cables'],b,axis,r,min(164.,12.0*r),idx*.72)
    for side_sign in (-1,1):
        side_pt=eye+side*radius*side_sign
        for j in range(6):
            pt=side_pt+cheek*((j-2.5)*1.74*size)-direction*4.0*size
            l.girder(pt,pt+cheek*.84*size,.56*size,.61*size,11 if j%4 else 10)
    if kind=='Ore exchange':
        for i in range(2):
            yy=(-15-i*8.2)*size
            p.path([(-98*size,yy,3.1*size),(-51*size,yy,3.1*size),(-39*size,yy+4.1*size,6.75*size),
                    (-20*size,yy+4.1*size,9*size)],1.08*size,3 if i else 5,10)
    return crown.z


def task_lighting(coll,rig,origin,axes,size,crown):
    fixtures=[
        ((-23,29,.0),(.0,.0,.0),.012,(.83,.91,1.0),.85,.78),
        ((25,-28,.0),(-4,.0,.0),.010,(1.0,.70,.44),.70,.61),
        ((-62,-37,.0),(-44,-13,.0),.008,(1.0,.82,.60),.37,.14),
    ]
    for index,(xyz,aim,power,rgb,level,focus) in enumerate(fixtures):
        p=Vector((xyz[0]*size,xyz[1]*size,crown*level))
        q=Vector((aim[0]*size,aim[1]*size,crown*focus))
        lamp=bpy.data.lights.new(coll.name.split(' | ')[0]+f' | shielded work bank {index+1}','AREA')
        lamp.shape='RECTANGLE';lamp.size=.016*size;lamp.size_y=.0045*size
        lamp.energy=power*size**2*(.14 if size>.55 else .044)
        lamp.color=rgb;lamp.spread=math.radians(117)
        lamp.use_custom_distance=True;lamp.cutoff_distance=.105*size
        obj=bpy.data.objects.new(lamp.name,lamp);coll.objects.link(obj)
        obj.parent=rig;obj.matrix_parent_inverse=rig.matrix_world.inverted()
        obj.light_linking.receiver_collection=coll
        obj.location=origin+axes@p*.001
        obj.rotation_euler=(axes@(q-p)).to_track_quat('-Z','Y').to_euler()
        obj['Local installation']='Shielded task-light array illuminating only the working yard.'


def install(photo):
    if coll:=bpy.data.collections.get(NAME):return coll
    parent=next(c for c in bpy.data.collections if c.name.startswith('03.2 |'))
    out=bpy.data.collections.new(NAME);parent.children.link(out)
    mats=retained_materials()
    groups=[next(c for c in bpy.data.collections if c.name.startswith(prefix)) for prefix in ('03.1 |','03.4 |')]
    old=[next(ob for ob in c.objects if ob.name.startswith(prefix)) for c,prefix in
         ((parent,'Terrestrial concessions'),(groups[1],'Satellite coastal'))]
    masked=[[],[]]
    bpy.context.view_layer.update()
    globe=photo.objects['Earth | Ocean and continents'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    for i,(title,lon,lat,far,size,kind) in enumerate(SITES):
        a,p=map(math.radians,(lon-107,lat));n=Vector((math.cos(a)*math.cos(p),math.sin(a)*math.cos(p),math.sin(p)))
        origin=n*6.371;data=spans(groups[far],origin)
        if not data:raise ValueError('Missing original cables at '+title)
        masked[far].append(origin)
        d=data[0][1];x=(d-n*d.dot(n)).normalized()
        if d.dot(n)>.93:
            # The main frame stands upright: orient its ore tracks cross-slope.
            to_camera=Vector(cinematography.AFAR[1])-origin
            x=to_camera.cross(n).normalized()
        y=n.cross(x).normalized();axes=Matrix((x,y,n)).transposed();inverse=axes.transposed()
        entries=[(inverse@(p-origin)*1000,(inverse@axis).normalized(),r*1000) for p,axis,r in data]
        coll=bpy.data.collections.new(title);out.children.link(coll)
        rig=bpy.data.objects.new(title+' | surveyed datum',None);coll.objects.link(rig)
        rig.matrix_world=Matrix.Translation(origin)@axes.to_4x4()@Matrix.Scale(.001,4)
        rig.empty_display_size=13;rig['Retained original freight ropes']=len(entries)
        g=intake_detail.district_geometry(mats);rng=Random(8705+i*153)
        low_works(g,size,kind,rng);crown=draw_frame(g,entries,size,kind,rng)
        terrain=Ground(globe,origin,axes)
        for key,geo in g.items():
            if not geo.faces:continue
            terrain.place(geo,crown)
            obj=geo.finish(title.split(' | ')[0]+' | '+key,coll);obj.parent=rig
        task_lighting(coll,rig,origin,axes,size,crown)
        terrain.station.cache_clear()
    for k,ob in enumerate(old):suppress_proxies(ob,masked[k],.205 if k==0 else .100)
    return out
