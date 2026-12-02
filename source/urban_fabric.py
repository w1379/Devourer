"""The occupied steel continent. Editable Geometry Nodes instances on surveyed roofs.

Street modules are drawn in kilometres, then instanced at 0.001 world units per km.
Each placement is checked against the actual shell, older blocks and the terraced
continental relief. Streets and lit pressure channels remain open between precincts.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import ring
from harvest import Geometry


NAME='07  /  Urban fabric and occupied industrial terraces'
# Ringside longitude U, steel cross-section S, longitudinal and transverse radius.
SITES=[('Gulf of iron',105.6,6.43,4.55,2.15,1.0),
       ('Farside wall',35.8,15.74,2.88,1.20,.63),
       ('East wall',4.5,16.0,2.43,1.30,.62),
       ('Highland confluence',59.2,8.35,3.26,1.70,.72)]


def finishes():
    mats=[]
    specs=[('Carbon underslabs',(.038,.046,.049),.42,.62),('Rolled plate',(.13,.154,.154),.54,.56),
           ('Grey enamel',(.259,.277,.265),.49,.50),('Old titanium',(.342,.323,.276),.59,.52),
           ('Raw umber ceramic',(.253,.166,.108),.43,.65),('Sooted slate',(.090,.105,.115),.49,.61),
           ('Roof membrane',(.185,.201,.191),.32,.78),('Mill glazing',(.035,.067,.079),.50,.26),
           ('Feed lines',(.191,.200,.181),.62,.46)]
    for title,col,metal,rough in specs:
        m=bpy.data.materials.new('Urban works | '+title);m.use_nodes=True;m.diffuse_color=(*col,1)
        tree=m.node_tree;n=tree.nodes;link=tree.links.new
        bs=next(x for x in n if x.type=='BSDF_PRINCIPLED')
        bs.location=(260,80);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
        uv=n.new('ShaderNodeTexCoord');uv.location=(-700,70)
        noise=n.new('ShaderNodeTexNoise');noise.location=(-500,100)
        noise.inputs['Scale'].default_value=.64;noise.inputs['Detail'].default_value=3.4
        link(uv.outputs['Object'],noise.inputs[0])
        ramp=n.new('ShaderNodeValToRGB');ramp.location=(-225,110)
        ramp.color_ramp.elements[0].position=.22;ramp.color_ramp.elements[0].color=(*(c*.51 for c in col),1.)
        ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[1].color=(*(c*1.21 for c in col),1.)
        link(noise.outputs['Fac'],ramp.inputs[0]);link(ramp.outputs[0],bs.inputs['Base Color'])
        mats.append(m)
    for name,rgb,power in [('Subdued sodium work decks',(1.,.49,.21),1.18),
                           ('Cool workshop glass',(.70,.84,.94),.98)]:
        m=bpy.data.materials.new('Urban works | '+name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
        bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value=(*(v*.27 for v in rgb),1)
        bs.inputs['Emission Color'].default_value=(*rgb,1);bs.inputs['Emission Strength'].default_value=power
        mats.append(m)
    return mats


class Kit(Geometry):
    def box(self,x,y,z,w,d,h,mat,cut=.14):
        self.clipped_box((x,y,z+h*.5),(w,d,h),mat,cut)

    def vaulted(self,x,y,z,w,d,h,mat):
        """A pressure-tight barrel roof, longitudinal stringers and a recessed door."""
        low=.62*h
        self.box(x,y,z,w,d,low,mat,.15)
        steps=9;start=self.vertices((x+t*w*.49,y+d*.49*math.cos(math.pi*j/steps),
                         z+low+.38*h*math.sin(math.pi*j/steps)) for t in [-1,1] for j in range(steps+1))
        for j in range(steps):self.face((start+j,start+j+1,start+steps+2+j,start+steps+1+j),mat)
        for i in range(3):
            self.box(x+w*(i-1)*.29,y-d*.49,z+low*.44,w*.17,.12,low*.36,0,.12)
            if i==0:self.box(x-w*.29,y-d*.507,z+low*.76,w*.145,.16,.20,9,.05)
        for i in range(3):
            xx=x+(i-1)*w*.31
            coords=[(xx,y+d*.498*math.cos(math.pi*j/7),z+low+.39*h*math.sin(math.pi*j/7))
                    for j in range(8)]
            for a,b in zip(coords,coords[1:]):
                self.rod(a,b,.13 if d<10 else .20,8,5)

    def fan(self,x,y,z,r):
        self.profile((x,y,z),(x,y,z+r*.42),[(0,r*1.06),(.27,r*1.06),(.32,r),
                     (.84,r),(.92,r*1.025),(1,r*1.025)],1,16)
        self.profile((x,y,z+r*.417),(x,y,z+r*.422),[(0,r*.83),(1,r*.83)],0,16)
        for i in range(4):
            u=(i-1.5)*r*.37
            line=max(.21,(r*r*.70-u*u)**.5)
            self.rod((x-line,y+u,z+r*.435),(x+line,y+u,z+r*.435),.07*r,2,5)

    def tank(self,x,y,z,r,h,mat=2):
        self.profile((x,y,z),(x,y,z+h),[(0,r*1.07),(.13,r*1.07),(.17,r),
                     (.82,r),(.85,r*1.027),(.89,r),(.97,r*.77),(1,r*.18)],mat,16)
        for rel in [.28,.66]:
            self.profile((x,y,z+rel*h),(x,y,z+rel*h+.13),
                         [(0,r*1.016),(1,r*1.016)],1,16)
        self.rod((x+r*.97,y,z+h*.80),(x+r*1.12,y,z+.5),r*.083,8,6)

    def ladder_tower(self,x,y,z,w,d,h,levels,mat):
        for i in range(levels):
            k=i/levels
            self.box(x+k*w*.12,y-k*d*.16,z+h*k,w*(1-.58*k),d*(1-.50*k),h/levels,mat,.24)
            self.box(x+k*w*.12,y-k*d*.16,z+h*(i+.84)/levels,w*(1-.58*k)*1.04,
                     d*(1-.50*k)*1.035,h/levels*.15,5,.22)
            for j in range(4):
                self.box(x-w*.28+j*w*.14,y-d*.506*(1-.50*k)-k*d*.16,z+h*(i+.68)/levels,
                         w*.093,.17,.24,9 if (i+j)%5==1 else 7,.03)
        self.box(x+w*.10,y-d*.15,z+h,w*.28,d*.24,.83,1)


def models(mats):
    kit=bpy.data.collections.new('Urban works | kilometre-scale editable building families')
    widths=[]
    def save(g,title,w,d):
        num=len(widths);g.finish(f'{num:02} | '+title,kit);widths.append((w,d))
        return Kit(mats)
    g=Kit(mats)
    for k in [-1,1]:g.vaulted(0,k*3.4,0,24,5.7,3.7,2 if k<0 else 6)
    for x in [-7,0,7]:
        g.fan(x,-3.4,3.2,1.05)
    g.box(-10,0,0,3.3,2.8,2.52,1)
    g=save(g,'Paired repair halls and service court',24,13)
    for ix in range(3):
        for iy in range(2):
            x=-6.6+ix*6.6;y=-3.29+iy*6.58
            g.tank(x,y,0,2.65,4.5+.4*((ix+iy)%3),2 if ix!=1 else 4)
            g.rod((x,y+2.64,1.55),(x,y+3.2,1.55),.35,8)
    g.rod((-9.4,0,.92),(9.1,0,.92),.45,8,9)
    g=save(g,'Six settling vessels and header',19.5,12.2)
    g.box(0,0,0,28,11.2,.74,0)
    for x in [-9.1,-3.05,3.05,9.1]:
        g.box(x,0,.71,4.65,9.25,2.8,2)
        for j in range(6):g.box(x,(j-2.5)*1.21,3.56,4.34,.55,.48,5)
    g.rod((-12,4.7,1.37),(12.5,4.7,1.37),.33,4)
    g=save(g,'District heat exchangers',28,11.2)
    for ix in range(4):
        for iy in range(3):
            x=(ix-1.5)*5.35;y=(iy-1)*4.30
            h=1.28+.42*((ix+iy*3)%4)
            g.box(x,y,0,4.53,3.13,h,(1,2,6,3)[(ix+iy)%4])
            g.box(x-.43,y+.28,h,1.28,.83,.53,5)
            if (ix+iy)%3==0:
                g.box(x+.77,y-1.6,h*.71,.72,.12,.26,10)
    g=save(g,'Twelve service sheds with lanes',21,12)
    g.ladder_tower(-3.5,.4,0,7.2,7.6,18.3,4,2)
    g.ladder_tower(3.3,-.8,0,4.8,5.5,11.7,3,1)
    g.rod((-1,0,6.24),(2.7,0,6.24),.52,2,6)
    g.box(-3.2,-1,18.1,1.5,1.5,2.24,1)
    g=save(g,'Process-control towers and elevated link',14,9)
    g.box(0,0,0,23.7,13.4,3.5,2,.26)
    for x in [-7.2,-2.4,2.4,7.2]:
        for y in [-3.3,3.3]:g.fan(x,y,3.5,1.80)
    g.box(0,0,3.4,19.9,1.27,.72,1)
    g=save(g,'Eight-cell cooling courtyard',24,13.4)
    g.box(0,0,0,28,10.6,.52,0)
    for j in range(7):
        y=(j-3)*1.23
        g.rod((-12.3,y,1.87),(9.2,y,1.87),.35 if j%2 else .47,4 if j%3==0 else 8,8)
        g.rod((9.2,y,1.87),(11.3,y,.69),.35 if j%2 else .47,8,8)
    for x in [-10,0,8]:
        g.box(x,0,.51,.69,9.33,1.15,2)
    g=save(g,'Seven-line insulated manifold',28,10.6)
    for side in (-1,1):
        for x in [-10.7,9.4]:
            g.box(x,side*4.3,0,2.3,2.0,1.1,1)
            for a in [-.59,.59]:
                g.rod((x+a,side*4.3,.8),(x,side*3.7,10.3),.32,2,6)
        for z in [9.9,11.36]:
            g.rod((-10.7,side*3.7,z),(9.4,side*3.7,z),.36,2,6)
        for j in range(8):
            g.rod((-10.7+j*2.51,side*3.7,9.9+1.46*(j%2)),
                  (-10.7+(j+1)*2.51,side*3.7,9.9+1.46*((j+1)%2)),.20,1,5)
    for x in [-10.7,9.4]:
        g.rod((x,-3.7,10.5),(x,3.7,10.5),.34,2)
    g.box(0,0,10.15,6.08,6.67,2.31,4);g.box(.48,0,8.70,3.25,2.9,1.42,1)
    g=save(g,'Open-sided lifting gantry',24,11)
    for i in range(3):
        g.box((i-1)*6.7,0,0,5.44,16.5,2.7 if i==1 else 3.4,6)
        for j in range(4):
            y=(j-1.5)*3.54
            g.box((i-1)*6.7+.18,y,2.65 if i==1 else 3.35,3.46,2.69,1.05,2)
            g.box((i-1)*6.7-1.02,y,3.57 if i==1 else 4.27,.62,1.30,.43,1)
    g=save(g,'Terraced accommodation rows',20,17)
    g.vaulted(-4,1,0,18,8,5.1,3)
    g.box(6.5,1.5,0,6.9,7.0,4.0,5);g.fan(6.5,1.5,4.0,1.7)
    for i in range(4):
        x=-8.2+4.25*i;h=7+.8*(i%3)
        g.profile((x,-4.65,0),(x,-4.65,h),[(0,.97),(.27,.97),(.29,.78),
                  (.83,.65),(.87,.75),(.93,.75),(1,.63)],4 if i<2 else 1,12)
    g=save(g,'Continuous casting hearth and four stacks',25,12)
    for i in range(3):
        x=-7.0+i*6.1;y=(-1)**i*1.15;r=2.45 if i!=1 else 3.8
        g.profile((x,y,0),(x,y,8.1+2*i),[(0,r*.92),(.19,r),(.28,r),(.32,r*.72),
                  (.63,r*.72),(.66,r*.93),(.81,r*.93),(.84,r*.63),(1,r*.48)],2 if i!=1 else 3,12)
    g.rod((-7,0,4),(6,0,4),.52,8)
    g=save(g,'Fractionating columns and gantry',20,10)
    g.box(0,0,0,9,6.5,1.6,5)
    for x in [-2.4,1.8]:
        g.fan(x,.2,1.6,1.38)
    g.box(.27,-3.1,.4,6.2,.45,.8,4)
    g=save(g,'Secondary roof services',9,6.5)
    # Intermediate scale: a district comprised of many joined buildings has a
    # visible profile of its own between the surface plating and the roof equipment.
    for i in range(3):
        for j in range(3):
            x=-14+i*13.14;y=-8.2+j*7.85;h=3.1+1.7*((i*3+j)%4)
            g.vaulted(x,y,0,11.7,6.6,h,2 if j%2 else 6)
            if i==2:g.box(x+.8,y+1.4,h*.77,3.91,2.14,2.10,1)
    g.ladder_tower(-23.1,-1.8,0,4.6,6.1,15.4,3,1)
    g.rod((-21,-11,2.56),(16.7,-11,2.56),.61,8)
    g=save(g,'Nine refinery naves and a dispatch mast',48,25)
    for x,y,w,d,h in [(-12,-4,12.5,8.9,7.5),(3,-6,13.2,7,12.3),(13.4,1.2,8.8,9.8,16.3),
                      (-12,6,12,7.7,4.8),(1.2,5.9,10.4,10.3,8.6)]:
        g.ladder_tower(x,y,0,w,d,h,3,2 if h<10 else 1)
    g.vaulted(-4,.42,0,11,2.88,2.68,3)
    g=save(g,'Five inhabited terrace towers about a service street',42,25)
    g.box(0,0,0,64,30,1.19,0,.30)
    for i in range(6):
        x=-25+i*10.2
        for j in range(3):
            y=(j-1)*8.4;h=2.4+(i+j*2)%4
            g.box(x,y,1.18,8.4,6.33,h,6 if i%3 else 3,.15)
            for k in range(3):
                g.box(x+(k-1)*2.2,y,1.14+h,1.35,5.04,.65,1)
    for y in [-12.9,12.9]:g.rod((-27,y,2.49),(27,y,2.49),.54,8,7)
    g=save(g,'Eighteen flat-roofed thermal cells on buried plant deck',64,30)
    for ix in range(4):
        for iy in range(3):
            x=-15+ix*9.79;y=-8.7+iy*8.35;r=3.1+.30*(ix%2)
            g.tank(x,y,0,r,6.6+2.35*((ix+iy)%3),2 if iy%2 else 4)
    g.vaulted(-1,15.4,0,31.4,5.67,3.5,1)
    g=save(g,'Reclamation field and longitudinal pump building',42,38)
    g.ladder_tower(-3.8,0,0,8.6,8.4,27.5,6,1);g.ladder_tower(3.5,-1.3,0,6.2,5.8,17.2,4,2)
    g.box(-3.1,-1.2,27.3,1.43,1.14,3.41,1);g.rod((-3.1,-1.2,29),(-3.1,-1.2,34.7),.18,8)
    g=save(g,'Terraced exchange towers',16.9,9.3)
    # These three assemblies mount on vertical bulkheads, with their local Z
    # facing out into space. Their dimensions are the actual frontal footprint.
    for i in range(7):
        for j in range(3):
            x=(i-3)*2.55;y=(j-1)*1.75
            g.box(x,y,0,2.31,1.47,.36,7 if j!=0 else 5)
            if (i*7+j)%6 in [0,2]:
                g.box(x,y+.1,.36,1.26,.43,.11,9 if i%3 else 10)
    g.box(0,-3.04,0,19.35,.91,1.08,2)
    g=save(g,'Twenty-one pressure windows above a gallery',20,7.2)
    for i in range(3):
        xx=(i-1)*5.35
        g.box(xx,0,0,4.82,6.45,1.07,2)
        for j in range(5):g.box(xx,(j-2)*1.04,1.06,4.42,.47,.56,1)
    g.rod((-8.3,-3.7,.91),(8.3,-3.7,.91),.32,8,6)
    g=save(g,'Bulkhead ventilation and utility bus',17.1,8.3)
    g.box(0,0,0,20,8.3,.36,5)
    for i in range(4):
        x=(i-1.5)*4.55
        g.box(x,0,.35,3.57,6.83,1.21,2 if i%2 else 6)
        g.box(x-.55,.4,1.52,.66,3.70,.48,8)
    g=save(g,'Removable pressure panels',20,8.3)
    for base in (17,18,19):
        original=next(o for o in kit.objects if o.name.startswith(f'{base:02} | '))
        mesh=original.data;ww,dd=widths[base]
        # Six bays per prefab dramatically reduce Cycles top-level instance
        # count while retaining individual panes, shutters, galleries and pipes.
        for ix in range(3):
            for iy in range(2):
                dx,dy=(ix-1)*ww*1.06,(iy-.5)*dd*1.08
                start=g.vertices((v.co.x+dx,v.co.y+dy,v.co.z) for v in mesh.vertices)
                for face in mesh.polygons:
                    g.face((start+j for j in face.vertices),face.material_index,face.use_smooth)
        g=save(g,'Six-bay '+original.name.partition(' | ')[2].lower(),ww*3.12,dd*2.08)
    return kit,widths


def survey(empire,cu,cs,rx,ry):
    # Crop evaluated triangles to this angular district before building the BVH.
    samples=[ring.world_frame(cu+u*rx,cs+s*ry,z)[0]
             for u in [-1,-.5,0,.5,1] for s in [-1,0,1] for z in [-.25,2.5]]
    low=np.min(samples,axis=0)-.25;high=np.max(samples,axis=0)+.25
    triangles=[];classes=[]
    for ob in empire.all_objects:
        if ob.type!='MESH' or ob.name.startswith(('Urban fabric |','71.')):continue
        bounds=np.asarray([tuple(ob.matrix_world@Vector(v)) for v in ob.bound_box])
        if np.any(bounds.max(axis=0)<low) or np.any(bounds.min(axis=0)>high):continue
        evaluated=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=evaluated.data;mesh.calc_loop_triangles()
        coords=np.empty(len(mesh.vertices)*3,dtype='f');mesh.vertices.foreach_get('co',coords)
        coords=coords.reshape(-1,3)
        matrix=np.asarray(evaluated.matrix_world,dtype='f')
        coords=coords@matrix[:3,:3].T+matrix[:3,3]
        inclusion=np.all((coords>low)&(coords<high),axis=1)
        if not np.any(inclusion):continue
        tris=np.empty(len(mesh.loop_triangles)*3,dtype='i')
        mesh.loop_triangles.foreach_get('vertices',tris);tris=tris.reshape(-1,3)
        keep=np.any(inclusion[tris],axis=1)
        if not np.any(keep):continue
        kinds=[3 if mat and any(k in mat.name for k in ['Hearth glass','work lamps','emitter /','Refractory copper'])
               else 2 if ob.name.startswith(('70.','34 |','4')) or 'inhabited ridges' in ob.name
               else 4 if ob.name.startswith(('53 |','54 |','55 |','60 |')) else 1 for mat in mesh.materials]
        mat=np.empty(len(tris),dtype='i');mesh.loop_triangles.foreach_get('material_index',mat)
        classes.append(np.asarray(kinds,dtype='i')[mat[keep]])
        triangles.append(coords[tris[keep]].reshape(-1,3))
    verts=np.concatenate(triangles)
    faces=np.arange(len(verts),dtype='i').reshape(-1,3)
    return BVHTree.FromPolygons(verts.tolist(),faces.tolist(),all_triangles=True),np.concatenate(classes)


def point_instancer(group,kit):
    nt=bpy.data.node_groups.new('Urban fabric | separate, oriented working districts','GeometryNodeTree')
    nt.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    nt.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    node=nt.nodes.new;link=nt.links.new
    inp=node('NodeGroupInput');inp.location=(-660,350)
    ci=node('GeometryNodeCollectionInfo');ci.location=(-660,110)
    ci.inputs['Collection'].default_value=kit
    ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True
    def attrib(name,typ,y):
        n=node('GeometryNodeInputNamedAttribute');n.location=(-660,y)
        n.data_type=typ;n.inputs['Name'].default_value=name;return n.outputs['Attribute']
    idx=attrib('facility', 'INT',-90);sc=attrib('footprint_km', 'FLOAT_VECTOR',-470)
    rot=node('FunctionNodeEulerToRotation');rot.location=(-405,-260)
    link(attrib('local_orientation','FLOAT_VECTOR',-280),rot.inputs[0])
    inst=node('GeometryNodeInstanceOnPoints');inst.location=(-120,180)
    inst.inputs['Pick Instance'].default_value=True
    link(inp.outputs[0],inst.inputs['Points']);link(ci.outputs[0],inst.inputs['Instance'])
    link(idx,inst.inputs['Instance Index']);link(sc,inst.inputs['Scale']);link(rot.outputs[0],inst.inputs['Rotation'])
    out=node('NodeGroupOutput');out.location=(150,180);link(inst.outputs[0],out.inputs[0])
    return nt


FAMILIES=[(0,0,2,3,7,8,9,11),(1,1,2,5,6,6,9,10),(2,3,3,4,4,5,8,8,11),
          (0,2,4,6,7,9,9,10),(2,3,3,5,6,8,11,11)]


class District:
    def __init__(self,group,empire,kit,nt,widths,site,seed,mats):
        self.title,self.cu,self.cs,self.rx,self.ry,self.density=site
        self.rng=random.Random(seed);self.widths=widths;self.nt=nt;self.group=group
        self.bvh,self.kinds=survey(empire,self.cu,self.cs,self.rx+.49,self.ry+.53)
        self.pos=[];self.rot=[];self.sizes=[];self.indices=[];self.occupied={}
        self.roads=Geometry(mats)
        self.facades=0

    def surface(self,u,s):
        p,n=ring.world_frame(u,s,0)
        q,np,idx,dist=self.bvh.ray_cast(p+n*3.05,-n,3.55)
        if q is None:return None
        if np.dot(n)<0:np=-np
        if np.dot(n)<.795:return None
        return q,np,self.kinds[idx]

    def axes(self,u,n,heading):
        angle=u/20
        tangent=Vector((-math.sin(angle),math.cos(angle),0))
        local=(tangent-n*tangent.dot(n)).normalized()
        cross=n.cross(local)
        ux=local*math.cos(heading)+cross*math.sin(heading)
        return ux,n.cross(ux)

    def plant(self,u,s,model,heading,mode='district'):
        rng=self.rng
        surf=self.surface(u,s)
        if surf is None:return
        q,n,kind=surf
        if kind in (3,4) or (mode=='roof' and kind!=2):return
        # Rooftop utilities respect the alignment of the factory slab below.
        if mode=='roof':heading=0 if (int((u-self.cu+10)*5)*11+int((s-self.cs+10)*5))%8 else math.pi/2
        local,cross=self.axes(u,n,heading)
        scale=(rng.uniform(.76,1.28) if mode=='district' else rng.uniform(.58,1.04))
        sx,sy,sz=scale*rng.uniform(.87,1.14),scale*rng.uniform(.84,1.15),scale*rng.uniform(.81,1.21)
        w,d=self.widths[model];hw=w*sx*.0005;hd=d*sy*.0005
        gp=(int(math.floor(u/.032)),int(math.floor(s/.032)))
        clearance=max(hw,hd)*.77
        for dx in [-1,0,1]:
            for dy in [-1,0,1]:
                for a,b,prev_r in self.occupied.get((gp[0]+dx,gp[1]+dy),[]):
                    if (u-a)**2+(s-b)**2<(clearance+prev_r)**2:return
        offsets=[]
        for ax,ay in [(-1,-1),(1,-1),(1,1),(-1,1)]:
            test=q+local*ax*hw+cross*ay*hd
            hit,no,idx,ds=self.bvh.ray_cast(test+n*.024,-n,.055)
            if hit is None or self.kinds[idx] in (3,4):return
            dz=(hit-test).dot(n)
            if abs(dz)>.0010+.026*max(hw,hd):return
            offsets.append(dz)
        self.pos.append(tuple(q+n*(min(0.,*offsets)-.00014)))
        self.rot.append(tuple(Matrix((local,cross,n)).transposed().to_euler()))
        self.sizes.append((sx*.001,sy*.001,sz*.001));self.indices.append(model)
        self.occupied.setdefault(gp,[]).append((u,s,clearance))

    def track(self,u,s,heading,length,width,kind):
        geo=self.roads;count=max(2,math.ceil(length/.042))
        last=None
        for i in range(count+1):
            t=i/count;x=u+t*length*math.cos(heading);y=s+t*length*math.sin(heading)
            hit=self.surface(x,y)
            if hit is None or hit[2] in (3,4):last=None;continue
            q,n,tag=hit;along,cross=self.axes(x,n,heading);q+=n*.00029
            l,r=q-cross*width*.5,q+cross*width*.5
            if last is not None:
                pre,old_n,old_l,old_r=last
                if abs((q-pre).dot(old_n))<.0027 and old_n.dot(n)>.91:
                    idx=geo.vertices([old_l,l,r,old_r])
                    geo.face((idx,idx+1,idx+2,idx+3),0 if kind else 5)
                    off=cross*(width*.15)
                    idx=geo.vertices([old_r,old_r-off,r-off,r])
                    geo.face((idx+3,idx+2,idx+1,idx),2)
                    if i%7==2 and kind:
                        mid=q.lerp(pre,.5)+cross*width*.45+n*.00045
                        idx=geo.vertices((mid-along*.0012-cross*.00037,mid+along*.0012-cross*.00037,
                                          mid+along*.0012+cross*.00037,mid-along*.0012+cross*.00037))
                        geo.face((idx,idx+1,idx+2,idx+3),9)
            last=q,n,l,r

    def layout(self):
        rng=self.rng
        # Variable precincts, with a few coherent corridors and deep empty
        # intervals, give the steel surface an inhabited geography at several scales.
        ix=0;px=-self.rx
        while px<self.rx:
            block_u=rng.uniform(.37,.75);py=-self.ry;iy=0
            while py<self.ry:
                block_s=rng.uniform(.27,.51);cx=px+.5*block_u;cy=py+.5*block_s
                radius=(cx/self.rx)**2+(cy/self.ry)**2
                center=math.exp(-radius*1.25)
                linear=math.exp(-((cy-.24*math.sin(cx*1.18)-.12*cx)/(.26+.045*abs(cx)))**2)
                acceptance=(.19+.59*center+.22*linear)*self.density
                if radius<1.17 and rng.random()<acceptance:
                    zone=rng.choice(FAMILIES)
                    tilt=rng.choice([-.11,-.05,0,0,0,.06,.14])
                    if ix%6==1 and iy%3==0:tilt+=.41
                    co,si=math.cos(tilt),math.sin(tilt)
                    length=block_u*rng.uniform(.60,.91);width=block_s*rng.uniform(.55,.91)
                    dw=rng.uniform(.028,.046);ds=rng.uniform(.021,.033)
                    i=0;ux=-length*.5
                    while ux<length*.5:
                        j=0;sy=-width*.5
                        while sy<width*.5:
                            if rng.random()<rng.uniform(.60,.92):
                                a=ux+rng.uniform(-.0018,.0018);b=sy+rng.uniform(-.0018,.0018)
                                u=self.cu+cx+co*a-si*b;s=self.cs+cy+si*a+co*b
                                model=rng.choice([12,13,14,15,16]) if (i%4==0 and j%3==0) or rng.random()<.105 else rng.choice(zone)
                                align=tilt+(math.pi*.5 if (ix+iy)%5==1 else 0)
                                self.plant(u,s,model,align)
                            j+=1;sy+=ds*(1.65 if j%5==0 else 1.)
                        i+=1;ux+=dw*(1.40 if i%6==0 else 1.)
                    if rng.random()<.72:
                        u=self.cu+cx-co*length*.52+si*width*.53
                        s=self.cs+cy-si*length*.52-co*width*.53
                        self.track(u,s,tilt,length*1.04,rng.uniform(.0033,.0060),ix%3)
                py+=block_s;iy+=1
            px+=block_u;ix+=1
        # On the previously smooth megablock crowns use smaller service buildings
        # to imply both refinery-scale machinery and the intricacy of real streets.
        pitch=.021 if self.density>.9 else .034
        u=self.cu-self.rx
        while u<self.cu+self.rx:
            s=self.cs-self.ry+rng.uniform(0,.014)
            while s<self.cs+self.ry:
                if rng.random()<.87:
                    self.plant(u,s,rng.choice([2,3,5,6,8,11,11,12,13,14,15,16]),0,mode='roof')
                s+=pitch*rng.uniform(.93,1.07)
            u+=pitch*rng.uniform(.94,1.05)

    def develop_frontages(self,ob):
        # The tower walls are invisible to nadir survey rays. Work in their
        # individual facade frames, ray-certifying both sides of every gallery.
        geo=ob.data;verts=np.empty(len(geo.vertices)*3,'f');geo.vertices.foreach_get('co',verts);verts=verts.reshape(-1,3)
        c0,up=ring.world_frame(self.cu,self.cs,.3)
        rng=self.rng
        for poly in geo.polygons:
            ids=poly.vertices
            if len(ids)!=4:continue
            a,b,c,d=[Vector(verts[k]) for k in ids]
            mid=(a+b+c+d)*.25
            if (mid-c0).length>self.rx*1.4:continue
            no=Vector(poly.normal).normalized()
            if abs(no.dot(up))>.63:continue
            if abs((b-a).dot(up))>abs((d-a).dot(up)):b,d=d,b
            dx=(b-a).length;dy=(d-a).length
            if dx<.011 or dy<.0058:continue
            ux=(b-a).normalized();vy=no.cross(ux)
            if vy.dot(d-a)<0:ux=-ux;vy=-vy
            rot=tuple(Matrix((ux,vy,no)).transposed().to_euler())
            multiple=dx>.038 and dy>.012
            nx=max(1,int(dx/(.055 if multiple else .019)));ny=max(1,int(dy/(.016 if multiple else .0093)))
            family=rng.choice([20,20,21,22]) if multiple else rng.choice([17,17,18,19])
            for j in range(ny):
                for i in range(nx):
                    if rng.random()>(.85 if self.density>.9 else .28):continue
                    f=(i+.5)/nx;t=(j+.5)/ny
                    pt=a.lerp(b,f).lerp(d.lerp(c,f),t)
                    hit,n,idx,dist=self.bvh.ray_cast(pt+no*.016,-no,.033)
                    if hit is None or (hit-pt).length>.00070:continue
                    model=family if rng.random()>.18 else rng.choice([20,21,22] if multiple else [17,18,19])
                    w,h=self.widths[model]
                    sx=min(1.25,dx/nx*1000*.89/w)
                    sy=min(1.28,dy/ny*1000*.88/h)
                    if sx<.40 or sy<.40:continue
                    valid=True
                    for x,y in [(-1,-1),(1,1)]:
                        test=pt+ux*x*w*sx*.00049+vy*y*h*sy*.00049
                        p,*_=self.bvh.ray_cast(test+no*.008,-no,.017)
                        if p is None or (p-test).length>.00085:
                            valid=False;break
                    if not valid:continue
                    self.pos.append(tuple(pt-no*.00009));self.rot.append(rot)
                    self.sizes.append((sx*.001,sy*.001,.001*rng.uniform(.79,1.50)))
                    self.indices.append(model);self.facades+=1

    def local_routes(self,ob):
        # Original coarse road glass floats over sudden height changes. Re-survey
        # each historical route and reconstruct it as a narrow, decked tramway.
        cs=self.cs;typ=ring.section(cs)
        for k,poly in enumerate(ob.data.polygons):
            vs=[ob.matrix_world@ob.data.vertices[j].co for j in poly.vertices]
            if len(vs)!=4:continue
            a=(vs[0]+vs[3])*.5;b=(vs[1]+vs[2])*.5
            axis=(b-a);ln=axis.length
            if ln<.002:continue
            axis.normalize();count=max(3,int(ln/.009))
            old=None
            for j in range(count+1):
                q=a.lerp(b,j/count);ang=math.atan2(q.y,q.x)
                up=Vector((typ[2]*math.cos(ang),typ[2]*math.sin(ang),typ[3])).normalized()
                hit,n,idx,dist=self.bvh.ray_cast(q+up*1.35,-up,2.75)
                if hit is None or abs(n.dot(up))<.67 or self.kinds[idx] in (3,4):old=None;continue
                if n.dot(up)<0:n=-n
                right=axis.cross(n).normalized()
                half=.0024 if k%4 else .00325
                left=hit-right*half+n*.00031;right_edge=hit+right*half+n*.00031
                if old:
                    pp,pn,pl,pr=old
                    if abs((hit-pp).dot(pn))<.0018 and n.dot(pn)>.94:
                        j0=self.roads.vertices([pl,left,right_edge,pr])
                        self.roads.face((j0+3,j0+2,j0+1,j0),0)
                        # Line of illuminated service doors with black intervals.
                        if j%3==1 and k%5!=0:
                            direction=hit-pp;start=pr+direction*.20;stop=pr+direction*.69
                            thick=right*(.0011 if k%9 else .0016)
                            j0=self.roads.vertices([start,stop,stop-thick,start-thick])
                            self.roads.face((j0+3,j0+2,j0+1,j0),10 if k%5==1 else 9)
                old=hit,n,left,right_edge
        ob.hide_render=True;ob.hide_viewport=True
        ob['Reconstruction']='Narrow surface-surveyed tramways and illuminated doorways in Urban fabric.'

    def finish(self):
        coords=np.asarray(self.pos,dtype='f')
        mesh=bpy.data.meshes.new(self.title+' • surveyed placement points')
        mesh.vertices.add(len(coords));mesh.vertices.foreach_set('co',coords.ravel())
        for name,typ,prop,values in [('facility','INT','value',np.asarray(self.indices,dtype='i')),
                                     ('footprint_km','FLOAT_VECTOR','vector',np.asarray(self.sizes,dtype='f')),
                                     ('local_orientation','FLOAT_VECTOR','vector',np.asarray(self.rot,dtype='f'))]:
            attr=mesh.attributes.new(name,typ,'POINT')
            attr.data.foreach_set(prop,values.ravel())
        mesh.update()
        ob=bpy.data.objects.new('Urban fabric | '+self.title,mesh);self.group.objects.link(ob)
        mod=ob.modifiers.new('Editable city-family instances', 'NODES');mod.node_group=self.nt
        ob['Facilities']=len(self.pos)
        if self.roads.faces:
            self.roads.finish('Urban fabric | '+self.title+' arterial ways',self.group)
        print('Urban survey:',self.title,len(self.pos),'facilities;',self.facades,'facade assemblies',flush=True)


def municipal_finishes():
    """Recover city-scale hatches and windows from large cast-metal pieces locally."""
    versions={}
    def finish(src):
        if src in versions:return versions[src]
        mt=src.copy();mt.name=src.name+' / municipal surface'
        tree=mt.node_tree;n=tree.nodes;link=tree.links.new
        b=next(nd for nd in n if nd.type=='BSDF_PRINCIPLED')
        uv=n.new('ShaderNodeTexCoord');uv.location=(-1190,810)
        mul=n.new('ShaderNodeVectorMath');mul.operation='SCALE';mul.location=(-1000,810)
        mul.label='City-scale service-plate etching';mul.inputs['Scale'].default_value=8.5
        link(uv.outputs['UV'],mul.inputs[0])
        if any(a in src.name for a in ['Hearth glass','work lamps']):
            # The original district routes are up to dozens of km wide; resolve
            # each strip into small occupied buildings and mostly dark road lanes.
            image=bpy.data.images.get('Empire_metropolis_glazing.png')
            if image is None:raise ValueError('Metropolitan glazing must be packed with the base ring')
            tex=n.new('ShaderNodeTexImage');tex.image=image;tex.location=(-735,840)
            tex.label='Workrooms separated by unlit carriageways'
            link(mul.outputs[0],tex.inputs['Vector'])
            energy=n.new('ShaderNodeMath');energy.operation='MULTIPLY_ADD';energy.location=(-420,820)
            energy.inputs[1].default_value=6.0;energy.inputs[2].default_value=.042
            link(tex.outputs[0],energy.inputs[0]);link(energy.outputs[0],b.inputs['Emission Strength'])
            b.inputs['Base Color'].default_value=(.059,.059,.051,1)
            b.inputs['Metallic'].default_value=.43;b.inputs['Roughness'].default_value=.61
        else:
            for node in n:
                if node.type=='TEX_IMAGE' and node.image and node.image.name.startswith('Empire_') and not node.inputs['Vector'].is_linked:
                    link(mul.outputs[0],node.inputs['Vector'])
            rough=b.inputs['Roughness']
            if rough.is_linked:
                prev=rough.links[0].from_socket
                remap=n.new('ShaderNodeMath');remap.operation='MULTIPLY_ADD'
                remap.label='Weathered metropolitan roofs';remap.location=(0,-630)
                remap.inputs[1].default_value=.70;remap.inputs[2].default_value=.22
                link(prev,remap.inputs[0]);link(remap.outputs[0],rough)
            b.inputs['Metallic'].default_value*=.80
        versions[src]=mt;return mt
    for ward in [1,2,4,6]:
        for prefix in ['70.','71.']:
            ob=next((o for o in bpy.data.objects if o.name.startswith(f'{prefix}{ward} | ')),None)
            if not ob:continue
            for slot in ob.material_slots:
                src=slot.material
                if src and src.use_nodes and ' / municipal surface' not in src.name:slot.material=finish(src)


def install(photo_scene):
    original=bpy.data.collections.get(NAME)
    if original:return original
    empire=bpy.data.collections['EMPIRE  /  50,000 km generation ship']
    group=bpy.data.collections.new(NAME)
    materials=finishes();kit,widths=models(materials)
    kit['Unit']='km';kit['Purpose']='Editable source modules for the urban Geometry Nodes point layers.'
    nt=point_instancer(group,kit)
    # Link the finished district as a single collection, keeping it out of its own survey.
    for i,site in enumerate(SITES):
        district=District(group,empire,kit,nt,widths,site,723191+i*39,materials)
        district.layout()
        idx=[6,2,1,4][i]
        district.develop_frontages(next(o for o in empire.all_objects if o.name.startswith(f'70.{idx} | ')))
        district.local_routes(next(o for o in empire.all_objects if o.name.startswith(f'71.{idx} | ')))
        district.finish()
    municipal_finishes()
    empire.children.link(group)
    return group
