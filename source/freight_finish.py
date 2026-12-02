"""Kilometre-scale rebuild of the Pelagic carrier's two traction crossheads.

The photographs and the film point at the same H01 collection instance. The
ordinary carriers retain their existing kit. Earlier H01 castings are archived
through a named, reversible modifier on the original chassis and fittings.
"""
from math import cos, sin, pi, tau
import bpy
import numpy as np
from mathutils import Vector

from intake_detail import Works


NAME='Pelagic / traction castings, bearing faces and lifting eyes'
X,Y,Z=(Vector(x) for x in ((1,0,0),(0,1,0),(0,0,1)))
GRAPHITE,IRON,SKIN,MACHINED,JOINT,OCHRE,OXIDE,SEAL,CERAMIC,WHITE,AMBER=range(11)


def finishes():
    palette=[
        ('Manganese rail steel',(.078,.088,.094),.65,.54),
        ('Forged and heat-treated iron',(.164,.179,.175),.71,.52),
        ('Removable mill covers',(.202,.210,.198),.62,.53),
        ('Turned flange edges',(.345,.347,.309),.80,.39),
        ('Oiled joint bedding',(.037,.043,.044),.43,.56),
        ('Fired ochre safety enamel',(.344,.142,.049),.46,.51),
        ('Exposed red-brown primer',(.163,.094,.060),.55,.64),
        ('Phenolic seal and lubrication channel',(.033,.038,.039),.16,.63),
        ('Inspection chalk and worn ceramic',(.49,.459,.375),.25,.51),
    ]
    result=[]
    for name,col,metal,rough in palette:
        mat=bpy.data.materials.new('Pelagic finish | '+name);mat.use_nodes=True
        mat.diffuse_color=(*col,1)
        tree=mat.node_tree;link=tree.links.new
        bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED');bs.location=(440,80)
        bs.inputs['Metallic'].default_value=metal
        tc=tree.nodes.new('ShaderNodeTexCoord');tc.location=(-1000,210)
        grain=tree.nodes.new('ShaderNodeVectorMath');grain.operation='MULTIPLY';grain.location=(-810,280)
        grain.inputs[1].default_value=(.81,.27,1.72);link(tc.outputs['Object'],grain.inputs[0])
        patina=tree.nodes.new('ShaderNodeTexNoise');patina.label='Rolled stock and broad tonal wear'
        patina.location=(-610,280);patina.inputs['Scale'].default_value=.54
        patina.inputs['Detail'].default_value=3.0;patina.inputs['Roughness'].default_value=.56
        link(grain.outputs[0],patina.inputs[0])
        shade=tree.nodes.new('ShaderNodeValToRGB');shade.location=(-320,280)
        shade.color_ramp.interpolation='EASE'
        for el,k,factor in zip(shade.color_ramp.elements,(.23,.76),(.73,1.13)):
            el.position=k;el.color=(*[v*factor for v in col],1)
        link(patina.outputs['Fac'],shade.inputs[0]);link(shade.outputs[0],bs.inputs['Base Color'])
        rf=tree.nodes.new('ShaderNodeMath');rf.operation='MULTIPLY_ADD';rf.location=(-70,70)
        rf.inputs[1].default_value=.18;rf.inputs[2].default_value=rough-.09
        link(patina.outputs['Fac'],rf.inputs[0]);link(rf.outputs[0],bs.inputs['Roughness'])
        score=tree.nodes.new('ShaderNodeTexNoise');score.label='Fine machine finish'
        score.location=(-590,-140);score.inputs['Scale'].default_value=18.0;score.inputs['Detail'].default_value=1.75
        link(grain.outputs[0],score.inputs[0])
        bump=tree.nodes.new('ShaderNodeBump');bump.location=(160,-125);bump.inputs['Strength'].default_value=.13
        bump.inputs['Distance'].default_value=.008;link(score.outputs['Fac'],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
        result.append(mat)
    for name,col,strength in [('Service white',(.82,.87,.79),1.6),('Slit amber',(1.,.41,.115),1.70)]:
        m=bpy.data.materials.new('Pelagic finish | '+name);m.use_nodes=True
        b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value=(*col,1);b.inputs['Emission Color'].default_value=(*col,1)
        b.inputs['Emission Strength'].default_value=strength;result.append(m)
    return result


def islands(mesh):
    """The builder gives every manufactured solid its own connected vertex set."""
    co=np.empty(len(mesh.vertices)*3,dtype='f');mesh.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    edges=np.empty(len(mesh.edges)*2,dtype='i');mesh.edges.foreach_get('vertices',edges)
    parent=list(range(len(co)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    for i,j in edges.reshape(-1,2):
        a,b=root(i),root(j)
        if a!=b:parent[b]=a
    groups={}
    for k in range(len(co)):groups.setdefault(root(k),[]).append(k)
    vertex_material=np.zeros(len(co),dtype='i')
    for poly in mesh.polygons:vertex_material[poly.vertices[0]]=poly.material_index
    for inds in groups.values():
        points=co[inds]
        yield inds,points,(points.max(0)+points.min(0))*.5,np.ptp(points,axis=0),int(np.max(vertex_material[inds]))


def retire(ob,kind):
    marked=np.zeros(len(ob.data.vertices),dtype=bool);studs=[];count=0
    for indices,points,c,d,material in islands(ob.data):
        x,y,z=c
        if kind=='chassis':
            bogie=abs(abs(z)-50)<.02 and (
                (abs(x-20)<.02 and abs(y)<.02 and d[1]>28) or
                (abs(x-12)<.02 and abs(abs(y)-9.08)<.03 and d[0]>24.9))
            lid=abs(abs(z-10)-50)<.03 and abs(x-21)<.02 and abs(y)<.02
            side=abs(abs(z-1)-50)<.03 and abs(x-9)<.02 and abs(abs(y)-9.08)<.025
            wheel=(abs(abs(y)-9.08)<.025 and abs(abs(abs(z)-50)-5.2)<.028
                   and (abs(x-.4)<.025 or abs(x-6.95)<.025))
            remove=bogie or lid or side or wheel
        else:
            # Nine-sided flat studs on the small ceramic-vessel access pads.
            vessel_stud=len(indices)==27 and material==6 and d.max()<1.22
            if vessel_stud:
                a=Vector(points[:9].mean(0));b=Vector(points[-9:].mean(0))
                studs.append((a,(b-a).normalized()))
            relay=(abs(x-40)<.03 and (abs(abs(y)-32.6)<.03 or abs(abs(y)-33.9)<.03)
                   and min(abs(z+24.9),abs(z-27.1))<.03)
            old_tabs=(abs(x-21.5)<.03 and abs(abs(z-10.7)-50)<.04 and abs(y)<=9.08 and abs(d[0]-5.1)<.04)
            remove=vessel_stud or relay or old_tabs
        if remove:marked[indices]=True;count+=1
    attr=ob.data.attributes.new('Superseded Pelagic castings','BOOLEAN','POINT')
    attr.data.foreach_set('value',marked)
    tree=bpy.data.node_groups.new('Pelagic | retain or restore the first castings','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    n=tree.nodes.new;ln=tree.links.new
    a=n('NodeGroupInput');b=n('NodeGroupOutput');b.location=(340,90)
    tag=n('GeometryNodeInputNamedAttribute');tag.data_type='BOOLEAN';tag.inputs['Name'].default_value=attr.name
    tag.location=(-220,-120);a.location=(-220,110)
    cut=n('GeometryNodeDeleteGeometry');cut.domain='POINT';cut.location=(35,100)
    ln(a.outputs[0],cut.inputs[0]);ln(tag.outputs['Attribute'],cut.inputs[1]);ln(cut.outputs[0],b.inputs[0])
    mod=ob.modifiers.new('First casting | retained drawing','NODES');mod.node_group=tree
    ob.modifiers.move(len(ob.modifiers)-1,0)
    return count,studs


def rounded(poly,factor=.20):
    pts=[Vector(p) for p in poly];curve=[]
    for i,pt in enumerate(pts):
        prev=pts[i-1];nxt=pts[(i+1)%len(pts)]
        near=pt.lerp(prev,factor);far=pt.lerp(nxt,factor)
        for k in range(6):
            t=k/5
            curve.append(near*(1-t)**2+pt*(2*t*(1-t))+far*t*t)
    return curve


def radial_contour(poly,origin,angles):
    result=[]
    for a in angles:
        ray=Vector((cos(a),sin(a)));values=[]
        for p,q in zip(poly,poly[1:]+poly[:1]):
            seg=q-p;den=ray.cross(seg)
            if abs(den)<1e-8:continue
            d=p-origin;along=d.cross(seg)/den;t=d.cross(ray)/den
            if along>0 and -.0001<=t<=1.0001:values.append(along)
        if not values:raise ValueError('Casting contour does not contain its bearing axis')
        result.append(origin+ray*min(values))
    return result


def casting(g,origin,u,v,n,outer,inner,bore_center,back,front,face_mat=IRON,scale=1):
    """Make both faces, the bevelled perimeter, and an open stepped bore."""
    count=64;angles=[j*tau/count for j in range(count)];o=Vector(bore_center)
    aft=radial_contour(rounded(outer,.24),o,angles);hole=radial_contour(rounded(inner,.32),o,angles)
    # t is measured from outer silhouette to the actual inner wall.
    layers=[(.08,back,GRAPHITE),(.018,back+.10*scale,IRON),(0,back+.42*scale,IRON),
            (0,front-.56*scale,IRON),(.017,front-.19*scale,IRON),(.045,front+.04*scale,face_mat),
            (.13,front+.12*scale,face_mat),(.42,front-.015*scale,face_mat),
            (.72,front-.05*scale,face_mat),(.86,front+.035*scale,IRON),
            (.92,front+.075*scale,MACHINED),(.973,front-.04*scale,IRON),
            (1.,front-.43*scale,JOINT),(1.,back+.41*scale,JOINT),(.966,back+.09*scale,GRAPHITE),
            (.90,back,GRAPHITE)]
    rows=[]
    for t,depth,mat in layers:
        pts=[a.lerp(b,t) for a,b in zip(aft,hole)]
        rows.append(g.vertices(origin+n*depth+u*p.x+v*p.y for p in pts))
    reverse=u.cross(v).dot(n)<0
    for k,start in enumerate(rows):
        following=rows[(k+1)%len(rows)]
        for i in range(count):
            j=(i+1)%count
            poly=(start+i,start+j,following+j,following+i)
            g.face(poly[::-1] if reverse else poly,layers[k][2],k not in (11,12,15))


def pin(g,p,normal,r,kind=0):
    """Flush, radiused lock nut with a dark drive recess and a witness tick."""
    p=Vector(p);n=Vector(normal).normalized()
    g.profile(p-n*(r*.035),p+n*r*.16,[(0,r*.97),(.16,r*1.05),(.65,r*1.05),(1,r*.93)],JOINT,20)
    g.profile(p+n*r*.14,p+n*r*.28,[(0,r*.76),(.30,r*.83),(.81,r*.83),(1,r*.71)],MACHINED,24)
    g.profile(p+n*r*.279,p+n*r*.30,[(0,r*.33),(1,r*.32)],SEAL,6,False,.18 if kind else .46)


def actuators(g,center,sy):
    x=20.60;y=sy*6.95
    lo=center-5.98;hi=center+5.78
    g.profile((x,y,lo),(x,y,hi),[(0,1.73),(.08,2.14),(.16,2.12),(.20,1.67),(.57,1.67),
              (.60,2.04),(.67,2.01),(.70,.98),(.88,.98),(.92,1.37),(1,1.37)],IRON,36)
    g.profile((x,y,center+2.15),(x,y,center+4.46),[(0,1.03),(1,1.03)],MACHINED,36)
    for dz in (-4.70,-3.95,.76,1.43):
        g.hoop((x,y,center+dz),Z,1.75 if dz<0 else 1.98,.095,MACHINED,28)
    for j in range(2):
        yy=y+sy*(2.05+1.03*j)
        g.path([(x-.1,yy,center-5.67),(x,yy,center-.51),(x+.23,yy-.43*sy,center+.04),
                (x+.23,yy-.43*sy,center+4.7-j*.86)],.23 if j==0 else .15,OXIDE if j==0 else MACHINED,10)


def wheel(g,cy,cz):
    g.profile((-5.54,cy,cz),(6.35,cy,cz),[(0,4.68),(.026,5.21),(.071,5.81),(.121,5.98),
        (.181,5.98),(.218,5.78),(.255,5.53),(.34,5.19),(.43,5.085),(.58,5.08),
        (.66,5.19),(.75,5.55),(.80,5.85),(.835,5.99),(.91,5.97),(.96,5.53),(1,4.71)],IRON,56)
    for x,sign in ((-5.54,-1),(6.35,1)):
        g.profile((x,cy,cz),(x+sign*.36,cy,cz),[(0,4.66),(.16,4.78),(.49,4.73),(1,4.36)],GRAPHITE,48)
        g.hoop((x+sign*.30,cy,cz),X,4.24,.13,MACHINED,44)
        g.profile((x+sign*.33,cy,cz),(x+sign*1.5,cy,cz),[(0,2.39),(.17,2.45),(.28,2.13),(.84,1.98),(1,1.78)],MACHINED,40)
        for i in range(9):
            ang=i*tau/9+.18
            pin(g,(x+sign*.355,cy+3.45*cos(ang),cz+3.45*sin(ang)),X*sign,.29)


def crosshead(g,act,rail,marks,z):
    # x is across the bearings, y across the instrument tray, z follows the cable.
    for side in (-1,1):
        origin=Vector((0,0,z))
        local_y=Y*side
        outer=[(.08,-7.74),(1.48,-8.88),(10.8,-8.90),(13.83,-6.81),(14.40,-3.1),
               (14.31,5.56),(12.69,8.51),(7.75,8.85),(1.42,8.34),(.08,6.73)]
        inner=[(3.15,-4.89),(7.78,-5.41),(10.14,-4.23),(10.83,-1.22),(10.28,3.52),
               (8.42,5.26),(4.42,5.01),(2.60,3.12),(2.80,-1.34)]
        casting(g,origin,local_y,Z,X,outer,inner,(6.75,.1),17.33,24.12)
        actuators(act,z,side)
        # Outside cheek has an eccentric inspection aperture between the two axles.
        outer=[(-1.0,-7.56),(1.25,-9.52),(13.8,-9.51),(19.33,-6.76),(20.18,-4.61),
               (20.19,5.48),(16.17,8.97),(5.52,9.11),(-.68,7.23)]
        inner=[(3.75,-3.83),(8.45,-5.43),(13.03,-4.55),(15.18,-1.34),(13.8,2.97),
               (9.06,4.32),(5.00,3.04),(3.28,.43)]
        casting(g,origin,X,Z,local_y,outer,inner,(9,-.26),8.52,12.83)
        for k in (-1,1):
            # Twin load rails bypass the open middle, at the real roller elevations.
            rail.girder((-1.20,side*7.37,z+k*7.01),(18.3,side*7.02,z+k*5.86),1.72,1.91,GRAPHITE)
            rail.girder((5.26,side*7.73,z+k*7.18),(14.3,side*7.81,z+k*4.45),.85,.96,IRON)
            wheel(act,side*9.08,z+k*5.2)
        for sy,dz,r in ((2.05,-6.86,.30),(11.3,-5.61,.41),(12.6,4.30,.44),(2.16,6.4,.31)):
            pin(marks,(24.19,side*sy,z+dz),X,r)
        for xx,dz,r in ((.83,-5.7,.40),(9.8,-7.8,.39),(16.13,5.72,.36),(2.05,6.77,.33)):
            pin(marks,(xx,side*12.89,z+dz),local_y,r)
        # A removable depth-gauge plate alongside the cassette has a shadow lip.
        for j in range(5):
            yy=side*(11.83+.12*(j%2));zz=z-2.19+j*.79
            a=Vector((24.20,yy,zz))
            marks.girder(a,a+Y*(side*(.83 if j in (0,4) else .48)),.113,.038,CERAMIC if j!=3 else OXIDE)
    # Central split seam: two casting halves are tied by upper/lower transverse keys.
    for dz in (-6.87,6.90):
        rail.girder((20.55,-3.3,z+dz),(20.55,3.3,z+dz),1.5,1.34,IRON)
        marks.deck(23.08,0,z+dz-.41,1.68,2.25,.56,GRAPHITE,.36)
    # A gasket continuous under the four separate, replaceable nose shoes.
    rail.deck(20.45,0,z+8.58,7.38,27.18,.86,JOINT,.32)
    for i,(cy,w) in enumerate(((-10.14,6.50),(-3.68,5.90),(2.71,6.26),(9.30,6.27))):
        rail.deck(20.58,cy,z+9.31,6.83,w,1.64,OCHRE,.30)
        rail.deck(20.59,cy,z+10.90,6.58,w-.24,.245,OXIDE if i==1 else OCHRE,.30)
        # The exposed guide bar is milled; it is distinct from the softer safety shoe.
        rail.deck(19.16,cy,z+11.136,2.37,w-.78,.13,SKIN if i%2 else IRON,.27)
        for yy in (cy-w*.29,cy+w*.29):
            pin(marks,(22.57,yy,z+11.13),Z,.23)
        if i in (0,3):
            for j in range(3):
                marks.deck(20.56+j*.42,cy+w*.30,z+11.152,.22,1.06-j*.12,.026,GRAPHITE,.09)
    for j in range(4):
        y=-1.30+j*.86
        rail.deck(23.00,y,z+9.20,.82,.54,.39,IRON,.28)


def lifting_eyes(g,detail):
    for side in (-1,1):
        for z in (-24.9,27.1):
            origin=Vector((40,side*32.60,z));n=Y*side
            outside=[(-1.33,1.57),(-1.1,1.89),(.93,1.80),(1.39,1.12),(1.37,-.51),
                     (1.02,-1.32),(.36,-1.69),(-.59,-1.58),(-1.32,-.81)]
            hole=[(.65*cos(i*tau/24),-.54+.64*sin(i*tau/24)) for i in range(24)]
            for offset in (-.78,.73):
                casting(g,origin+n*offset,X,Z,n,outside,hole,(0,-.54),-.31,.33,IRON,.33)
            for x in (-.78,.71):
                g.girder(origin+X*x+Z*1.10-n*1.03,origin+X*x+Z*1.10+n*1.03,.56,.55,GRAPHITE)
            for j in range(3):
                p=origin+X*(-.55+j*.47)+Z*.88+n*1.085
                detail.girder(p,p+X*.26,.13,.11,AMBER if j==0 else WHITE)


def instrument_studs(g,studs):
    # A spun washer and a recessed drive replace the low-poly bumps on the tank jackets.
    for i,(p,n) in enumerate(studs):
        g.profile(p-n*.020,p+n*.132,[(0,.44),(.15,.525),(.52,.53),(.83,.475),(1,.41)],IRON,26)
        g.profile(p+n*.129,p+n*.176,[(0,.346),(.2,.38),(.79,.38),(1,.32)],MACHINED,24)
        g.profile(p+n*.173,p+n*.182,[(0,.166),(1,.153)],JOINT,8,False,i*.31)


def install(photo):
    hero=photo.objects['H01 | Pelagic freight carrier'];master=hero.instance_collection
    if existing:=master.children.get(NAME):return existing
    chassis=next(o for o in master.objects if o.name.startswith('Chassis |'))
    fittings=next(o for o in master.objects if o.name.startswith('Fittings |'))
    # The two meshes are unique to H01 even if their source materials are shared.
    for ob in (chassis,fittings):
        if ob.data.users>1:ob.data=ob.data.copy()
    changed,_=retire(chassis,'chassis');access,studs=retire(fittings,'fittings')
    if changed!=28 or not studs:
        raise ValueError(f'Expected the original 28 traction castings and jacket studs; found {changed} and {len(studs)}')
    mats=finishes()
    for ob in (chassis,fittings):
        for index,replacement in ((0,GRAPHITE),(3,IRON),(6,MACHINED),(11,SKIN),(12,OCHRE)):
            ob.data.materials[index]=mats[replacement]
    group=bpy.data.collections.new(NAME);master.children.link(group)
    casting_geo,act,rail,detail,padeyes=(Works(mats) for _ in range(5))
    for station in (-50,50):crosshead(casting_geo,act,rail,detail,station)
    lifting_eyes(padeyes,detail);instrument_studs(detail,studs)
    for geom,name in ((casting_geo,'Split forged crossheads and inspection throats'),
                      (act,'Crowned sheaves, working pistons and pin bearings'),
                      (rail,'Tension rails and renewable ochre nose shoes'),
                      (detail,'Access fasteners, witness marks and survey lights'),
                      (padeyes,'Paired, bored service padeyes')):
        geom.finish('Pelagic | '+name,group)
    group['Original castings archived']=changed
    group['Replaced service fittings']=access
    group['Spun jacket access studs']=len(studs)
    group['Dimensions']='Local kilometres. Original rope axis is Z; sheaves sit at y = ±9.08 km.'
    return group
