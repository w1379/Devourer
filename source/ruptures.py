"""Speculative continental fragmentation at middle harvest, on real geography."""
from pathlib import Path
import bpy
import earth

ROOT=Path(__file__).resolve().parents[1]


def install(scene):
    ground=scene.objects['Earth | Ocean and continents']
    mat=ground.data.materials[0]
    tree=mat.node_tree
    link=tree.links.new
    label=lambda s:next(n for n in tree.nodes if n.label==s)
    if any(n.label=='Faulted crust · inverse plate displacement' for n in tree.nodes):
        return
    geo=label('Geographic UV')
    regional=label('25–69° E · 16–55° N')
    def node(kind,title,x,y):
        n=tree.nodes.new(kind)
        n.label,n.location=title,(x,y)
        return n
    def image_node(filename,title,x,y):
        v=node('ShaderNodeTexImage',title,x,y)
        img=bpy.data.images.load(str(ROOT/'textures'/'Earth'/filename),check_existing=True)
        img.colorspace_settings.name='Non-Color'
        if not img.packed_file: img.pack()
        v.image=img
        v.extension='EXTEND'
        return v
    wnd=node('ShaderNodeMapping','African and Arabian deformation zone',-2340,-1620)
    wnd.inputs['Scale'].default_value=(360/66,180/68,1)
    wnd.inputs['Location'].default_value=(-183/66,-66/68,0)
    link(geo.outputs['UV'],wnd.inputs['Vector'])
    offset=image_node('dislocated_crust.png','Platelet horizontal motion',-2130,-1620)
    fault=image_node('fragmented_basins.png','Grabens · eruptive floor · fault scarps',-2130,-1970)
    for v in (offset,fault): link(wnd.outputs[0],v.inputs['Vector'])
    bias=node('ShaderNodeVectorMath','Neutral undeformed datum',-1790,-1620)
    bias.operation='SUBTRACT'
    bias.inputs[1].default_value=(128/255,)*3
    link(offset.outputs[0],bias.inputs[0])
    magnitude=node('ShaderNodeVectorMath','Angular displacement into the source map',-1590,-1620)
    magnitude.operation='MULTIPLY'
    magnitude.inputs[1].default_value=(255/(108*360),255/(108*180),0)
    link(bias.outputs[0],magnitude.inputs[0])
    displaced=node('ShaderNodeVectorMath','Faulted crust · inverse plate displacement',-1370,-1620)
    displaced.operation='ADD'
    link(geo.outputs['UV'],displaced.inputs[0])
    link(magnitude.outputs[0],displaced.inputs[1])
    link(displaced.outputs[0],regional.inputs['Vector'])
    for v in tree.nodes:
        if v.type=='TEX_IMAGE' and v.image and Path(v.image.filepath).name in (
                'earth-july.jpg','ocean-mask.png','inland-night.png','tidal-lowlands.png'):
            link(displaced.outputs[0],v.inputs['Vector'])

    channels=node('ShaderNodeSeparateColor','Marine incursion, basalt and scarp shoulders',-1780,-2020)
    link(fault.outputs[0],channels.inputs[0])
    def mix(title,factor,a,b,x,y):
        n=node('ShaderNodeMixRGB',title,x,y)
        earth._input(mat,factor,n.inputs[0])
        earth._input(mat,a,n.inputs[1])
        earth._input(mat,b,n.inputs[2])
        return n.outputs[0]

    sediment=label('Exposed salt-crust and ferric shoals').outputs[0]
    apron=earth._math(mat,'MULTIPLY',channels.outputs[2],.48,'Slumped terraces · mineral exposure',(-1200,-1770))
    land=mix('Fresh ferric scarp shoulders',apron,sediment,(.183,.101,.046,1),-900,-1550)
    bed=earth._math(mat,'MULTIPLY',channels.outputs[1],.81,'Fresh volcanic province',(-1200,-2040))
    land=mix('Basalt on the graben floor',bed,land,(.033,.027,.025,1),-660,-1550)
    water=channels.outputs[0]
    relief=image_node('fault_relief_and_depth.png','Footwall relief and graben bathymetry',-1790,-2450)
    link(wnd.outputs[0],relief.inputs['Vector'])
    physical=node('ShaderNodeSeparateColor','Bedrock elevation and flooded-channel depth',-1550,-2460)
    link(relief.outputs[0],physical.inputs[0])
    mud=mix('Sediment along the new shallow coasts',.36,(.080,.076,.049,1),sediment,-960,-2300)
    basin=mix('Incised basin water and brackish shoals',physical.outputs[1],mud,(.006,.026,.036,1),-700,-2280)
    land=mix('Series of brackish inland basins',water,land,basin,-425,-1550)
    link(land,label('Geographic ash and silt accumulation').inputs[1])
    link(land,label('Deposit substrate luminance').inputs[0])
    bs=label('Airless surface response')
    rough=bs.inputs['Roughness'].links[0].from_socket
    rough=mix('Exposed melt and impounded water',water,rough,(.29,.29,.29,1),-310,-1960)
    link(rough,bs.inputs['Roughness'])
    bump=node('ShaderNodeBump','Bedrock fault-normal relief · 3.8 km range',80,-2020)
    bump.inputs['Distance'].default_value=.0038
    bump.inputs['Strength'].default_value=.86
    link(physical.outputs[0],bump.inputs['Height'])
    if bs.inputs['Normal'].is_linked:
        link(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    link(bump.outputs[0],bs.inputs['Normal'])
    thin_cloud_break(scene)
    ground['Tidal deformation']='Displaced blocks, flooded grabens and fresh basalt along the African, Levantine and Aegean fault belts and Gulf foreland.'


def thin_cloud_break(scene):
    mat=scene.objects['Earth | Clouds at 14 km'].material_slots[0].material
    tree=mat.node_tree
    coverage=next(n for n in tree.nodes if n.label=='Patchy cloud deck')
    previous=coverage.inputs[0].links[0].from_socket
    uv=earth._node(mat,'ShaderNodeTexCoord','Cloud geographic coordinates',(-1270,-620))
    metric=earth._node(mat,'ShaderNodeMapping','Dry-air intrusion west of the Dead Sea',(-1050,-620))
    # An elliptical opening in the synoptic cloud field, uncorrelated with the coastline.
    metric.inputs['Scale'].default_value=(360/3.45,180/2.00,1)
    metric.inputs['Location'].default_value=(-(34.2+180)/3.45,-(30.2+90)/2,0)
    tree.links.new(uv.outputs['UV'],metric.inputs['Vector'])
    radius=earth._node(mat,'ShaderNodeVectorMath','Distance from the dry intrusion',(-850,-620))
    radius.operation='LENGTH'
    tree.links.new(metric.outputs[0],radius.inputs[0])
    fade=earth._ramp(mat,radius.outputs['Value'],[(0,.39),(.37,.49),(.77,.82),(1,1)],
                      'Optical thickness of wind-sheared cloud',(-620,-620))
    value=earth._math(mat,'MULTIPLY',previous,fade,'Breaks in the lower cloud deck',(-385,-550))
    tree.links.new(value,coverage.inputs[0])
