"""Register night-side settlement geography on the complete Empire pressure shell.

Call after the Empire's terrain and its materials have been constructed. Existing
shader lobes and practical city windows remain intact. All surface materials use
the same unwrapped city coordinates, so a port continues across the neighboring
material boundaries. Re-running install also connects newly created terrain.
"""
from pathlib import Path
from hashlib import sha256
import bpy
from mathutils import Vector

import cinematography as cine
import ring


GROUP='Empire / continental urban geography'
PATH=Path(__file__).resolve().parents[1]/'textures'/'ironwork'/'Imperial_settlement_geography.png'
ATLAS='Empire / VIIRS-derived settlement atlas · 16K'
NIGHT_POWER=4.8
DAY_FRACTION=.085


def receiver(m):
    if not m or not m.use_nodes:return False
    suffix=m.name.partition(' | ')[2]
    return ((m.name.startswith('Empire | ') and (suffix[:2].isdigit() or suffix.startswith('Metropolitan windows')))
            or m.name.startswith('Accretion /'))


def load_atlas():
    atlas=bpy.data.images.load(str(PATH),check_existing=False)
    atlas.colorspace_settings.name='sRGB'
    atlas['content_digest']=sha256(PATH.read_bytes()).hexdigest()
    atlas['source']='NASA Earth Observatory, Black Marble 2016 / VIIRS. Inland fragments warped, combined and connected by original transit geography.'
    atlas['coverage']='Entire 125,664 km major circumference × 29,486 km shell meridian.'
    atlas.pack();return atlas


def occupied_floors(tree):
    """Resolve the saturated centres into actual garage blocks and lit floors."""
    if any(n.label=='Occupied optical apertures' for n in tree.nodes):return
    nt=tree.nodes;link=tree.links.new
    uv=next(n for n in nt if n.type=='TEX_COORD');em=next(n for n in nt if n.type=='EMISSION')
    city_power=em.inputs['Strength'].links[0].from_socket
    scale=nt.new('ShaderNodeVectorMath');scale.label='Scale of developed ground';scale.operation='SCALE'
    scale.location=(-645,1050);scale.inputs['Scale'].default_value=1.28;link(uv.outputs['UV'],scale.inputs[0])
    mask=nt.new('ShaderNodeTexImage');mask.label='Service decks and inhabited blocks';mask.location=(-380,1080)
    floor=next((im for im in bpy.data.images if im.name.startswith('Metropolitan_operating_floors')),None)
    if floor is None:floor=bpy.data.images.load(str(Path(__file__).resolve().parents[1]/'textures'/'ironwork'/'Metropolitan_operating_floors.png'),check_existing=True)
    floor.colorspace_settings.name='Non-Color'
    if not floor.packed_file:floor.pack()
    mask.image=floor;link(scale.outputs[0],mask.inputs[0])
    exp=nt.new('ShaderNodeMath');exp.operation='POWER';exp.label='Dark alleys versus illuminated floors';exp.location=(-100,1080)
    exp.inputs[1].default_value=1.9;link(mask.outputs[0],exp.inputs[0])
    contrast=nt.new('ShaderNodeMath');contrast.operation='MULTIPLY_ADD';contrast.label='Occupied optical apertures';contrast.location=(120,1080)
    contrast.inputs[1].default_value=5.75;contrast.inputs[2].default_value=.065;link(exp.outputs[0],contrast.inputs[0])
    apply=nt.new('ShaderNodeMath');apply.operation='MULTIPLY';apply.label='Atlas flux through built apertures';apply.location=(677,800)
    link(contrast.outputs[0],apply.inputs[0]);link(city_power,apply.inputs[1]);link(apply.outputs[0],em.inputs['Strength'])


def city_shader(refresh_atlas):
    current=bpy.data.node_groups.get(GROUP)
    if current:
        if refresh_atlas:
            n=next(n for n in current.nodes if n.type=='TEX_IMAGE' and n.label.startswith('Industrial city regions'))
            if n.image.get('content_digest')!=sha256(PATH.read_bytes()).hexdigest():
                old=n.image;atlas=load_atlas();n.image=atlas
                old.name='Empire / superseded settlement chart';atlas.name=ATLAS
        occupied_floors(current)
        return current
    atlas=load_atlas();atlas.name=ATLAS
    tree=bpy.data.node_groups.new(GROUP,'ShaderNodeTree')
    night=tree.interface.new_socket(name='Night radiance',in_out='INPUT',socket_type='NodeSocketFloat')
    night.default_value=NIGHT_POWER;night.min_value=0;night.max_value=40
    daytime=tree.interface.new_socket(name='Daylight fraction',in_out='INPUT',socket_type='NodeSocketFloat')
    daytime.default_value=DAY_FRACTION;daytime.min_value=0;daytime.max_value=1
    sunlight=tree.interface.new_socket(name='Direction to Sun',in_out='INPUT',socket_type='NodeSocketVector')
    sunlight.default_value=Vector(cine.SUN).normalized()
    tree.interface.new_socket(name='District lights',in_out='OUTPUT',socket_type='NodeSocketShader')
    link=tree.links.new
    def n(kind,label,x,y):
        node=tree.nodes.new(kind);node.label=label;node.location=(x,y);return node
    def math_node(op,label,x,y,a,b):
        node=n('ShaderNodeMath',label,x,y);node.operation=op
        for val,target in ((a,node.inputs[0]),(b,node.inputs[1])):
            if hasattr(val,'is_output'):link(val,target)
            else:target.default_value=val
        return node.outputs[0]
    def direction(op,label,x,y,a,b):
        node=n('ShaderNodeVectorMath',label,x,y);node.operation=op
        link(a,node.inputs[0]);link(b,node.inputs[1]);return node
    def mapping(label,x,y,source,low,high,dark,bright):
        node=n('ShaderNodeMapRange',label,x,y);node.interpolation_type='SMOOTHERSTEP';node.clamp=True
        link(source,node.inputs['Value'])
        for key,val in [('From Min',low),('From Max',high),('To Min',dark),('To Max',bright)]:
            node.inputs[key].default_value=val
        return node.outputs['Result']
    inp=n('NodeGroupInput','Metropolitan exposure',-1180,180)
    coord=n('ShaderNodeTexCoord','Continuous shell unwrap',-1160,600)
    scale=n('ShaderNodeVectorMath','One atlas around both circumferences',-925,620);scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(3.77/ring.ORBIT,3.77/ring.PERIMETER,1.0)
    link(coord.outputs['UV'],scale.inputs[0])
    tex=n('ShaderNodeTexImage','Industrial city regions · transit corridors · dark interior',-680,620)
    tex.image=atlas;tex.interpolation='Linear';tex.extension='REPEAT';tex.width=325;link(scale.outputs[0],tex.inputs['Vector'])
    geo=n('ShaderNodeNewGeometry','Actual surface normal and world position',-1170,-140)
    cos=direction('DOT_PRODUCT','Angle from the true Sun',-900,75,geo.outputs['Normal'],inp.outputs['Direction to Sun']).outputs['Value']
    # Terminators vary with the physical orientations of ridges and interior cliffs.
    night=mapping('Civil twilight / direct exposure',-590,100,cos,-.12,.49,1,0)
    cross=direction('CROSS_PRODUCT','Solar line of sight past the planet',-900,-235,geo.outputs['Position'],inp.outputs['Direction to Sun'])
    d=n('ShaderNodeVectorMath','Ray impact distance in 1,000 km',-680,-245);d.operation='LENGTH';link(cross.outputs['Vector'],d.inputs[0])
    behind=direction('DOT_PRODUCT','Distance behind the Earth plane',-900,-485,geo.outputs['Position'],inp.outputs['Direction to Sun']).outputs['Value']
    occult=mapping('Terrestrial umbra and penumbra',-450,-230,d.outputs['Value'],6.23,6.53,1,0)
    gate=mapping('Earth ahead along the solar ray',-595,-495,behind,-1.0,0,1,0)
    eclipse=math_node('MULTIPLY','Eclipsed settlements',-180,-225,occult,gate)
    dark=math_node('MAXIMUM','Effective darkness of the land',60,115,night,eclipse)
    f=math_node('SUBTRACT','Day to night range',-175,20,1,inp.outputs['Daylight fraction'])
    fade=math_node('MULTIPLY','Night contribution',270,110,dark,f)
    fraction=math_node('ADD','Operating lamps under direct sunlight',470,120,fade,inp.outputs['Daylight fraction'])
    power=math_node('MULTIPLY','Physical city radiance',680,200,fraction,inp.outputs['Night radiance'])
    em=n('ShaderNodeEmission','Millions of sources integrated per texel',930,500)
    link(tex.outputs['Color'],em.inputs['Color']);link(power,em.inputs['Strength'])
    out=n('NodeGroupOutput','Urban surface contribution',1180,520);link(em.outputs[0],out.inputs[0])
    occupied_floors(tree)
    return tree


def install(photo_scene,refresh_atlas=False):
    tree=city_shader(refresh_atlas)
    empire=next(c for c in photo_scene.collection.children if c.name.startswith('EMPIRE'))
    mats={slot.material for ob in empire.all_objects if ob.type=='MESH' for slot in ob.material_slots if receiver(slot.material)}
    # This also covers terrain assembled in a parallel collection before final linking.
    mats.update(m for m in bpy.data.materials if m.name.startswith('Accretion /') and receiver(m))
    count=0
    for material in sorted(mats,key=lambda m:m.name):
        nt=material.node_tree
        if any(n.type=='GROUP' and n.node_tree==tree for n in nt.nodes):continue
        outputs=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output and n.inputs['Surface'].is_linked]
        for out in outputs:
            old=out.inputs['Surface'].links[0].from_socket
            paired=nt.nodes.new('ShaderNodeAddShader');paired.label='Existing metal and the light of inhabited land'
            paired.location=(out.location.x,out.location.y+10)
            layer=nt.nodes.new('ShaderNodeGroup');layer.node_tree=tree
            layer.label='Settlement geography / common cylindrical atlas';layer.width=275
            layer.location=(paired.location.x-335,paired.location.y-190)
            out.location.x+=230
            nt.links.new(old,paired.inputs[0]);nt.links.new(layer.outputs[0],paired.inputs[1]);nt.links.new(paired.outputs[0],out.inputs['Surface'])
            count+=1
    photo_scene['Settlement geography']='The shared shader group '+GROUP+' controls the global city atlas.'
    credits=bpy.data.texts.get('Empire / night geography credits') or bpy.data.texts.new('Empire / night geography credits')
    credits.clear();credits.write('EMPIRE / NIGHT GEOGRAPHY\n\nSurvey source: NASA Earth Observatory and NASA Goddard Space Flight Center, 2016 Black Marble VIIRS global grayscale night lights.\nhttps://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/\nhttps://svs.gsfc.nasa.gov/30876/\n\nThe map samples illuminated inland settlement fields, applies different non-linear deformations and crops, and connects them with original rail and port networks. The landscape has no geographical correspondence with the Earth atlas.\n\nThe map is sRGB. Both axes repeat. One turn follows the circumference of the ring; one follows the pressure shell cross section. Individual municipal building windows remain separate.\n')
    print('Imperial settlement geography:',count,'material outputs connected;',len(mats),'registered',flush=True)
    return tree
