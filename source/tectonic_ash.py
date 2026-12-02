"""Cold extrusive lithology, low-level ash and cloud displacement around the rifts."""
from pathlib import Path
from math import pi
import bpy
import numpy as np
import earth
import decline

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'textures'/'Tectonics'
LAYER='EARTH | Eruptive provinces · extrusive rock and airborne ash'
REGIONS={'africa':(-10,57,-20,45),'andes':(-83,-47,-37,9)}
RADIUS=6.371
node=earth._node
wire=earth._input
math=earth._math
mix=decline.mix
label=decline.labelled


def image_node(mat,filename,title,xy):
    n=node(mat,'ShaderNodeTexImage',title,xy)
    image=bpy.data.images.load(str(ASSETS/filename),check_existing=True)
    image.colorspace_settings.name='Non-Color'
    if not image.packed_file:
        image.pack()
    n.image=image
    n.extension='CLIP'
    n.width=230
    return n


def geographic(mat,region,title,uv,xy):
    x,y=xy
    west,east,south,north=REGIONS[region]
    m=node(mat,'ShaderNodeMapping',title,(x,y))
    m.inputs['Scale'].default_value=(360/(east-west),180/(north-south),1)
    m.inputs['Location'].default_value=(-(west+180)/(east-west),-(south+90)/(north-south),0)
    wire(mat,uv,m.inputs['Vector'])
    return m.outputs[0]


def surface():
    mat=bpy.data.materials['Earth | Continental crust, ocean and surviving settlements']
    previous_nodes=set(mat.node_tree.nodes)
    bsdf=label(mat,'Airless surface response')
    base=bsdf.inputs['Base Color'].links[0].from_socket
    rough=bsdf.inputs['Roughness'].links[0].from_socket
    previous_normal=bsdf.inputs['Normal'].links[0].from_socket if bsdf.inputs['Normal'].is_linked else None
    uv=label(mat,'Geographic UV').outputs['UV']
    maps=[]
    for j,region in enumerate(REGIONS):
        y=-4350-j*380
        coords=geographic(mat,region,region.title()+' | Eruptive survey',uv,(-2200,y))
        tex=image_node(mat,region+'-facies.png','Landsat basalt, crust age, ashfall',(-1920,y))
        wire(mat,coords,tex.inputs['Vector'])
        maps.append(tex.outputs[0])
    atlas=mix(mat,1,*maps,'African and South American eruptive rocks',(-1620,-4450),'ADD')
    chan=node(mat,'ShaderNodeSeparateColor','Basalt coverage / field reflectance / ground ash',(-1400,-4450))
    wire(mat,atlas,chan.inputs[0])
    rock,tone,fall=chan.outputs[:3]
    shelf=label(mat,'Exposed salt-crust and ferric shoals').inputs[0].links[0].from_socket
    sea=label(mat,'Fine coastline').outputs[0]
    wet=math(mat,'SUBTRACT',1,shelf,'Seabed still submerged',(-1660,-4900))
    wet=math(mat,'MULTIPLY',wet,sea,'Surviving ocean',(-1450,-4900))
    dry=math(mat,'SUBTRACT',1,wet,'Emergent and inland crust',(-1230,-4920))
    basins=label(mat,'Marine incursion, basalt and scarp shoulders').outputs[0]
    pooled=math(mat,'MULTIPLY',basins,.74,'Rainwater and intruded brine',(-1180,-5140))
    dry=math(mat,'SUBTRACT',dry,pooled,'Drainage on the new basalt',(-980,-4920))
    dry.node.use_clamp=True
    rock_cover=math(mat,'MULTIPLY',rock,dry,'Subaerial lava-field extent',(-750,-4440))
    ash_cover=math(mat,'MULTIPLY',fall,dry,'Fine ash accumulates on dry ground',(-750,-4720))
    ash_cover=math(mat,'MULTIPLY',ash_cover,.60,'Mineral dust on country rock',(-540,-4720))
    substrate=node(mat,'ShaderNodeRGBToBW','Existing terrain return',(-770,-5100))
    wire(mat,base,substrate.inputs['Color'])
    dust=mix(mat,.68,(.060,.067,.073,1),substrate.outputs[0],'Grey ground ash with protruding sediment',(-530,-5070))
    dust=mix(mat,1,dust,(.62,.64,.63,1),'Dry tephra reflectance',(-315,-5090),'MULTIPLY')
    coated=mix(mat,ash_cover,base,dust,'Wind-deposited silicate ash',(-80,-4740))
    facies=mix(mat,tone,(.013,.021,.026,1),(.119,.106,.080,1),'Vitreous fronts, rubbly basalt and kipuka',(-520,-4290))
    natural=mix(mat,rock_cover,coated,facies,'Cold portions of the extrusive fields',(165,-4540))
    wire(mat,natural,bsdf.inputs['Base Color'])
    facies_rough=mix(mat,tone,(.43,.43,.43,1),(.90,.90,.90,1),'Glassy ropes and fragmented crust',(-260,-4270))
    surface_rough=mix(mat,rock_cover,rough,facies_rough,'Field roughness',(165,-4310))
    wire(mat,surface_rough,bsdf.inputs['Roughness'])
    bump=node(mat,'ShaderNodeBump','Pressure ridges and overlapping lobes',(160,-5010))
    bump.inputs['Distance'].default_value=.00033
    bump.inputs['Strength'].default_value=.33
    relief=math(mat,'MULTIPLY',tone,rock_cover,'Measured field texture',(-75,-5060))
    wire(mat,relief,bump.inputs['Height'])
    if previous_normal:
        wire(mat,previous_normal,bump.inputs['Normal'])
    wire(mat,bump.outputs[0],bsdf.inputs['Normal'])
    frame=mat.node_tree.nodes.new('NodeFrame')
    frame.label='Northern Africa & Andes  |  Cold extrusive rock, flow fronts and accumulated ash'
    frame.use_custom_color=True
    frame.color=(.125,.19,.215)
    for n in set(mat.node_tree.nodes)-previous_nodes-{frame}:
        n.parent=frame


def open_weather():
    mat=bpy.data.materials['Earth | Tropospheric weather systems']
    original=label(mat,'Patchy cloud deck').inputs[0]
    prior=original.links[0].from_socket
    uv=node(mat,'ShaderNodeTexCoord','Geographic position of heated slopes',(-1260,-1050))
    coords=geographic(mat,'africa','Lee of the Ethiopian plateau',uv.outputs['UV'],(-1020,-1050))
    tex=image_node(mat,'africa-cloud-breaks.png','Dry-air intrusion · Afar to Kenya',(-800,-1050))
    wire(mat,coords,tex.inputs['Vector'])
    factor=math(mat,'SUBTRACT',1,tex.outputs[0],'Intermittent surviving water-cloud cover',(-505,-1050))
    dry=math(mat,'MULTIPLY',prior,factor,'Entrained dry air above the hot rift',(-290,-1050))
    wire(mat,dry,original)


def ash_material(region,band,sun):
    high=band==1
    shade=(.103,.111,.115,1) if high else (.030,.036,.040,1)
    silver=(.341,.339,.306,1) if high else (.154,.145,.121,1)
    title=('Suspended fine ash' if high else 'Ground-hugging mineral haze')+' | '+region.title()
    mat=earth._material(title,shade[:3])
    tex=image_node(mat,region+'-ash.png','Lower ash / upper ash / vent illumination',(-880,130))
    split=node(mat,'ShaderNodeSeparateColor','Two wind regimes and scattered light',(-585,150))
    wire(mat,tex.outputs[0],split.inputs[0])
    density=split.outputs[band]
    color=mix(mat,density,silver,shade,'Deep ash optical absorption',(-330,185))
    diff=node(mat,'ShaderNodeBsdfDiffuse','Side-lit silicate particles',(-50,220))
    wire(mat,color,diff.inputs['Color'])
    diff.inputs['Roughness'].default_value=.92
    trans=node(mat,'ShaderNodeBsdfTranslucent','Forward scatter',(-45,45))
    wire(mat,color,trans.inputs['Color'])
    phase=node(mat,'ShaderNodeMixShader','Fine-particle phase function',(165,210))
    wire(mat,.24 if high else .12,phase.inputs[0])
    wire(mat,diff.outputs[0],phase.inputs[1]);wire(mat,trans.outputs[0],phase.inputs[2])
    geometry=node(mat,'ShaderNodeNewGeometry','Local solar elevation',(-880,-390))
    solar=earth._solar_normal(mat,geometry.outputs['Normal'],sun,(-640,-390))
    dark=math(mat,'MULTIPLY',solar,-1,'Solar depression',(-430,-390))
    night=earth._ramp(mat,dark,[(0,0),(.16,.56),(.48,1)],'Night-side scattered earthlight',(-212,-390))
    local=math(mat,'MULTIPLY',night,split.outputs[2],'Ash immediately over a vent',(60,-390))
    local=math(mat,'MULTIPLY',local,.057 if high else .22,'Reflected thermal illumination',(289,-390))
    bounce=node(mat,'ShaderNodeEmission','Vent light beneath suspended grains',(505,-250))
    bounce.inputs['Color'].default_value=(.82,.073,.016,1)
    wire(mat,local,bounce.inputs['Strength'])
    scatter=node(mat,'ShaderNodeAddShader','Lit smoke',(745,190))
    wire(mat,phase.outputs[0],scatter.inputs[0]);wire(mat,bounce.outputs[0],scatter.inputs[1])
    optical=math(mat,'MULTIPLY',density,.88 if high else .77,'Ash optical coverage',(508,-12))
    clear=node(mat,'ShaderNodeBsdfTransparent','Clear atmosphere',(730,-65))
    overlay=node(mat,'ShaderNodeMixShader','Localized ash veil',(980,180))
    wire(mat,optical,overlay.inputs[0]);wire(mat,clear.outputs[0],overlay.inputs[1]);wire(mat,scatter.outputs[0],overlay.inputs[2])
    out=node(mat,'ShaderNodeOutputMaterial','Airborne mineral layer',(1200,180))
    wire(mat,overlay.outputs[0],out.inputs['Surface'])
    return mat


def air_geometry(region,collection,rig,sun):
    with np.load(ASSETS/f'{region}-cloud-geometry.npz') as asset:
        fields=np.asarray(asset['height'],dtype='float32')/255
    west,east,south,north=REGIONS[region]
    h,w,_=fields.shape
    fields=fields[::-1]
    for band in (0,1):
        density=fields[:,:,band]
        # Expand the support of the transparent mesh a few cells beyond all ash.
        visible=density>.007
        support=np.pad(visible,2)
        expanded=np.logical_or.reduce([support[y:y+h,x:x+w] for y in range(5) for x in range(5)])
        rows,cols=np.where(expanded[:-1,:-1])
        first=rows*w+cols
        quads=np.stack((first,first+1,first+w+1,first+w),axis=1)
        indices,local=np.unique(quads,return_inverse=True)
        ii,jj=np.unravel_index(indices,(h,w))
        u=(jj+.5)/w;v=(ii+.5)/h
        lon=(west+(east-west)*u)*pi/180;lat=(south+(north-south)*v)*pi/180
        altitude=(.0049+.0079*density[ii,jj]) if band else (.00165+.00245*density[ii,jj])
        r=RADIUS+altitude
        xyz=np.stack((r*np.cos(lat)*np.cos(lon),r*np.cos(lat)*np.sin(lon),r*np.sin(lat)),axis=1)
        name=('Sheared ash skirts' if band else 'Low volcanic haze')+' | '+region.title()
        mesh=bpy.data.meshes.new(name+' | Height field')
        faces=local.reshape(-1,4)
        mesh.from_pydata(xyz.tolist(),[],faces.tolist())
        mesh.update();mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
        uv=mesh.uv_layers.new(name='Wind field')
        uv.data.foreach_set('uv',np.stack((u,v),axis=1)[faces].reshape(-1))
        ob=bpy.data.objects.new(name,mesh);collection.objects.link(ob);ob.parent=rig
        mesh.materials.append(ash_material(region,band,sun))
        ob['vertical_range_km']=f'{altitude.min()*1000:.2f} to {altitude.max()*1000:.2f}'


def install(scene):
    ground=scene.objects['Earth | Ocean and continents']
    # Through both sides of the weather decks, a low ray may cross over twelve
    # transparent surfaces. A terminated Cycles shadow ray otherwise leaves a black
    # polygon at the edge of the sparse ash mesh.
    for linked in bpy.data.scenes:
        if linked.objects.get(ground.name)==ground:
            linked.cycles.transparent_max_bounces=max(linked.cycles.transparent_max_bounces,40)
    existing=bpy.data.collections.get(LAYER)
    if existing:
        return existing
    coll=bpy.data.collections.new(LAYER)
    ground.users_collection[0].children.link(coll)
    surface()
    open_weather()
    mat=ground.data.materials[0]
    sun=label(mat,'Solar inclination in world space').inputs[1].default_value[:]
    for region in REGIONS:
        air_geometry(region,coll,ground.parent,sun)
    note=bpy.data.texts.new('Earth | Eruptive lithology and wind shear')
    note.write(Path(__file__).with_name('tectonic-ash-credits.md').read_text(encoding='utf8'))
    coll['site_coordinates']='Registered to fault_geography.FAULTS'
    return coll
