"""Finish the southern return of the shared ring, seen nearly edge-on in plate 07.

The exposed belt runs through U=45..91 and across the S=0 meridian. Surveyed
coordinates are in thousands of km on the original undeformed engineering shell.
"""
import bpy
import numpy as np
import continental_works as works
import plate_provinces as armor
import ring


NAME = '09  /  Southern return · breached armor and foundry shelves'
REGIONS = (
    (3, armor.Province('Southern return / Vanished armor archipelago', 50.6, 27.93, 6.1, 2.12, 591)),
    (0, armor.Province('Southern return / Overturned transverse galleries', 61.5, 28.47, 7.6, 2.50, 907)),
    (2, armor.Province('Southern return / Crumpled transfer fan', 73.8, 28.30, 7.65, 2.62, 163)),
    (1, armor.Province('Southern return / Collapsed foundry basins', 86.2, 28.03, 7.1, 2.03, 872)),
)


def southern_archives(x,y,seed):
    # Three ages of foundering, transverse to the original continuous gallery.
    # The old bright cap is split by a sunken drydock whose hanging wall steps
    # down to the south. Deflected channels and drill yards gather on that side.
    h, hue = armor.ordos(x,y,seed)
    cut = armor.gorge(x,y,[(4.3,-3.0),(3.4,-1.6),(2.0,-1.0),(1.68,-.42),
                            (.65,.04),(.36,.93),(-.64,1.50),(-.97,3)],.70,.82,seed+32)
    dock = armor.basin(x,y,3.85,.93,1.68,.63,-.38,seed+93)
    h -= np.maximum(cut,.38*(1-armor.smooth((dock-.59)/.46)) +
                    .24*(1-armor.smooth((dock-.27)/.25)))
    local = armor.smooth((y+.70)/1.08)*armor.smooth((6.9-abs(x))/.95)
    drift = y-.16*x+.24*np.sin(x*1.18)+.44*armor.noise(x,y,1.67,1.21,seed+90)
    h += local*(.19*np.sin(drift*3.0)+.165*armor.noise(x,y,1.4,.69,seed+71))
    return h,hue


def foundry_steel():
    mat=bpy.data.materials['Accretion / Faulted pressure sheets and exposed laminations'].copy()
    mat.name='Accretion / interrupted steel stocks of the southern return'
    n=mat.node_tree.nodes; link=mat.node_tree.links.new
    surf=next(node for node in n if node.label=='Aged cast iron with exposed milled faces')
    prior=surf.inputs['Base Color'].links[0].from_socket
    uv=n.new('ShaderNodeUVMap')
    uv.location=(-1120,1260);uv.label='Shell chart across old welds'
    field=n.new('ShaderNodeTexNoise');field.location=(-880,1260);field.label='Outcrop and deposited metal'
    field.inputs['Scale'].default_value=3.30
    field.inputs['Detail'].default_value=4.;field.inputs['Roughness'].default_value=.68
    link(uv.outputs[0],field.inputs['Vector'])
    tint=n.new('ShaderNodeValToRGB');tint.location=(-650,1270);tint.label='Cold steel, oxidation and exposed bright stock'
    ramp=tint.color_ramp;ramp.interpolation='EASE'
    colors=[(.25,(.28,.33,.40)),(.42,(.54,.61,.68)),(.49,(.70,.53,.37)),
            (.56,(.90,.80,.66)),(.66,(1.05,1.12,1.15)),(.76,(1.08,1.06,.98))]
    for i,(position,rgb) in enumerate(colors):
        point=ramp.elements[i] if i<2 else ramp.elements.new(position)
        point.position=position;point.color=(*rgb,1)
    link(field.outputs['Fac'],tint.inputs[0])
    oxide=n.new('ShaderNodeMixRGB');oxide.blend_type='MULTIPLY';oxide.label='Geographical runs of exposed steel'
    oxide.location=(150,980);oxide.inputs[0].default_value=.81
    link(prior,oxide.inputs[1]);link(tint.outputs[0],oxide.inputs[2]);link(oxide.outputs[0],surf.inputs['Base Color'])
    # Archived municipal surveys from the master atlas fill the newer recovery
    # tracts. The coordinate transform keeps the lights moored to the moving hull.
    source=bpy.data.node_groups['Empire / continental urban geography']
    chart=next(node.image for node in source.nodes if node.type=='TEX_IMAGE')
    scale=n.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.location=(-860,1680)
    scale.inputs[1].default_value=(3.77/ring.ORBIT,3.77/ring.PERIMETER,0)
    link(uv.outputs[0],scale.inputs[0])
    offset=n.new('ShaderNodeVectorMath');offset.operation='ADD';offset.location=(-620,1680)
    offset.inputs[1].default_value=(-3.1/ring.ORBIT,-19.5/ring.PERIMETER,0)
    link(scale.outputs[0],offset.inputs[0])
    lamps=n.new('ShaderNodeTexImage');lamps.label='Foundry settlements along the southern recovery tracts'
    lamps.image=chart;lamps.location=(-390,1680);link(offset.outputs[0],lamps.inputs[0])
    light=n.new('ShaderNodeEmission');light.label='Aggregate light of the industrial yards'
    light.inputs['Strength'].default_value=1.65;light.location=(30,1490);link(lamps.outputs[0],light.inputs[0])
    out=next(node for node in n if node.type=='OUTPUT_MATERIAL')
    original=out.inputs['Surface'].links[0].from_socket
    pair=n.new('ShaderNodeAddShader');pair.label='Inhabited return district';pair.location=(960,760)
    link(original,pair.inputs[0]);link(light.outputs[0],pair.inputs[1]);link(pair.outputs[0],out.inputs['Surface'])
    return mat


def build_routes(empire, group):
    # Three independently surveyed transport systems meet the foot of the scarps.
    districts=(
        ('Kestrel basin exchanges',2059,[
            [(51.3,27.7),(53.0,28.1),(54.3,27.94),(55.7,28.27),(57.1,28.19),(58.6,28.58),(60.0,28.41),(61.34,28.71),(62.31,28.56),(64.40,29.05),(67.31,29.18)],
            [(61.34,28.71),(61.2,29.24),(61.6,29.53),(61.9,29.87),(61.94,30.42)],
            [(58.6,28.58),(58.26,27.90),(57.84,27.59),(57.92,27.16),(57.53,26.81)]]),
        ('Kilns of the broken fan',4621,[
            [(65.7,28.11),(68.1,28.20),(69.33,27.92),(70.69,28.14),(72.02,28.00),(73.41,28.41),(75.6,28.26),(77.26,28.48),(79.0,28.35),(81.4,28.71)],
            [(73.41,28.41),(73.7,28.95),(74.58,29.28),(74.8,29.84)],
            [(69.33,27.92),(69.2,27.41),(68.91,27.18),(68.62,26.63)]]))
    keys=('Charred retention bed','Hot-rolled manganese plate','Quenched foundry plate','Rerolled grey-brown steel',
          'Milled scarp edge','Mineral pipeline jacket','Weathered pressure pipe','Sensor conduit',
          'Machined junction collars','Inspection glazing','amber inspection lamps')
    mats=[bpy.data.materials['Continental works / '+key] for key in keys]
    bpy.context.view_layer.update()
    for name,seed,routes in districts:
        coll=ring.collection(name,group);survey=works.Survey(empire,routes)
        works.district(survey,name,seed,routes,coll,mats)
        survey.at.cache_clear()


def install(photo):
    if existing := bpy.data.collections.get(NAME):
        return existing
    empire = next(c for c in photo.collection.children if c.name.startswith('EMPIRE'))
    group = ring.collection(NAME, empire)
    regions = tuple(province for _, province in REGIONS)
    armor.recessed_keel(photo, (*armor.REGIONS, *regions))
    for prefix in ('12 | Southern armor', '13 | Equatorial sill'):
        old = next(o for o in photo.objects if o.name.startswith(prefix))
        group['Excavated sheets / ' + prefix] = armor.erase_old_sheets(photo, regions, old)
    materials = [foundry_steel()]
    webs = [bpy.data.materials['Pressure face / ' + part] for part in ('Exposed girders','Sheared flanges')]
    for variant, province in REGIONS:
        armor.make_province(group, variant, province, materials, webs,southern_archives if variant==0 else None)
    build_routes(empire,group)
    group['Survey'] = 'South-facing hull strata common to both historical epochs; four interrupted working provinces.'
    return group
