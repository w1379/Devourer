"""Break lit city blocks into working floors and dark service alleys at print scale."""
from pathlib import Path
import bpy


def install():
    filename=Path(__file__).resolve().parents[1]/'textures'/'ironwork'/'Metropolitan_operating_floors.png'
    image=bpy.data.images.load(str(filename),check_existing=True)
    image.colorspace_settings.name='Non-Color'
    if not image.packed_file:
        image.pack()
    for mat in bpy.data.materials:
        if mat.name not in ('Empire | Hearth glass','Empire | Limestone work lamps'):
            continue
        tree=mat.node_tree
        if any(n.label=='Inhabited floors' for n in tree.nodes):
            continue
        link=tree.links.new
        bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        initial=bs.inputs['Emission Strength'].default_value
        bs.inputs['Metallic'].default_value=.48
        bs.inputs['Roughness'].default_value=.44
        surface=bs.inputs['Base Color']
        rgb=surface.default_value[:3]
        surface.default_value=(*(v*.18 for v in rgb),1.)
        uv=tree.nodes.new('ShaderNodeTexCoord')
        uv.location=(-1000,120)
        scale=tree.nodes.new('ShaderNodeVectorMath')
        scale.operation='SCALE'
        scale.location=(-820,130)
        scale.inputs['Scale'].default_value=5.9
        link(uv.outputs['UV'],scale.inputs[0])
        atlas=tree.nodes.new('ShaderNodeTexImage')
        atlas.image=image
        atlas.label='Inhabited floors'
        atlas.location=(-620,120)
        link(scale.outputs[0],atlas.inputs['Vector'])
        radiance=tree.nodes.new('ShaderNodeMath')
        radiance.label='Lighted buildings within each block'
        radiance.operation='MULTIPLY'
        radiance.location=(-270,100)
        radiance.inputs[1].default_value=initial*2.10
        link(atlas.outputs['Color'],radiance.inputs[0])
        link(radiance.outputs[0],bs.inputs['Emission Strength'])
    carrier_finishes()


def carrier_finishes():
    hero=bpy.data.objects.get('H01 | Pelagic freight carrier')
    if not hero:
        return
    path=Path(__file__).resolve().parents[1]/'textures'/'ironwork'/'Carrier_service_skin.png'
    image=bpy.data.images.load(str(path),check_existing=True)
    image.colorspace_settings.name='Non-Color'
    if not image.packed_file:
        image.pack()
    replacements={}
    for obj in hero.instance_collection.all_objects:
        if obj.type!='MESH':
            continue
        for slot in obj.material_slots:
            source=slot.material
            if not source or 'Signal |' in source.name or not source.name.startswith('HW / '):
                continue
            if source in replacements:
                slot.material=replacements[source]
                continue
            mat=source.copy()
            mat.name=source.name.replace('HW /','Pelagic /',1)
            replacements[source]=mat
            slot.material=mat
            tree=mat.node_tree
            link=tree.links.new
            bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
            uv=tree.nodes.new('ShaderNodeTexCoord')
            uv.location=(-1340,-530)
            scale=tree.nodes.new('ShaderNodeVectorMath')
            scale.operation='SCALE'
            scale.inputs['Scale'].default_value=.039
            scale.location=(-1140,-530)
            link(uv.outputs['Object'],scale.inputs[0])
            skin=tree.nodes.new('ShaderNodeTexImage')
            skin.image=image
            skin.label='Pressure-skin welds and service hatches'
            skin.projection='BOX'
            skin.projection_blend=.18
            skin.location=(-930,-520)
            link(scale.outputs[0],skin.inputs['Vector'])
            channels=tree.nodes.new('ShaderNodeSeparateColor')
            channels.location=(-620,-490)
            link(skin.outputs['Color'],channels.inputs[0])
            shade=tree.nodes.new('ShaderNodeMixRGB')
            shade.blend_type='MULTIPLY'
            shade.inputs[0].default_value=.68
            shade.location=(-210,300)
            base=bs.inputs['Base Color']
            if base.links:
                link(base.links[0].from_socket,shade.inputs[1])
            else:
                shade.inputs[1].default_value=base.default_value
            link(channels.outputs[0],shade.inputs[2])
            link(shade.outputs[0],base)
            rough=tree.nodes.new('ShaderNodeMath')
            rough.operation='MULTIPLY_ADD'
            rough.inputs[1].default_value=.53
            rough.inputs[2].default_value=bs.inputs['Roughness'].default_value*.48
            rough.location=(-200,-160)
            link(channels.outputs[2],rough.inputs[0])
            link(rough.outputs[0],bs.inputs['Roughness'])
            relief=tree.nodes.new('ShaderNodeBump')
            relief.location=(-190,-430)
            relief.inputs['Strength'].default_value=.28
            relief.inputs['Distance'].default_value=.00009
            normal=bs.inputs['Normal']
            if normal.links:
                link(normal.links[0].from_socket,relief.inputs['Normal'])
            link(channels.outputs[1],relief.inputs['Height'])
            link(relief.outputs[0],normal)
