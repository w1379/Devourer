"""Film 04's Atlantic locked-coil hawser and matching travelling traction gear.

Cable coordinates use Blender units. Builder dimensions and chainage use km.
The bearer follows the original H01 concession's cubic from socket to socket.
"""
from math import cos, sin, tau

import bpy
import numpy as np

from freight_finish import actuators, wheel
from ingress import arrange
from intake_detail import Works


HERO = 'Film 04 | H01 · Atlantic water and ore'
ASSEMBLY = 'Film 04 | H01 locked-coil haulage line'
RADIUS = 8.48
PITCH = 125.0
OLD_AXLE = 9.08
AXLE = RADIUS + 5.08
SHIFT = AXLE - OLD_AXLE


def curved_frame(points, t):
    t = np.reshape(t, (-1, 1))
    s = 1 - t
    a,b,c,d = points
    center = s**3*a + 3*s*s*t*b + 3*s*t*t*c + t**3*d
    v = s*s*(b-a) + 2*t*s*(c-b) + t*t*(d-c)
    v /= np.linalg.norm(v,axis=1)[:,None]
    ex = np.cross([0.,0.,1.],v)
    ex /= np.linalg.norm(ex,axis=1)[:,None]
    return center, ex, np.cross(v,ex)


def steel_material(name, rgb, roughness, metal):
    mat = bpy.data.materials.new('H01 armour | '+name)
    mat.diffuse_color = (*rgb,1)
    mat.use_nodes = True
    tree = mat.node_tree
    bs = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Specular IOR Level'].default_value = .24
    bs.inputs['Roughness'].default_value = roughness
    uv = tree.nodes.new('ShaderNodeAttribute')
    uv.attribute_name = 'Mill coordinates'
    uv.label = 'Physical chainage along each drawn section'
    uv.location = (-620,160)
    grain = tree.nodes.new('ShaderNodeTexNoise')
    grain.label = 'Longitudinal wear in the cold-drawn faces'
    grain.inputs['Scale'].default_value = 1.0
    grain.inputs['Detail'].default_value = 2.2
    grain.location = (-410,160)
    tree.links.new(uv.outputs['Vector'],grain.inputs['Vector'])
    color = tree.nodes.new('ShaderNodeValToRGB')
    color.location = (-170,160)
    for element,position,factor in zip(color.color_ramp.elements,(.30,.71),(.55,1.15)):
        element.position=position
        element.color=(*(x*factor for x in rgb),1)
    tree.links.new(grain.outputs['Fac'],color.inputs['Fac'])
    # Three shallow longitudinal flutes in each locked crown. Their optical
    # contrast fades to the average steel finish along the receding line.
    divide=tree.nodes.new('ShaderNodeSeparateXYZ')
    divide.location=(-600,-125)
    tree.links.new(uv.outputs['Vector'],divide.inputs[0])
    def scalar(operation,a,b=None):
        node=tree.nodes.new('ShaderNodeMath')
        node.operation=operation
        for target,value in zip(node.inputs,(a,b)):
            if value is None:
                continue
            if isinstance(value,(int,float)):
                target.default_value=value
            else:
                tree.links.new(value,target)
        return node.outputs[0]
    phase=scalar('ARCTAN2',divide.outputs['Y'],divide.outputs['X'])
    phase.node.label='Position across the locking steels'
    wave=scalar('COSINE',scalar('MULTIPLY',phase,84.0))
    flutes=scalar('MAXIMUM',scalar('SUBTRACT',wave,.18),0.)
    camera=tree.nodes.new('ShaderNodeCameraData')
    camera.location=(-600,-350)
    lod=tree.nodes.new('ShaderNodeMapRange')
    lod.clamp=True
    lod.inputs['From Min'].default_value=.21
    lod.inputs['From Max'].default_value=.68
    lod.inputs['To Min'].default_value=1.
    lod.inputs['To Max'].default_value=0.
    tree.links.new(camera.outputs['View Distance'],lod.inputs['Value'])
    grooves=scalar('MULTIPLY',flutes,lod.outputs['Result'])
    bumped=tree.nodes.new('ShaderNodeBump')
    bumped.label='Three drawn flutes per crown'
    bumped.invert=True
    bumped.inputs['Strength'].default_value=.44
    bumped.inputs['Distance'].default_value=.000035
    tree.links.new(grooves,bumped.inputs['Height'])
    tree.links.new(bumped.outputs['Normal'],bs.inputs['Normal'])
    longwear=tree.nodes.new('ShaderNodeTexNoise')
    longwear.label='Oxidation along successive lengths of armour'
    longwear.inputs['Scale'].default_value=.22
    longwear.inputs['Detail'].default_value=3.4
    longwear.inputs['Roughness'].default_value=.66
    longwear.inputs['Distortion'].default_value=.35
    tree.links.new(uv.outputs['Vector'],longwear.inputs['Vector'])
    oxidation=tree.nodes.new('ShaderNodeValToRGB')
    oxidation.label='Oxide remains in pockets between running lands'
    for el,pos,val in zip(oxidation.color_ramp.elements,(.44,.64),(0.,.84)):
        el.position=pos;el.color=(val,val,val,1)
    tree.links.new(longwear.outputs['Fac'],oxidation.inputs['Fac'])
    oxide_tint=tree.nodes.new('ShaderNodeMixRGB')
    oxide_tint.inputs[2].default_value=(.051,.044,.039,1)
    tree.links.new(oxidation.outputs['Color'],oxide_tint.inputs[0])
    tree.links.new(color.outputs['Color'],oxide_tint.inputs[1])
    # A second scale of pitting disrupts the specular lobe independently of
    # the longitudinal marks, giving the load skin a dry, scabbed appearance.
    pits=tree.nodes.new('ShaderNodeTexNoise')
    pits.inputs['Scale'].default_value=2.6
    pits.inputs['Detail'].default_value=2.5
    pins=tree.nodes.new('ShaderNodeVectorMath')
    pins.operation='MULTIPLY'
    pins.inputs[1].default_value=(.67,.67,3.7)
    tree.links.new(uv.outputs['Vector'],pins.inputs[0])
    tree.links.new(pins.outputs[0],pits.inputs['Vector'])
    peened=tree.nodes.new('ShaderNodeBump')
    peened.label='Weather-pitted iron'
    peened.inputs['Strength'].default_value=.31
    peened.inputs['Distance'].default_value=.000053
    tree.links.new(pits.outputs['Fac'],peened.inputs['Height'])
    tree.links.new(bumped.outputs['Normal'],peened.inputs['Normal'])
    tree.links.new(peened.outputs['Normal'],bs.inputs['Normal'])
    tint=tree.nodes.new('ShaderNodeMixRGB')
    tint.inputs[2].default_value=(*(v*.33 for v in rgb),1)
    tree.links.new(scalar('MULTIPLY',grooves,.27),tint.inputs[0])
    tree.links.new(oxide_tint.outputs['Color'],tint.inputs[1])
    # Each outer running land has independent, scarf-welded wear lengths. The
    # diagonal joints are cut into the surface and pass beneath the sheaves.
    yard=tree.nodes.new('ShaderNodeAttribute')
    yard.attribute_name='Traction land schedules'
    axes=tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(yard.outputs['Vector'],axes.inputs[0])
    repeat=scalar('FRACT',axes.outputs[0])
    joint=tree.nodes.new('ShaderNodeValToRGB')
    joint.label='Weld toe, bright lip and dressed steel'
    stops=((0.,.50),(.009,.38),(.019,1.12),(.035,1.0),(.973,1.0),(.994,.64))
    for i,(where,value) in enumerate(stops):
        element=joint.color_ramp.elements[i] if i<2 else joint.color_ramp.elements.new(where)
        element.position=where
        element.color=(value,value,value,1)
    tree.links.new(repeat,joint.inputs[0])
    stock=tree.nodes.new('ShaderNodeCombineXYZ')
    tree.links.new(scalar('FLOOR',axes.outputs[0]),stock.inputs[0])
    tree.links.new(axes.outputs[1],stock.inputs[1])
    lot=tree.nodes.new('ShaderNodeTexWhiteNoise')
    tree.links.new(stock.outputs[0],lot.inputs[0])
    batch=scalar('ADD',.82,scalar('MULTIPLY',lot.outputs['Value'],.30))
    ratio=scalar('MULTIPLY',batch,joint.outputs[0])
    relief=tree.nodes.new('ShaderNodeVectorMath')
    relief.operation='SCALE'
    tree.links.new(tint.outputs[0],relief.inputs[0])
    tree.links.new(ratio,relief.inputs['Scale'])
    switch=tree.nodes.new('ShaderNodeMixRGB')
    tree.links.new(axes.outputs[2],switch.inputs[0])
    tree.links.new(tint.outputs[0],switch.inputs[1])
    tree.links.new(relief.outputs[0],switch.inputs[2])
    tree.links.new(switch.outputs[0],bs.inputs['Base Color'])
    rough=scalar('ADD',scalar('MULTIPLY',grain.outputs['Fac'],.22),roughness-.11)
    rough=scalar('ADD',rough,scalar('MULTIPLY',oxidation.outputs['Color'],.09))
    tree.links.new(rough,bs.inputs['Roughness'])
    arrange(tree,next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL'))
    return mat


def grid_mesh(name, collection, xyz, grid, materials, assignments):
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(xyz.size//3)
    mesh.vertices.foreach_set('co',np.ascontiguousarray(xyz,dtype=np.float32).ravel())
    mesh.loops.add(grid.size)
    mesh.loops.foreach_set('vertex_index',np.ascontiguousarray(grid,dtype=np.int32).ravel())
    mesh.polygons.add(len(grid))
    mesh.polygons.foreach_set('loop_start',np.arange(0,grid.size,4,dtype=np.int32))
    for mat in materials:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',np.ascontiguousarray(assignments,dtype=np.int32).ravel())
    mesh.polygons.foreach_set('use_smooth',np.ones(len(grid),dtype=np.bool_))
    mesh.update(calc_edges=True)
    obj=bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    return obj


def build_hawser(assembly,points):
    mats = [
        steel_material('Weather-blackened steel',(.062,.073,.077),.73,.32),
        steel_material('Warm mill scale',(.084,.076,.062),.77,.24),
        steel_material('Rubbed shoulders',(.133,.151,.148),.58,.46),
        steel_material('Bed of a lock',(.031,.037,.039),.82,.19),
        steel_material('Replacement packing',(.107,.069,.043),.76,.27),
        steel_material('Dark splice shoes',(.064,.071,.073),.69,.32),
        steel_material('Strain-gauge register',(.218,.151,.076),.67,.30),
    ]
    tt=np.linspace(0,1,4097)
    line,_,_=curved_frame(points,tt)
    meter=np.r_[0.,1000*np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
    # Continuous physical distance is important here: a uniform turn per unit
    # of Bézier t would change the measured pitch along this loaded span.
    stations=np.interp([0,.52,.63,.75,.82,1],tt,meter)
    d=np.concatenate([np.linspace(lo,hi,int(np.ceil((hi-lo)/step)),endpoint=False)
                      for lo,hi,step in zip(stations,stations[1:],(5.0,2.8,1.1,2.8,5.0))]+[stations[-1:]])
    ctr,ex,ey=curved_frame(points,np.interp(d,meter,tt))
    # Twenty-eight shallow interlocked crowns. Four outer sections close over
    # each underlying packet, with one deeper lock marking their boundary.
    section=np.array([-.5,-.43,-.29,.09,.35,.44])
    lane=np.repeat(np.arange(28),len(section))
    side=np.tile(np.arange(len(section)),28)
    blade=tau*(lane+section[side])/28
    radius=RADIUS - np.array([.215,.088,.023,0,.024,.071])[side]
    radius[(lane%4==0)&(side==0)]-=.175
    radius[(lane%4==3)&(side==5)]-=.056
    a=tau*d[:,None]/PITCH + blade
    polar = ex[:,None,:]*np.cos(a)[:,:,None] + ey[:,None,:]*np.sin(a)[:,:,None]
    xyz=ctr[:,None,:]+polar*radius[None,:,None]/1000
    width=len(lane)
    grid=np.arange(len(d)*width,dtype=np.int32).reshape(-1,width)
    next_angle=np.roll(grid,-1,axis=1)
    quads=np.stack((grid[:-1],next_angle[:-1],next_angle[1:],grid[1:]),axis=2).reshape(-1,4)
    finishes=np.array([0,0,1,0,1,0,0,1,0,0,1,0,0,0,0,1,0,0,1,0,0,1,0,0,0,0,0,1])
    face=np.tile(finishes[lane],(len(d)-1,1))
    # Staggered field repairs make the passing surface individually traceable.
    # Their scarf joints extend across adjoining drawn strips like lap splices.
    rng=np.random.default_rng(67105)
    for start in np.arange(18.,meter[-1],56.):
        n=rng.integers(2,7)
        first=rng.integers(0,28)
        width_km=rng.uniform(8,26)
        shade=rng.choice((0,1,2,4),p=(.15,.28,.43,.14))
        for j in range(n):
            i=(first+j)%28
            lo=start+j*1.65
            begin,end=np.searchsorted(d[:-1],(lo,lo+width_km))
            face[begin:end,lane==i]=shade
            if end>begin:
                face[begin,lane==i]=3
    face[:,(side==0)&(lane%4==0)]=3
    for j in range(0,28,3):
        shoulder=(lane==j)&(side==1)
        rubbed=np.sin(d[:-1]/14+j) + .74*np.sin(d[:-1]/24.7-j*.69) > .36
        face[np.ix_(rubbed,shoulder)]=2
    shell=grid_mesh('H01 | Twenty-eight locked armour strips in seven packets',assembly,xyz,quads,mats,face)
    mill=np.empty_like(xyz,dtype=np.float32)
    mill[:,:,0]=2.35*radius*np.cos(blade)
    mill[:,:,1]=2.35*radius*np.sin(blade)
    mill[:,:,2]=.13*d[:,None]
    attr=shell.data.attributes.new('Mill coordinates','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',mill.ravel())
    period=18.4+10.5*(.5+.5*np.sin(lane*9.37+1.17))
    scarf=np.empty_like(mill)
    scarf[:,:,0]=d[:,None]/period + lane*.736 + .145*section[side] + .095*np.sin(d[:,None]/76.+lane*.32)
    scarf[:,:,1]=lane
    scarf[:,:,2]=1.
    attr=shell.data.attributes.new('Traction land schedules','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',scarf.ravel())
    build_registers(assembly,points,meter,tt,mats)
    build_field_splices(assembly,points,meter,tt,mats)
    assembly['Length (km)']=float(meter[-1])
    assembly['Diameter over crowns (km)']=2*RADIUS
    assembly['Lay length (km)']=PITCH
    assembly['Manufacture']='Seven packets, four locked crown steels per packet. Survey shoes sit flush with running stock.'


def build_field_splices(assembly,points,meter,tt,mats):
    # Flush scarf splices in individual packets. They travel under the rolls,
    # so even the lock strap is less than 50 m above the 8.48 km running radius.
    verts=[];faces=[];indices=[]
    courses=[(7314.0,27,5),(7390.0,10,7),(7468.0,18,4)]
    for start,lane0,count in courses:
        for j in range(count):
            length=11.1 + (j*19%7)*.52
            root=start+j*1.36
            bands=np.array([0,.75,1.08,2.3,length*.57,length-.88,length-.59,length])
            along=np.concatenate([np.linspace(a,b,int(np.ceil(b-a)),endpoint=False)
                                  for a,b in zip(bands,bands[1:])]+[bands[-1:]])
            distances=root+along
            ctr,ex,ey=curved_frame(points,np.interp(distances,meter,tt))
            phases=tau*(distances/PITCH + (lane0+j)/28)
            edges=np.linspace(-.465,.465,7)
            taper=np.interp(along,bands,[.72,.99,1,1,1,1,.97,.71])
            theta=phases[:,None]+tau/28*taper[:,None]*edges
            unit=ex[:,None,:]*np.cos(theta)[:,:,None]+ey[:,None,:]*np.sin(theta)[:,:,None]
            crown=RADIUS+np.interp(along,bands,[.014,.036,.047,.045,.045,.045,.032,.014])
            xyz=ctr[:,None,:]+unit*crown[:,None,None]/1000
            base=len(verts);verts.extend(xyz.reshape(-1,3))
            for row in range(len(along)-1):
                band=np.searchsorted(bands,along[row]+.00001)-1
                for k in range(len(edges)-1):
                    q=base+row*len(edges)+k
                    faces.append((q,q+1,q+8,q+7))
                    mat=1 if j%3 else 5
                    if band in (0,5):mat=2
                    if band==1 and (j%3==1 or j==count-1):mat=6
                    if band==2 and k in (1,2):mat=4
                    if band==4 and k in (2,3) and j%4==2:mat=2
                    indices.append(mat)
    return grid_mesh('H01 | Staggered scarf splices in the Atlantic traction reach',assembly,
                     np.array(verts),np.array(faces),mats,indices)


def build_registers(assembly,points,meter,tt,mats):
    # Near-flush, individually replaceable shells at cable splices. Narrow
    # witness bars and a wider backing shoe have an irregular station spacing.
    rng=np.random.default_rng(5488)
    chainage=34.
    verts=[];faces=[];indices=[]
    while chainage < meter[-1]-8:
        main_width=rng.uniform(2.2,3.65)
        blanks=int(rng.integers(0,14))
        datum=rng.uniform(0,tau)
        widths=[(0.,main_width)]
        if rng.random()<.48:
            widths.append((main_width+2.0,.90))
        for off,w in widths:
            distances=chainage+off+np.array([0,.10,.18,.84,.92,1])*w
            ctr,ex,ey=curved_frame(points,np.interp(distances,meter,tt))
            for j in range(14):
                theta=np.linspace(datum+tau*(j+.032)/14,datum+tau*(j+.97)/14,7)
                unit=ex[:,None,:]*np.cos(theta)[None,:,None]+ey[:,None,:]*np.sin(theta)[None,:,None]
                r=RADIUS+np.array([-.38,.035,.048,.048,.035,-.34])
                xyz=ctr[:,None,:]+unit*r[:,None,None]/1000
                base=len(verts);verts.extend(xyz.reshape(-1,3))
                for row in range(5):
                    for k in range(6):
                        q=base+row*7+k
                        faces.append((q,q+1,q+8,q+7))
                        if row in (1,3):
                            mat=2
                        elif row==2:
                            mat=6 if j==blanks else (4 if j==(blanks+1)%14 else 5)
                        else:
                            mat=3
                        indices.append(mat)
        chainage+=rng.uniform(81,151)
    return grid_mesh('H01 | Flush splice shoes and chainage registers',assembly,np.array(verts),
                     np.array(faces),mats,indices)


def widen_casting(obj,limit_to_axle_ends=False):
    mesh=obj.data
    co=np.empty((len(mesh.vertices),3),dtype=np.float32)
    mesh.vertices.foreach_get('co',co.ravel())
    y=co[:,1]
    # The split halves still mate at their centre. Outside the central cross
    # ties the bearing cheeks translate as rigid parts by the new gauge.
    u=np.clip(np.abs(y)/6.5,0,1)
    delta=SHIFT*np.sign(y)*u**2*(3.-2*u)
    if limit_to_axle_ends:
        delta*=((co[:,0]<25.2)&(np.abs(np.abs(co[:,2])-50)<13))
    co[:,1]+=delta
    mesh.vertices.foreach_set('co',co.ravel())
    mesh.update()


def traction(shot, master):
    src=next(c for c in master.children if c.name.startswith('Pelagic / traction castings'))
    local=src.copy()
    local.name='Film 04 | Atlantic wide-gauge traction crossheads'
    master.children.unlink(src);master.children.link(local)
    body=next(o for o in local.objects if 'Crowned sheaves' in o.name)
    mats=list(body.data.materials)
    local.objects.unlink(body)
    for orig in list(local.objects):
        if 'service padeyes' in orig.name:
            continue
        copy=orig.copy();copy.data=orig.data.copy()
        copy.name='Film 04 | '+orig.name.split('|')[-1].strip()
        local.objects.unlink(orig);local.objects.link(copy)
        widen_casting(copy,'Access fasteners' in copy.name)
    pistons=Works(mats)
    for station in (-50.,50.):
        for side in (-1,1):
            actuators(pistons,station,side)
    widen_casting(pistons.finish('H01 | Widened traction actuators',local))
    rim=Works(mats)
    wheel(rim,0.,0.)
    # One painted wear witness on each cheek breaks the ninefold bolt symmetry.
    for sign,x in ((1,6.35),(-1,-5.54)):
        for a,b,mat in ((.24,.65,8),(.74,.87,5)):
            edge=x+sign*.369
            base=rim.vertices((edge,r*cos(th),r*sin(th)) for r in (3.77,4.02)
                              for th in np.linspace(a,b,7))
            for j in range(6):
                ix=base+j
                rim.face((ix,ix+7,ix+8,ix+1) if sign==1 else (ix,ix+1,ix+8,ix+7),mat)
    first=rim.finish('H01 | Traction sheave 1',local)
    speed=shot['freight_km_per_frame']
    for idx,(station,side,dz) in enumerate((z,s,d) for z in (-50,50) for s in (-1,1) for d in (-5.2,5.2)):
        obj=first if idx==0 else bpy.data.objects.new('H01 | Traction sheave '+str(idx+1),first.data)
        if idx:
            local.objects.link(obj)
        obj.location=(0,side*AXLE,station+dz)
        obj.rotation_mode='XYZ'
        driver=obj.driver_add('rotation_euler',0).driver
        # Film local frame, rolling contact on the centre of the existing 5.08 km groove.
        driver.expression=f'{idx*.72:.6f} + (frame-1)*({side*speed/5.08:.12f})'
    local['Axle offset from line (km)']=AXLE
    local['Roller groove radius (km)']=5.08


def install(shot):
    if ASSEMBLY in shot.collection.children:
        return shot.collection.children[ASSEMBLY]
    hero=shot.objects[HERO]
    master=hero.instance_collection
    if not master.name.startswith('Film 04 | Pelagic shipyard fit'):
        raise ValueError('Install the shot-local freight yard fit before widening its traction gear.')
    harvest=shot.collection.children['Film 04 | Atlantic mining']
    original=next(c for c in harvest.children if c.name.startswith('03.1 | Loaded cable spans'))
    private=original.copy();private.name='Film 04 | Atlantic cable spans'
    harvest.children.unlink(original);harvest.children.link(private)
    private.objects.unlink(private.objects['H01 / spiral-wound steel armour'])
    assembly=bpy.data.collections.new(ASSEMBLY)
    shot.collection.children.link(assembly)
    points=np.array([list(hero[k]) for k in ('path_start','path_handle_1','path_handle_2','path_end')])
    build_hawser(assembly,points)
    traction(shot,master)
    hero['Radius of main cable (BU)']=RADIUS/1000
    return assembly
