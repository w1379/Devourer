"""The southern approach, before the lift cables deploy. Unit = 1,000 km.

The aft half of the shared hull is local +Z. An actual 180-degree rotation
turns that face south in this plate, so the engine accelerates the ring north.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

import cinematography as cine
import ring


Z_RING = -8.5
ROLL_RING = 18.0
SCENE = '03  |  South Polar Ingress'
PHOTOGRAPH = '07  |  South Polar Ingress'
# Reproduces the commissioning plate. Camera roll turns the view off equatorial level.
COMPOSITION = ((-80,1,1),(0,0,-5.5),-14,51.8)
ALTERNATE = ((-29,-20,-36),(-8,2,-3),24,32)
RASTER = (4096,2304)


def group(name, parent):
    c=bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def new_node(tree,kind,name,x,y):
    n=tree.nodes.new(kind);n.label=name;n.location=(x,y)
    return n


def scalar(tree,op,a,b=None,label=''):
    n=tree.nodes.new('ShaderNodeMath');n.operation=op;n.label=label
    for target,val in zip(n.inputs,(a,b)):
        if val is None: continue
        if hasattr(val,'is_output'):tree.links.new(val,target)
        else:target.default_value=val
    return n.outputs[0]


def falloff(tree,value,stops,label):
    n=tree.nodes.new('ShaderNodeValToRGB');n.label=label
    row=n.color_ramp;row.interpolation='EASE'
    for i,(position,color) in enumerate(stops):
        if i==0:e=row.elements[0]
        elif i==1:e=row.elements[-1]
        else:e=row.elements.new(position)
        e.position=position
        e.color=(*((color,)*3 if isinstance(color,(int,float)) else color),1)
    tree.links.new(value,n.inputs[0]);return n.outputs[0]


def mesh(name,collection,vertices,faces,materials,indices=None,parent=None):
    me=bpy.data.meshes.new(name);me.from_pydata(vertices,[],faces)
    for m in materials:me.materials.append(m)
    if indices is not None:me.polygons.foreach_set('material_index',indices)
    me.update();o=bpy.data.objects.new(name,me);collection.objects.link(o)
    if parent:o.parent=parent
    return o


def arrange(tree,out):
    levels={}
    def walk(node,level):
        if levels.get(node,-1)>=level:return
        levels[node]=level
        for socket in node.inputs:
            for link in socket.links:walk(link.from_node,level+1)
    walk(out,0)
    occupied={}
    for node,level in levels.items():
        lane=occupied.get(level,0);occupied[level]=lane+1
        node.location=(600-level*225,350-lane*255)


def incandescent(name,color,strength):
    material=bpy.data.materials.new(name);material.use_nodes=True
    tree=material.node_tree; tree.nodes.clear()
    n=new_node(tree,'ShaderNodeEmission','Spectral emission',0,0)
    n.inputs[0].default_value=(*color,1);n.inputs[1].default_value=strength
    out=new_node(tree,'ShaderNodeOutputMaterial','Face of the radiator',240,0)
    tree.links.new(n.outputs[0],out.inputs['Surface'])
    material.diffuse_color=(*color,1);return material


def polar_tide(original):
    """Contract the Antarctic shoreline along its actual geography.

    The sampled distance is measured inland from open water. Longitude steps
    are latitude-corrected so the flood front does not collapse at the pole.
    """
    image=next(i for i in bpy.data.images if i.name.startswith('ocean-mask.png'))
    w,h=image.size
    src=np.empty(w*h*4,np.float32);image.pixels.foreach_get(src)
    # A 2048 x 1024 tide chart resolves features at the optical scale of this shot.
    source=src.reshape(h,w,4)[::h//1024,::w//2048,0]>.5
    sh,sw=source.shape; arctic_rows=220; water=source[:arctic_rows].copy()
    distance=np.zeros_like(water,dtype=np.float32)
    lat=(np.arange(arctic_rows)+.5)*180/sh-90
    steps=np.minimum(18,np.rint(1/np.maximum(.055,np.cos(np.deg2rad(lat))))).astype(int)
    positions=np.arange(sw)[None,:]
    left=(positions-steps[:,None])%sw;right=(positions+steps[:,None])%sw
    rows=np.arange(arctic_rows)[:,None]
    for i in range(1,37):
        expanded=water|water[rows,left]|water[rows,right]
        expanded[:-1]|=water[1:];expanded[1:]|=water[:-1]
        fresh=np.logical_and(expanded,~water)
        distance[fresh]=i;water=expanded
    lon=(positions+.5)*math.tau/sw
    reach=15.4+6*np.sin(3*lon+1.7)+4.3*np.cos(5*lon-.3)
    coast=np.clip((reach-distance)/2+.4,0,1)
    coast[(distance==0)|(lat[:,None]>-61)]=0
    mapdata=np.zeros((sh,sw,4),dtype=np.float32)
    mapdata[:arctic_rows,:,:3]=coast[:,:,None];mapdata[:,:,3]=1
    chart=bpy.data.images.new('Southern tidal incursion / Antarctic coast',width=sw,height=sh,alpha=False)
    chart.colorspace_settings.name='Non-Color';chart.pixels.foreach_set(mapdata.ravel());chart.pack()
    mat=original.copy();mat.name='Earth / south polar flooding at ingress'
    tree=mat.node_tree
    coast_node=new_node(tree,'ShaderNodeTexImage','Displaced southern shoreline',-800,1020);coast_node.image=chart
    mix=next(n for n in tree.nodes if n.label=='Brackish floodwater over the continental plains')
    wet=next(n for n in tree.nodes if n.label=='Extent of tidal water')
    tree.links.new(coast_node.outputs['Color'],mix.inputs[0]);tree.links.new(coast_node.outputs['Color'],wet.inputs[1])
    mix.inputs[2].default_value=(.013,.042,.067,1)
    return mat


def earth_for_ingress(photo,sc):
    original=next(c for c in photo.collection.children if c.name.startswith('EARTH |'))
    c=group('Ingress / Antarctic Earth and weather',sc.collection)
    controls=next(o for o in original.objects if o.name.startswith('Earth | Geographic orientation'))
    rig=controls.copy();rig.name='Ingress / geographic orientation';c.objects.link(rig)
    rig['epoch']='South polar insertion; the equatorial redistribution is still to come.'
    meshes={}
    for o in original.objects:
        if o.type!='MESH' or not o.name.startswith('Earth |'): continue
        new=o.copy();new.name='Ingress / '+o.name.split('|')[-1].strip();c.objects.link(new)
        if o.data not in meshes:
            meshes[o.data]=o.data.copy();meshes[o.data].name='Ingress / original undeformed reference ellipsoid'
        new.data=meshes[o.data];new.parent=rig
        for slot,original_slot in zip(new.material_slots,o.material_slots):
            if not original_slot.material:continue
            slot.link='OBJECT'
            if o.name.startswith('Earth | Ocean and continents'):
                slot.material=polar_tide(original_slot.material)
                new.name='Ingress / contracting Antarctic shoreline'
            else:
                slot.material=original_slot.material.copy()
                slot.material.name='Ingress / '+original_slot.material.name.split('|')[-1].strip()


def plasma_material(radius,max_radius):
    mat=bpy.data.materials.new('Ingress / optically thin annular exhaust');mat.use_nodes=True
    tree=mat.node_tree;tree.nodes.clear();ln=tree.links.new
    def n(kind,label,x=0,y=0):return new_node(tree,kind,label,x,y)
    coords=n('ShaderNodeTexCoord','Normalized nozzle field',-1100,240)
    sep=n('ShaderNodeSeparateXYZ','Radius and downstream distance',-900,220);ln(coords.outputs['Generated'],sep.inputs[0])
    xy=n('ShaderNodeCombineXYZ','Project to transverse plane',-670,310)
    ln(sep.outputs[0],xy.inputs[0]);ln(sep.outputs[1],xy.inputs[1]);
    d=n('ShaderNodeVectorMath','Distance from thrust axis',-460,370);d.operation='DISTANCE'
    ln(xy.outputs[0],d.inputs[0]);d.inputs[1].default_value=(.5,.5,0)
    r=scalar(tree,'MULTIPLY',d.outputs['Value'],2*max_radius,'Kilometric radius')
    t=sep.outputs['Z']
    dr=scalar(tree,'SUBTRACT',r,radius)
    dr=scalar(tree,'SUBTRACT',dr,scalar(tree,'MULTIPLY',t,.14))
    w=scalar(tree,'ADD',.095,scalar(tree,'MULTIPLY',t,.68),'Divergence')
    profile=scalar(tree,'ABSOLUTE',scalar(tree,'DIVIDE',dr,w))
    radial=falloff(tree,profile,[(0,1),(.34,.86),(.72,.29),(1,0)],'Transverse optical thickness')
    governor=n('ShaderNodeTexNoise','Load shedding across drive districts');ln(xy.outputs[0],governor.inputs['Vector'])
    governor.inputs['Scale'].default_value=31;governor.inputs['Detail'].default_value=2.1
    throttle=falloff(tree,governor.outputs['Fac'],[(.21,.28),(.4,.53),(.57,.83),(.77,1)],'Axial plume length')
    decay=scalar(tree,'DIVIDE',t,throttle)
    downstream=falloff(tree,decay,[(0,.92),(.035,1),(.16,.70),(.38,.38),(.66,.13),(1,0)],'Ion recombination')
    # Rows of separate torches overlap downstream. Approximate their directional
    # spread in a local field rather than placing a solid emissive blue tube.
    ax=scalar(tree,'SUBTRACT',sep.outputs[0],.5);ay=scalar(tree,'SUBTRACT',sep.outputs[1],.5)
    az=scalar(tree,'ARCTAN2',ay,ax)
    cell=scalar(tree,'SINE',scalar(tree,'ADD',scalar(tree,'MULTIPLY',az,197),scalar(tree,'MULTIPLY',governor.outputs['Fac'],5.7)))
    cell=scalar(tree,'ADD',.85,scalar(tree,'MULTIPLY',cell,.15),'Independent thrust sectors')
    scale=n('ShaderNodeVectorMath','Elongated exhaust filaments');scale.operation='MULTIPLY'
    ln(coords.outputs['Generated'],scale.inputs[0]);scale.inputs[1].default_value=(230,230,3.2)
    noise=n('ShaderNodeTexNoise','Toroidal shear texture');ln(scale.outputs[0],noise.inputs['Vector'])
    noise.inputs['Scale'].default_value=1;noise.inputs['Detail'].default_value=3.2
    hetero=falloff(tree,noise.outputs['Fac'],[(.18,.10),(.44,.34),(.59,.86),(.79,1)],'Striation strength')
    field=scalar(tree,'MULTIPLY',scalar(tree,'MULTIPLY',radial,downstream),scalar(tree,'MULTIPLY',cell,hetero),'Transparent plasma')
    color=falloff(tree,decay,[(0,(.45,.68,1)),(.15,(.16,.40,.94)),(.55,(.052,.16,.72)),(1,(.041,.078,.47))],'Ion spectrum along the bell')
    vol=n('ShaderNodeVolumePrincipled','Luminous ions in vacuum',360,70)
    vol.inputs['Density'].default_value=0
    ln(color,vol.inputs['Emission Color']);ln(scalar(tree,'MULTIPLY',field,2.7,'Exhaust radiance'),vol.inputs['Emission Strength'])
    out=n('ShaderNodeOutputMaterial','Plume volume',650,60);ln(vol.outputs['Volume'],out.inputs['Volume'])
    arrange(tree,out)
    mat.diffuse_color=(.12,.5,1,1)
    return mat


def propellant(c,parent):
    emitter_pos,_=ring.world_frame(0,ring.STATION[10]-.17+.04,.205)
    radius=emitter_pos.x;z0=emitter_pos.z+.012;length=3.65
    wm=.91
    vertices=[];faces=[];n=400
    for k in range(n):
        a=k*math.tau/n;co,si=math.cos(a),math.sin(a)
        for rr,z in ((radius-.17,z0),(radius+.17,z0),(radius+wm,z0+length),(radius-wm,z0+length)):
            vertices.append((co*rr,si*rr,z))
    for k in range(n):
        l=(k+1)%n
        for j in range(4):
            v=(j+1)%4;faces.append((k*4+j,l*4+j,l*4+v,k*4+v))
    mat=plasma_material(radius,radius+wm)
    plume=mesh('Annular drive / resolved blue plasma sheet',c,vertices,faces,[mat],parent=parent)
    plume.display_type='WIRE';plume['Local thrust travel']='Gas streams toward the terrestrial south (-Z).'
    # Discrete white-hot ceramic throats remain visible through a shrouded line.
    cmat=[incandescent('Ingress / nozzle '+nm,col,p) for nm,col,p in (
        ('frosted throat',(.16,.52,1),2.9),('white-hot core',(.42,.79,1),4.1),('deep axial jet',(.058,.22,.83),1.65))]
    verts=[];polys=[];idx=[];rng=random.Random(194111)
    for k in range(197):
        phase=math.tau*k/197
        for j in range(rng.choice((2,3,3))):
            start=phase+.0006+j*.0086;end=start+rng.uniform(.005,.0082)
            r0=radius+rng.uniform(-.025,-.009);r1=r0+rng.uniform(.037,.077)
            zz=z0+rng.uniform(.009,.031)
            v=len(verts)
            verts.extend((rr*math.cos(a),rr*math.sin(a),zz) for a,rr in ((start,r0),(end,r0),(end,r1),(start,r1)))
            polys.append(tuple(range(v,v+4)));idx.append(rng.choices((0,1,2),(56,22,22))[0])
    mesh('Annular drive / segmented nozzle lips',c,verts,polys,cmat,idx,parent)


def fractures(c,parent,photo,graph):
    # Cast against the actual assembly; the visible stress lines inherit all
    # local relief of overlapping steel continents and sunken pressure plates.
    charcoal=bpy.data.materials.new('Ingress / heat-damaged fracture lips');charcoal.use_nodes=True
    bs=next(n for n in charcoal.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=(.017,.012,.012,1)
    bs.inputs['Roughness'].default_value=.87
    red=incandescent('Ingress / embers below the opened plates',(.69,.034,.0035),1.4)
    yellow=incandescent('Ingress / isolated refractory hot spots',(1,.19,.018),1.75)
    rng=random.Random(33004);verts=[];faces=[];ids=[]
    for az,u_len,s_mid,swing in ((107,5.52,6.83,2.63),(139,3.22,3.92,1.48),(284,4.2,7.92,1.90)):
        ustart=math.radians(az)*20-u_len/2
        off=0;prev=None
        for i in range(59):
            t=i/58;off=.63*off+rng.uniform(-.10,.10)
            u=ustart+t*u_len;s=s_mid+swing*(t-.5)+.27*math.sin(t*13)+off
            pt,norm=ring.world_frame(u,s,0)
            result=photo.ray_cast(graph,pt+norm*2.25,-norm,distance=3.5)
            if result[0]: pt=result[1]+result[2]*.016
            else:pt+=norm*.18
            wide=(.017+.077*math.sin(t*math.pi))*rng.uniform(.45,1.3)
            du,_=ring.world_frame(u,s+.1,0);cross=(du-ring.world_frame(u,s,0)[0]).normalized()
            if prev:
                p,axis,width=prev
                if (pt-p).length<.65:
                    for ratio,mat,nudge in ((1,0,0),(.24,1,.005),(.073,2,.011)):
                        if mat and rng.random()<(0.14 if mat==1 else .72):continue
                        start=len(verts)
                        verts.extend((p-axis*ratio*width+norm*nudge,p+axis*ratio*width+norm*nudge,pt+cross*ratio*wide+norm*nudge,pt-cross*ratio*wide+norm*nudge))
                        faces.append(tuple(range(start,start+4)));ids.append(mat)
            prev=(pt,cross,wide)
    mesh('Opened pressure shell / three stress fractures',c,verts,faces,[charcoal,red,yellow],ids,parent)


def departures(c,parent,photo,graph):
    """A handful of retreating vapor trails, a detail unique to this epoch."""
    mat=bpy.data.materials.new('Ingress / drifting escape vapor');mat.use_nodes=True
    t=mat.node_tree;t.nodes.clear();ln=t.links.new
    attr=new_node(t,'ShaderNodeAttribute','Expanding, dissipating vapor',-590,170);attr.attribute_name='Residual optical thickness'
    fade=new_node(t,'ShaderNodeLayerWeight','Thin diffuse plume',-600,-40)
    opacity=scalar(t,'MULTIPLY',attr.outputs['Fac'],fade.outputs['Facing'])
    shader=new_node(t,'ShaderNodeMixShader','Sunlit dust at low optical depth',0,100)
    ln(opacity,shader.inputs[0]);trans=new_node(t,'ShaderNodeBsdfTransparent','Through the wake',-230,-10)
    ln(trans.outputs[0],shader.inputs[1]);vap=new_node(t,'ShaderNodeBsdfPrincipled','Dispersing ice and vapor',-230,-200)
    vap.inputs['Base Color'].default_value=(.70,.74,.76,1);vap.inputs['Roughness'].default_value=.82
    vap.inputs['Emission Color'].default_value=(.65,.71,.78,1);vap.inputs['Emission Strength'].default_value=.4
    ln(vap.outputs[0],shader.inputs[2]);out=new_node(t,'ShaderNodeOutputMaterial','Vapor tracer',240,100);ln(shader.outputs[0],out.inputs['Surface']);arrange(t,out)
    verts=[];faces=[];depth=[];tips=[];rng=random.Random(538)
    # Delta-v gives each ship a modest bend from normal departure to an escape heading.
    paths=((109,3.6,1.8),(111,4.2,.92),(115.5,4.9,2.6),(119.2,5.2,1.3),(142,5.8,2.3),(148,6.3,1.1),
           (183,24.2,1.65),(192,26.2,2.4),(205,23.1,.88),(245,24.1,1.9),(249.5,25.4,.82),(271,23.3,2.3))
    for az,s,L in paths:
        u=math.radians(az)*20;p,norm=ring.world_frame(u,s,0)
        probe=photo.ray_cast(graph,p+norm*2.25,-norm,distance=3.5)
        if probe[0]:p=probe[1]+norm*.023
        along=Vector((-math.sin(math.radians(az)),math.cos(math.radians(az)),0))
        drift=rng.uniform(-.35,.26)*along+Vector((0,0,rng.uniform(-.15,.13)))
        stretch=rng.uniform(.77,1.18);seg=36;corners=6;index=len(verts)
        last=None
        for k in range(seg+1):
            tt=k/seg
            center=p+norm*(L*tt)+drift*(L*tt*tt)+along*(.016*math.sin(tt*11.7)*tt)
            axis=(norm+2*drift*tt).normalized();x=along.cross(axis).normalized();y=axis.cross(x).normalized()
            width=(.002+.031*(1-tt)**1.6)*stretch
            alpha=(.055+.62*tt**1.25)*(.78+.22*math.sin(tt*48+az))
            for j in range(corners):
                an=math.tau*j/corners;verts.append(center+width*(x*math.cos(an)+y*math.sin(an)));depth.append(alpha)
            if k:
                for j in range(corners):
                    a=index+(k-1)*corners+j;b=index+(k-1)*corners+(j+1)%corners
                    faces.append((a,b,b+corners,a+corners))
            last=center
        tips.append(last)
    wake=mesh('Evacuation / twelve fine launch wakes',c,verts,faces,[mat],parent=parent)
    attribute=wake.data.attributes.new('Residual optical thickness','FLOAT','POINT');attribute.data.foreach_set('value',depth)
    wake.visible_shadow=False
    tiny=incandescent('Ingress / isolated drive flares',(.68,.80,.98),1.1)
    verts=[];faces=[]
    for tip in tips:
        d=rng.uniform(.004,.010);s=len(verts)
        verts.extend(tip+Vector(v)*d for v in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)))
        faces.extend(tuple(s+k for k in f) for f in ((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)))
    mesh('Evacuation / spacecraft',c,verts,faces,[tiny],parent=parent)


def install(photo_scene):
    """Install the independent photograph and return its Blender scene."""
    sc=bpy.data.scenes.get(SCENE)
    if sc: return sc
    sc=bpy.data.scenes.new(SCENE)
    sc.world=photo_scene.world
    source=next(c for c in photo_scene.collection.children if c.name.startswith('EMPIRE'))
    illumination=next(c for c in photo_scene.collection.children if 'Solar illumination' in c.name)
    sc.collection.children.link(illumination)
    earth_for_ingress(photo_scene,sc)
    c=group('Ingress / ring and aft propulsion',sc.collection)
    origin=bpy.data.objects.new('Ingress / southbound exhaust • ring advances north',None);c.objects.link(origin)
    origin.empty_display_type='ARROWS';origin.empty_display_size=1
    origin.instance_type='COLLECTION';origin.instance_collection=source
    origin.rotation_euler=(math.pi,0,math.radians(ROLL_RING));origin.location=(0,0,Z_RING)
    origin['Bore entrance']='Planet partly entered from South Pole; no terrestrial cable infrastructure at this epoch.'
    propellant(c,origin)
    prev=bpy.context.window.scene
    bpy.context.window.scene=photo_scene;photo_scene.view_layers[0].update()
    graph=bpy.context.evaluated_depsgraph_get()
    fractures(c,origin,photo_scene,graph)
    departures(c,origin,photo_scene,graph)
    bpy.context.window.scene=prev
    sc.render.engine='CYCLES';sc.cycles.device=photo_scene.cycles.device
    sc.cycles.samples=112;sc.cycles.use_denoising=True;sc.cycles.adaptive_threshold=.019
    sc.cycles.max_bounces=6;sc.cycles.transparent_max_bounces=12
    sc.view_settings.view_transform=photo_scene.view_settings.view_transform;sc.view_settings.look=photo_scene.view_settings.look
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1e6;sc.unit_settings.length_unit='KILOMETERS'
    sc.render.resolution_x,sc.render.resolution_y=RASTER;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_depth='16';sc.render.image_settings.color_mode='RGB'
    sc.render.filepath='//stills/07_South_Polar_Ingress.png'
    finish=photo_scene.compositing_node_group.copy();finish.name='Ingress / photographic halation';sc.compositing_node_group=finish
    for n in finish.nodes:
        if n.bl_idname=='CompositorNodeRLayers':n.scene=sc
    cams=group('Ingress / photograph',sc.collection)
    p,aim,roll,lens=COMPOSITION
    sc.camera=cine.camera(PHOTOGRAPH,cams,p,aim,roll,lens);sc.camera['raster']=list(RASTER)
    p,aim,roll,lens=ALTERNATE
    alternate=cine.camera('Ingress / reverse angle through the drive annulus',cams,p,aim,roll,lens)
    alternate['raster']=list(RASTER)
    sc['epoch']='Fourteen-hour polar insertion, before Earth stabilizes the wounded ring.'
    sc['ring_offset_km']=Z_RING*1000
    return sc
