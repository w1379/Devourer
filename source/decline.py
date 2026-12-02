"""Middle harvest. Install on a built scene through install(photo_scene)."""
from pathlib import Path
from math import cos, pi, radians, sin
from random import Random
import bpy
from mathutils import Vector
import earth
from decline_geography import BELTS

ASSETS = Path(__file__).resolve().parents[1] / 'textures' / 'Decline'
LAYER = 'EARTH | Middle harvest · sediments, tephra and geothermal fields'
SUN = (-48,-20,44)
RADIUS = 6.371
_node = earth._node
_input = earth._input
_math = earth._math
_ramp = earth._ramp


def texture(mat, name, label, xy, color=False, local=False):
    node = _node(mat, 'ShaderNodeTexImage', label, xy)
    node.width=225
    img = bpy.data.images.load(str(ASSETS/name),check_existing=True)
    img.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    if not img.packed_file:
        img.pack()
    node.image=img
    if local:
        node.extension='CLIP'
    return node


def mix(mat, fac, a, b, label, xy, mode='MIX'):
    n=_node(mat,'ShaderNodeMixRGB',label,xy)
    n.blend_type=mode
    _input(mat,fac,n.inputs[0]);_input(mat,a,n.inputs[1]);_input(mat,b,n.inputs[2])
    return n.outputs[0]


def labelled(mat, label):
    return next(n for n in mat.node_tree.nodes if n.label==label)


def regional_maps(mat, purpose, y, color=False, mapping=None, mask=None):
    if mapping is None:
        uv=_node(mat,'ShaderNodeTexCoord','Geographic coordinates',(-2100,y))
        transform=_node(mat,'ShaderNodeMapping','Regional atlas · 25–69° E, 16–55° N',(-1880,y))
        transform.inputs['Scale'].default_value=(360/44,180/39,1)
        transform.inputs['Location'].default_value=(-205/44,-106/39,0)
        _input(mat,uv.outputs['UV'],transform.inputs['Vector'])
        mapping=transform.outputs[0]
    if mask is None:
        # Smooth transitions around the edge of the locally detailed satellite swath.
        atlas=earth._tex(mat,'west-asia-shorelines.png',True,'Regional coverage',(-1620,y+240))
        atlas.node.extension='CLIP';_input(mat,mapping,atlas.node.inputs['Vector'])
        chan=_node(mat,'ShaderNodeSeparateColor','Atlas edge feather',(-1335,y+245))
        _input(mat,atlas,chan.inputs[0]);mask=chan.outputs[2]
    ext='jpg' if color else 'png'
    coarse=texture(mat,f'global-{purpose}.{ext}','Global · '+purpose,(-1600,y-30),color)
    local=texture(mat,f'regional-{purpose}.{ext}','Western Asia · '+purpose,(-1600,y-360),color,True)
    _input(mat,mapping,local.inputs['Vector'])
    return mix(mat,mask,coarse.outputs[0],local.outputs[0],'Regional detail · '+purpose,(-1270,y-80))


def surface():
    mat=bpy.data.materials['Earth | Continental crust, ocean and surviving settlements']
    bsdf=labelled(mat,'Airless surface response')
    existing=bsdf.inputs['Base Color'].links[0].from_socket
    existing_r=bsdf.inputs['Roughness'].links[0].from_socket
    current_night=bsdf.inputs['Emission Strength'].links[0].from_socket
    mapping=labelled(mat,'25–69° E · 16–55° N').outputs[0]
    region=labelled(mat,'Regional surface data').outputs[2]
    fields=regional_maps(mat,'ground',-870,False,mapping,region)
    bed=regional_maps(mat,'seabed',-1590,True,mapping,region)
    separate=_node(mat,'ShaderNodeSeparateColor','Exposed shelf / biomass collapse / fallout',(-1010,-900))
    _input(mat,fields,separate.inputs[0])
    shelf,dead,ash=separate.outputs[:3]
    luma=_node(mat,'ShaderNodeRGBToBW','Local terrain reflectance',(-720,-650))
    _input(mat,existing,luma.inputs[0])
    dead_color=mix(mat,1,luma.outputs[0],(.91,.60,.34,1),'Dry soil and dead vegetation',(-470,-720),'MULTIPLY')
    dead_factor=_math(mat,'MULTIPLY',dead,.95,'Vegetation collapse',(-720,-885))
    earth_color=mix(mat,dead_factor,existing,dead_color,'Desiccated continental surface',(-210,-670))
    sediment=mix(mat,shelf,earth_color,bed,'Exposed salt-crust and ferric shoals',(45,-700))
    sed_luma=_node(mat,'ShaderNodeRGBToBW','Deposit substrate luminance',(0,-1050))
    _input(mat,sediment,sed_luma.inputs[0])
    charcoal=mix(mat,1,sed_luma.outputs[0],(.15,.14,.145,1),'Tephra burial · charcoal basalt',(235,-997),'MULTIPLY')
    ash_factor=_math(mat,'MULTIPLY',ash,.92,'Fallout deposited downwind',(30,-1280))
    final=mix(mat,ash_factor,sediment,charcoal,'Geographic ash and silt accumulation',(515,-725))
    _input(mat,final,bsdf.inputs['Base Color'])
    rough=mix(mat,shelf,existing_r,(.79,.79,.79,1),'Dry shelf roughness',(540,-969))
    _input(mat,rough,bsdf.inputs['Roughness'])
    refuges=texture(mat,'night-refuges.png','Inland survivor enclaves · VIIRS mask',(20,-1660))
    surviving=_math(mat,'MULTIPLY',current_night,refuges.outputs[0],'Disconnected settlement grids',(305,-1640))
    remnant=_math(mat,'MULTIPLY',surviving,.48,'Residual electrical activity',(530,-1625))
    _input(mat,remnant,bsdf.inputs['Emission Strength'])
    # Mineral dust in the well-mixed marginal seas mutes the blue nearest the coast.
    labelled(mat,'Blue light returned by the water column').inputs[2].default_value=(.008,.037,.097,1)


def refine_sediments(photo_scene=None):
    """Land exposed by the first inundation and the later drawdown, in two data tiers."""
    mat=bpy.data.materials['Earth | Continental crust, ocean and surviving settlements']
    if any(node.label=='Nile–Sinai | Terrain survey' for node in mat.node_tree.nodes):
        return
    sediment=labelled(mat,'Exposed salt-crust and ferric shoals')
    coarse=sediment.inputs[2].links[0].from_socket
    atlas=labelled(mat,'25–69° E · 16–55° N')
    region=_node(mat,'ShaderNodeMapping','Nile–Sinai | Terrain survey',(-1520,-2600))
    region.inputs['Scale'].default_value=(44/13,39/13,1)
    region.inputs['Location'].default_value=(-1/13,-6/13,0)
    _input(mat,atlas.outputs[0],region.inputs['Vector'])
    albedo=texture(mat,'levant-sediment.jpg','Nile–Sinai | Levees, saline terraces, fan channels',(-1260,-2560),True,True)
    field=texture(mat,'levant-surface.png','Nile–Sinai | Roughness, levee relief, survey edge',(-1260,-2900),False,True)
    for node in (albedo,field):
        _input(mat,region.outputs[0],node.inputs['Vector'])
    channels=_node(mat,'ShaderNodeSeparateColor','Brine roughness / levee relief / coverage',(-970,-2870))
    _input(mat,field.outputs[0],channels.inputs[0])
    roughness,relief,coverage=channels.outputs[:3]
    # Historic floodplains outside the survey retain MODIS structure and granular iron beds.
    observed=_node(mat,'ShaderNodeRGBToBW','Former floodplain terrain reflectance',(-1240,-2110))
    _input(mat,labelled(mat,'Regional photomosaic').outputs[0],observed.inputs[0])
    roots=_math(mat,'SQRT',observed.outputs[0],0,'Satellite land return',(-1070,-2060))
    value=_math(mat,'MULTIPLY',roots,.70,'Old bank and floodplain contrast',(-860,-2070))
    value=_math(mat,'ADD',value,.77,'Mineral albedo floor',(-690,-2060))
    old_land=_math(mat,'SUBTRACT',1,labelled(mat,'Fine coastline').outputs[0],'Dry terrain before inundation',(-1045,-2375))
    value=mix(mat,old_land,(1,1,1,1),value,'Preserve marine muds',(-510,-2110))
    crust=_node(mat,'ShaderNodeTexNoise','Fine intertidal deposits',(-930,-3290))
    crust.inputs['Scale'].default_value=1450
    crust.inputs['Detail'].default_value=3.8
    crust.inputs['Roughness'].default_value=.67
    grain=_math(mat,'MULTIPLY',crust.outputs['Fac'],.26,'Grain amplitude',(-690,-3290))
    grain=_math(mat,'ADD',grain,.87,'Granular iron beds',(-510,-3290))
    value=_math(mat,'MULTIPLY',value,grain,'Historic terrain and grain',(-315,-2140))
    global_bed=mix(mat,1,coarse,value,'Global continental shelf and river sediment',(-90,-2120),'MULTIPLY')
    detailed=mix(mat,coverage,global_bed,albedo.outputs[0],'Delta sediments with field survey',(155,-2200))
    _input(mat,detailed,sediment.inputs[2])
    global_rough=_math(mat,'MULTIPLY',crust.outputs['Fac'],.29,'Intertidal roughness',(-493,-3480))
    global_rough=_math(mat,'ADD',global_rough,.60,'Dry and wet shelf mix',(-299,-3480))
    gloss=mix(mat,coverage,global_rough,roughness,'Capillary brine and salt-crust roughness',(130,-3000))
    _input(mat,gloss,labelled(mat,'Dry shelf roughness').inputs[2])
    height=mix(mat,coverage,crust.outputs['Fac'],relief,'Regional depositional relief',(130,-3280))
    exposed=sediment.inputs[0].links[0].from_socket
    height=mix(mat,exposed,(.5,.5,.5,1),height,'Depositional relief on exposed beds only',(385,-3280))
    bump=_node(mat,'ShaderNodeBump','Levees and salt terraces',(650,-3280))
    bump.inputs['Distance'].default_value=.00018
    bump.inputs['Strength'].default_value=.28
    _input(mat,height,bump.inputs['Height'])
    bsdf=labelled(mat,'Airless surface response')
    prior=bsdf.inputs['Normal'].links
    if prior:
        _input(mat,prior[0].from_socket,bump.inputs['Normal'])
    _input(mat,bump.outputs['Normal'],bsdf.inputs['Normal'])
    note=bpy.data.texts.get('Earth | Middle-harvest reconstruction')
    if note:
        note.clear()
        note.write(Path(__file__).with_name('decline-credits.md').read_text(encoding='utf-8-sig'))


def sky():
    mat=bpy.data.materials['Earth | Daylight atmospheric scattering']
    hue=labelled(mat,'Blue stratosphere into humid aerosol haze')
    hue.inputs[1].default_value=(.074,.27,.70,1)
    hue.inputs[2].default_value=(.245,.31,.37,1)
    emission=labelled(mat,'Short-wave scattered sunlight')
    original=emission.inputs['Strength'].links[0].from_socket
    thinner=_math(mat,'MULTIPLY',original,.78,'Partial atmospheric loss',(200,760))
    _input(mat,thinner,emission.inputs['Strength'])
    mat=bpy.data.materials['Earth | Tropospheric weather systems']
    coverage=labelled(mat,'Patchy cloud deck')
    original=coverage.inputs[0].links[0].from_socket
    dry=_math(mat,'MULTIPLY',original,.81,'Lower hydrological turnover',(0,-320))
    _input(mat,dry,coverage.inputs[0])
    labelled(mat,'Sunlit water droplets').inputs['Color'].default_value=(.85,.86,.87,1)
    for stem, tone in [('Persian Gulf',(.70,.63,.50,1)),('Red Sea',(.68,.62,.52,1)),
                        ('Caspian',(.76,.75,.70,1))]:
        storm=next(m for m in bpy.data.materials if m.name.startswith('Earth weather | '+stem))
        dye=labelled(storm,'Depth inside the cloud deck')
        dye.inputs[1].default_value=(.22,.20,.17,1)
        dye.inputs[2].default_value=tone


def airborne_layer(collection, ground, label, index, height, low_color, dense_color, max_opacity):
    mat=earth._material('Earth fallout | '+label,low_color[:3])
    maps=regional_maps(mat,'air',300)
    channels=_node(mat,'ShaderNodeSeparateColor','Silicate ash / fine mineral silt / high sulfate',(-970,250))
    _input(mat,maps,channels.inputs[0])
    density=channels.outputs[index]
    vol=mix(mat,density,low_color,dense_color,'Density-dependent aerosol colour',(-645,360))
    absorption=_math(mat,'MULTIPLY',density,max_opacity,'Vertical optical coverage',(-645,100))
    diff=_node(mat,'ShaderNodeBsdfDiffuse','Shortwave scatter',(-355,380))
    diff.inputs['Roughness'].default_value=1;_input(mat,vol,diff.inputs['Color'])
    trans=_node(mat,'ShaderNodeBsdfTranslucent','Forward-scattered sunlight',(-355,170));_input(mat,vol,trans.inputs['Color'])
    phase=_node(mat,'ShaderNodeMixShader','Diffuse phase function',(-85,360))
    _input(mat,.15,phase.inputs[0]);_input(mat,diff.outputs[0],phase.inputs[1]);_input(mat,trans.outputs[0],phase.inputs[2])
    clear=_node(mat,'ShaderNodeBsdfTransparent','Clear air',(-90,60))
    mixnode=_node(mat,'ShaderNodeMixShader','Aerosol extinction and scatter',(155,350))
    _input(mat,absorption,mixnode.inputs[0]);_input(mat,clear.outputs[0],mixnode.inputs[1]);_input(mat,phase.outputs[0],mixnode.inputs[2])
    output=_node(mat,'ShaderNodeOutputMaterial','Atmospheric layer',(420,350));_input(mat,mixnode.outputs[0],output.inputs[0])
    obj=bpy.data.objects.new(label,ground.data)
    collection.objects.link(obj);obj.parent=ground.parent
    obj.scale=((RADIUS+height)/RADIUS,)*3
    obj.material_slots[0].link='OBJECT';obj.material_slots[0].material=mat
    obj.display_type='WIRE'
    obj['mean_altitude_km']=height*1000
    return obj


def thermal_fields(collection, rig, sun):
    """Several short hot segments per active field. Units below are thousands of km."""
    mat=earth._material('Geothermal fields | Incandescent vent apertures',(.095,.028,.013))
    geo=_node(mat,'ShaderNodeNewGeometry','Surface normal',(-665,150))
    solar=earth._solar_normal(mat,geo.outputs['Normal'],sun,(-445,150))
    darkness=_math(mat,'MULTIPLY',solar,-1,'Below solar horizon',(-240,150))
    visibility=_ramp(mat,darkness,[(0,0),(.13,.42),(.45,1)],'Dark adaptation around the terminator',(-40,150))
    bsdf=_node(mat,'ShaderNodeBsdfPrincipled','Cooling basalt and incandescent breaks',(280,190))
    bsdf.inputs['Base Color'].default_value=(.036,.024,.021,1);bsdf.inputs['Roughness'].default_value=.94
    bsdf.inputs['Emission Color'].default_value=(1,.12,.012,1)
    emission=_math(mat,'MULTIPLY',visibility,3.6,'Subpixel thermal emission',(220,-95))
    _input(mat,emission,bsdf.inputs['Emission Strength'])
    out=_node(mat,'ShaderNodeOutputMaterial','Vent field',(620,190));_input(mat,bsdf.outputs[0],out.inputs[0])
    rng=Random(7306);vertices=[];faces=[]
    sources=[(row[1],row[2]) for row in BELTS if row[-1]=='ash']
    for x,y in sources:
        longitude,latitude=map(radians,(x,y))
        up=Vector((cos(latitude)*cos(longitude),cos(latitude)*sin(longitude),sin(latitude)))
        east=Vector((-sin(longitude),cos(longitude),0))
        north=up.cross(east)
        az=rng.uniform(-pi,pi);strike=east*cos(az)+north*sin(az);cross=up.cross(strike)
        for _ in range(rng.randint(11,35)):
            foot=up*RADIUS+strike*rng.gauss(0,.060)+cross*rng.gauss(0,.016)
            length=rng.uniform(.002,.022);width=rng.uniform(.00035,.0018)
            deform=rng.choice((-.26,.17,.09,.29))
            start=len(vertices)
            for j in range(5):
                q=j/4
                center=foot+strike*(q-.5)*length+cross*length*deform*sin(pi*q)
                halfwidth=width*(.09+.91*sin(pi*q))
                for s in (-1,1):
                    v=(center+cross*halfwidth*s).normalized()*(RADIUS+.003)
                    vertices.append(tuple(v))
                if j:
                    k=start+2*(j-1);faces.append((k,k+2,k+3,k+1))
    mesh=bpy.data.meshes.new('Individual geothermal apertures, 2–22 km long')
    mesh.from_pydata(vertices,[],faces);mesh.update()
    obj=bpy.data.objects.new('Volcanic arcs | Night-side thermal fissures',mesh)
    collection.objects.link(obj);obj.parent=rig;mesh.materials.append(mat)
    obj['individual_width_km']='0.7–3.6 at the broadest point'


def install(photo_scene):
    existing=bpy.data.collections.get(LAYER)
    if existing:
        refine_sediments(photo_scene)
        import eruption_clouds
        canopies=next(c for c in existing.children if c.name.startswith('Volcanic arcs | Upper ash canopies'))
        eruption_clouds.refine(canopies,bpy.data.objects['Earth | Ocean and continents'].parent)
        note=bpy.data.texts.get('Earth | Middle-harvest reconstruction')
        if note:
            note.clear()
            note.write(Path(__file__).with_name('decline-credits.md').read_text(encoding='utf-8-sig'))
        return existing
    ground=bpy.data.objects['Earth | Ocean and continents']
    coll=bpy.data.collections.new(LAYER)
    ground.users_collection[0].children.link(coll)
    surface();refine_sediments(photo_scene);sky()
    airborne_layer(coll,ground,'Boundary layer | Windblown salt and silt',1,.0045,
                   (.52,.38,.24,1),(.43,.29,.17,1),.77)
    airborne_layer(coll,ground,'Troposphere | Volcanic ash from the rift systems',0,.0095,
                   (.39,.37,.32,1),(.19,.17,.16,1),.90)
    airborne_layer(coll,ground,'Lower stratosphere | Aged sulfate aerosol',2,.019,
                   (.59,.56,.48,1),(.43,.40,.36,1),.28)
    sun=labelled(bpy.data.materials['Earth | Continental crust, ocean and surviving settlements'],
                 'Solar inclination in world space').inputs[1].default_value[:]
    thermal_fields(coll,ground.parent,sun)
    import eruption_clouds
    plumes=bpy.data.collections.new('Volcanic arcs | Upper ash canopies')
    coll.children.link(plumes)
    eruption_clouds.build(plumes,ground.parent)
    photo_scene['epoch']='Middle harvest, after the initial ring repair period'
    ground.parent['epoch']='Middle harvest · widespread shelf exposure, tephra fallout, severed power grids'
    note=bpy.data.texts.get('Earth | Middle-harvest reconstruction') or bpy.data.texts.new('Earth | Middle-harvest reconstruction')
    note.clear();note.write(Path(__file__).with_name('decline-credits.md').read_text(encoding='utf-8-sig'))
    return coll
