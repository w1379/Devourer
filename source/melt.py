"""Photometric and lithological response of the fractured Earth in mid-harvest."""
from pathlib import Path
import bpy
import earth
from fault_geography import ATLASES

ROOT=Path(__file__).resolve().parents[1]
GROUP='Tectonics | Fault province survey in kilometres'


def survey():
    group=bpy.data.node_groups.get(GROUP)
    if group:return group
    g=bpy.data.node_groups.new(GROUP,'ShaderNodeTree')
    g.interface.new_socket(name='Geographic UV',in_out='INPUT',socket_type='NodeSocketVector')
    for name in ('Exposed field','Fault elevation','Melt exposure'):
        g.interface.new_socket(name=name,in_out='OUTPUT',socket_type='NodeSocketFloat')
    uv=g.nodes.new('NodeGroupInput');uv.location=(-720,60)
    end=g.nodes.new('NodeGroupOutput');end.location=(710,70)
    link=g.links.new
    previous=None
    for i,(region,(bounds,dims)) in enumerate(ATLASES.items()):
        a,b,c,d=bounds
        n=g.nodes.new('ShaderNodeTexImage')
        n.label=region+' | mapped rupture, topography and melt'
        n.location=(-180,370-i*300)
        img=bpy.data.images.load(str(ROOT/'textures/Tectonics'/(region+'_faults.png')),check_existing=True)
        img.colorspace_settings.name='Non-Color'
        img['data']='Red = destroyed surface; Green = seam elevation, 128 at datum; Blue = exposed melt'
        if not img.packed_file: img.pack()
        n.image=img
        n.interpolation='Linear'
        if i==0:
            link(uv.outputs[0],n.inputs['Vector'])
            previous=n.outputs[0]
            continue
        window=g.nodes.new('ShaderNodeMapping')
        window.label=region+' | regional survey'
        window.location=(-450,300-i*310)
        window.inputs['Scale'].default_value=(360/(c-a),180/(d-b),1)
        window.inputs['Location'].default_value=(-(180+a)/(c-a),-(90+b)/(d-b),0)
        link(uv.outputs[0],window.inputs[0]);link(window.outputs[0],n.inputs[0])
        n.extension='CLIP'
        mix=g.nodes.new('ShaderNodeMixRGB');mix.location=(90+i*75,155-i*190)
        link(n.outputs['Alpha'],mix.inputs[0]);link(previous,mix.inputs[1]);link(n.outputs[0],mix.inputs[2])
        previous=mix.outputs[0]
    split=g.nodes.new('ShaderNodeSeparateColor');split.location=(465,70);link(previous,split.inputs[0])
    for color,tgt in zip(split.outputs,end.inputs):
        link(color,tgt)
    return g


def install(scene):
    ground=scene.objects['Earth | Ocean and continents']
    mat=ground.material_slots[0].material
    tree=mat.node_tree
    if any(n.label=='Molten rock radiance' for n in tree.nodes):return
    link=tree.links.new
    def node(kind,title,x,y):
        return earth._node(mat,kind,title,(x,y))
    def scalar(op,a,b,title,x,y):
        return earth._math(mat,op,a,b,title,(x,y))
    def mix(title,factor,a,b,x,y,mode='MIX'):
        n=node('ShaderNodeMixRGB',title,x,y);n.blend_type=mode
        for value,socket in zip((factor,a,b),n.inputs):
            earth._input(mat,value,socket)
        return n.outputs[0]
    bs=next(n for n in tree.nodes if n.label=='Airless surface response')
    out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    background=out.inputs['Surface'].links[0].from_socket
    prior=bs.inputs['Base Color'].links[0].from_socket
    uv=next(n for n in tree.nodes if n.label=='Geographic UV')
    survey_node=node('ShaderNodeGroup','Tidal failure of the continental crust',-2410,-4220)
    survey_node.node_tree=survey()
    link(uv.outputs['UV'],survey_node.inputs[0])
    scar,height,heat=survey_node.outputs[:3]
    labelled=lambda label:next(n for n in tree.nodes if n.label==label)
    sea=labelled('Fine coastline').outputs[0]
    exposed_shelf=labelled('Exposed salt-crust and ferric shoals').inputs[0].links[0].from_socket
    wet=scalar('SUBTRACT',1,exposed_shelf,'Remaining water column',-2300,-5520)
    wet=scalar('MULTIPLY',wet,sea,'Deep basins still full after sea retreat',-2090,-5520)
    high=earth._ramp(mat,height,[(0,0),(.57,0),(.73,.78),(.84,1)],'Newly emerged fault shoulders',(-2300,-5760))
    cover=scalar('SUBTRACT',1,high,'Submerged topography',-2030,-5810)
    wet=scalar('MULTIPLY',wet,cover,'Seawater over the downthrown side',-1850,-5520)
    expose=scalar('SUBTRACT',1,wet,'Subaerial exposure of the new crust',-1630,-5550)
    pools=labelled('Marine incursion, basalt and scarp shoulders').outputs[0]
    salt=scalar('MULTIPLY_ADD',pools,-.75,'Brine pooled within the breached interior',-1840,-5790)
    salt.node.inputs[2].default_value=1
    expose=scalar('MULTIPLY',expose,salt,'Visible surface of the molten rock',-1440,-5580)
    heat=scalar('MULTIPLY',heat,expose,'Oceanic extinction of terrestrial incandescence',-1400,-5790)
    scar=scalar('MULTIPLY',scar,expose,'Visible fault floor in open air',-1460,-5390)
    fine=node('ShaderNodeTexNoise','Vitrified crust rafts and ash on hot rock',-2370,-4700)
    fine.inputs['Scale'].default_value=98
    fine.inputs['Detail'].default_value=3.2
    fine.inputs['Roughness'].default_value=.64
    fine.inputs['Distortion'].default_value=.24
    link(uv.outputs['Object'],fine.inputs[0])
    basalt=mix('Rubbly basalt and ferric outcrops',fine.outputs['Fac'],
               (.012,.012,.0125,1),(.074,.042,.027,1),-1900,-4420)
    rock=mix('Inherited strata in the exposed fracture',.24,basalt,prior,-1660,-4430)
    land=mix('Broken crust replaces the old landscape',scar,prior,rock,-1380,-4270)
    link(land,bs.inputs['Base Color'])
    gloss=bs.inputs['Roughness'].links[0].from_socket
    roughen=mix('Cooled basaltic scree and glass',scar,gloss,(.76,.76,.76,1),-1450,-4500)
    link(roughen,bs.inputs['Roughness'])
    blanket=scalar('MULTIPLY_ADD',fine.outputs['Fac'],.91,'Small crust breaks',-1870,-4760)
    blanket.node.inputs[2].default_value=.56
    heat=scalar('MULTIPLY',heat,blanket,'Exposed liquid between moving crust rafts',-1625,-4790)
    shade=node('ShaderNodeValToRGB','Cooling basalt through incandescent melt',-1300,-4800)
    shade.color_ramp.interpolation='EASE'
    shade.color_ramp.elements.remove(shade.color_ramp.elements[-1])
    for i,(v,rgb) in enumerate([
        (0,(.16,.0016,.0006)),(.15,(.33,.006,.0014)),(.36,(.67,.023,.0028)),
        (.54,(.91,.079,.006)),(.72,(1,.181,.011)),(.89,(1,.32,.024)),(1,(1,.45,.060))]):
        stop=shade.color_ramp.elements.new(v) if i else shade.color_ramp.elements[0]
        stop.position=v;stop.color=(*rgb,1)
    link(heat,shade.inputs[0])
    low=scalar('POWER',heat,1.48,'Cooling flows and deep exposed walls',-1300,-5130)
    high=scalar('POWER',heat,5.1,'Turnover windows in the hottest lakes',-1310,-5310)
    high=scalar('MULTIPLY',high,9.1,'High-temperature incandescent windows',-1100,-5300)
    radiance=scalar('MULTIPLY_ADD',low,7.3,'Raw thermal radiance',-910,-5100)
    link(high,radiance.node.inputs[2])
    gain=node('ShaderNodeValue','Incandescence exposure | camera calibration',-880,-5380)
    gain.outputs[0].default_value=.58
    power=scalar('MULTIPLY',radiance,gain.outputs[0],'Optical lava emission',-660,-5170)
    em=node('ShaderNodeEmission','Molten rock radiance',-400,-4780)
    link(shade.outputs[0],em.inputs[0]);link(power,em.inputs[1])
    add=node('ShaderNodeAddShader','Reflected sunlight and terrestrial heat',390,-4250)
    link(background,add.inputs[0]);link(em.outputs[0],add.inputs[1])
    link(add.outputs[0],out.inputs['Surface'])
    ground['Rupture geography']='Speculative propagating fault provinces across Africa, the Andes, the Mediterranean, the Atlantic rise and Sunda'
    cloud_extinction(scene)


def cloud_extinction(scene):
    """Account for the dense cores of the real Red Sea cloud streets."""
    cloud=next(o for o in scene.objects if o.name.startswith('Red Sea | Broken cumulus'))
    mat=cloud.material_slots[0].material
    tree=mat.node_tree
    storm=next(n for n in tree.nodes if n.label=='Optical depth of the storm')
    alpha=storm.inputs[0].links[0].from_socket
    clear=earth._math(mat,'SUBTRACT',1,alpha,'Transmitted radiance below a cloud street',(-430,-270))
    thick=earth._math(mat,'POWER',clear,2.75,'Extinction through overlapping billows',(-180,-270))
    solid=earth._math(mat,'SUBTRACT',1,thick,'Opacity of the full ash-stained cloud column',(70,-260))
    tree.links.new(solid,storm.inputs[0])
    # Light incident from below is visible only where an actual cloud scatters
    # it. The air between the ring and atmosphere never acquires this radiance.
    deck=scene.objects['Earth | Clouds at 14 km'].material_slots[0].material
    tree=deck.node_tree
    node=lambda t,name,xy:earth._node(deck,t,name,xy)
    coverage=next(n for n in tree.nodes if n.label=='Patchy cloud deck')
    former=coverage.inputs[2].links[0].from_socket
    tex=node('ShaderNodeTexImage','Incident thermal light from below the cloud deck',(-900,-1340))
    img=bpy.data.images.load(str(ROOT/'textures/Tectonics/cloud_thermal_return.png'),check_existing=True)
    img.colorspace_settings.name='Non-Color'
    if not img.packed_file:img.pack()
    tex.image=img
    geo=node('ShaderNodeNewGeometry','Solar horizon for cloud earthlight',(-1360,-1600))
    from cinematography import SUN
    sun=earth._solar_normal(deck,geo.outputs['Normal'],SUN,(-1130,-1640))
    night=earth._math(deck,'MULTIPLY_ADD',sun,-2.3,'Terrestrial dusk factor',(-850,-1630))
    night.node.inputs[2].default_value=.74;night.node.use_clamp=True
    energy=earth._math(deck,'MULTIPLY',tex.outputs[0],night,'Local incident flux',(-610,-1330))
    energy=earth._math(deck,'MULTIPLY',energy,.52,'Cloud-base scattered thermal light',(-380,-1330))
    scatter=node('ShaderNodeEmission','Warm scattering from the base of the cloud',(-130,-1380))
    scatter.inputs[0].default_value=(.84,.096,.014,1)
    tree.links.new(energy,scatter.inputs[1])
    add=node('ShaderNodeAddShader','Lit cloud above the broken crust',(125,-1330))
    tree.links.new(former,add.inputs[0])
    tree.links.new(scatter.outputs[0],add.inputs[1]);tree.links.new(add.outputs[0],coverage.inputs[2])
