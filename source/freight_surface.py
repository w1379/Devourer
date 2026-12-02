"""Ship-local finish for the individual roll lots, cold joints and repair plates."""
import bpy
import numpy as np


COORD = 'Pelagic fabrication coordinates (km)'
GROUP = 'Pelagic | Weathered plates at fabrication scale'


def steel_group():
    tree=bpy.data.node_groups.get(GROUP)
    if tree:
        return tree
    tree=bpy.data.node_groups.new(GROUP,'ShaderNodeTree')
    for name in ('Reflectance','Roughness shift','Relief'):
        tree.interface.new_socket(name=name,in_out='OUTPUT',socket_type='NodeSocketFloat')
    nodes=tree.nodes
    link=tree.links.new
    coord=nodes.new('ShaderNodeAttribute')
    coord.attribute_name=COORD
    coord.location=(-760,100)
    scale=nodes.new('ShaderNodeVectorMath')
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(.047,.059,.041)
    scale.location=(-550,100)
    link(coord.outputs['Vector'],scale.inputs[0])
    def tex(filename, y):
        n=nodes.new('ShaderNodeTexImage')
        n.image=bpy.data.images[filename]
        n.projection='BOX'
        n.projection_blend=.085
        n.location=(-350,y)
        link(scale.outputs[0],n.inputs['Vector'])
        return n.outputs['Color']
    painted=tex('Empire_cast_steel.jpg',240)
    finish=tex('Empire_cast_relief.png',-100)
    chips=nodes.new('ShaderNodeValToRGB')
    chips.label='Cast lots, scale and visible replacements'
    chips.location=(-50,260)
    stops=((.012,.31),(.050,.62),(.104,1.0),(.23,1.24))
    for i,(pos,val) in enumerate(stops):
        e=chips.color_ramp.elements[i] if i<2 else chips.color_ramp.elements.new(pos)
        e.position=pos
        e.color=(val,val,val,1)
    link(painted,chips.inputs[0])
    ch=nodes.new('ShaderNodeSeparateColor')
    ch.location=(-50,-70)
    link(finish,ch.inputs[0])
    rough=nodes.new('ShaderNodeMath')
    rough.operation='MULTIPLY_ADD'
    rough.inputs[1].default_value=.70
    rough.inputs[2].default_value=-.25
    rough.location=(150,-40)
    link(ch.outputs['Red'],rough.inputs[0])
    out=nodes.new('NodeGroupOutput')
    out.location=(400,150)
    link(chips.outputs[0],out.inputs[0])
    link(rough.outputs[0],out.inputs[1])
    link(ch.outputs['Green'],out.inputs[2])
    return tree


def finish_material(mat,group):
    b=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if b is None or b.inputs['Emission Strength'].default_value>0:
        return mat
    m=mat.copy()
    m.name='H01 mill | '+mat.name.split('|')[-1].strip()
    t=m.node_tree
    b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    n=t.nodes.new('ShaderNodeGroup')
    n.node_tree=group
    n.location=(b.location.x-590,b.location.y-520)
    def reuse(socket,dest):
        if socket.links:
            t.links.new(socket.links[0].from_socket,dest)
        else:
            dest.default_value=socket.default_value
    base=b.inputs['Base Color']
    tint=t.nodes.new('ShaderNodeMixRGB')
    tint.blend_type='MULTIPLY'
    tint.inputs[0].default_value=.84
    tint.location=(b.location.x-215,b.location.y+120)
    reuse(base,tint.inputs[1])
    t.links.new(n.outputs[0],tint.inputs[2])
    t.links.new(tint.outputs[0],base)
    rough=b.inputs['Roughness']
    f=t.nodes.new('ShaderNodeMath')
    f.operation='ADD'
    f.use_clamp=True
    f.location=(b.location.x-215,b.location.y-75)
    reuse(rough,f.inputs[0])
    t.links.new(n.outputs[1],f.inputs[1])
    t.links.new(f.outputs[0],rough)
    bump=t.nodes.new('ShaderNodeBump')
    bump.location=(b.location.x-215,b.location.y-275)
    bump.inputs['Strength'].default_value=.46
    bump.inputs['Distance'].default_value=.00012
    normal=b.inputs['Normal']
    if normal.links:t.links.new(normal.links[0].from_socket,bump.inputs['Normal'])
    t.links.new(n.outputs[2],bump.inputs['Height'])
    t.links.new(bump.outputs[0],normal)
    return m


def install(shot):
    master=shot.objects['Film 04 | H01 · Atlantic water and ore'].instance_collection
    if master.get('Local mill finish'):
        return
    group=steel_group()
    mats={}
    meshes={}
    def visit(col):
        for child in list(col.children):
            if child.users>1:
                private=child.copy()
                col.children.unlink(child)
                col.children.link(private)
                child=private
            visit(child)
        for obj in list(col.objects):
            if obj.type!='MESH':
                continue
            if len(obj.users_collection)>1:
                private=obj.copy()
                col.objects.unlink(obj)
                col.objects.link(private)
                obj=private
            src=obj.data
            if src not in meshes:
                mesh=src.copy() if src.users>1 else src
                pos=np.empty(3*len(mesh.vertices),dtype='f')
                mesh.vertices.foreach_get('co',pos)
                attr=mesh.attributes.new(COORD,'FLOAT_VECTOR','POINT')
                attr.data.foreach_set('vector',pos)
                meshes[src]=mesh
            obj.data=meshes[src]
            for slot in obj.material_slots:
                mat=slot.material
                if mat is None or not mat.use_nodes:continue
                if mat not in mats:mats[mat]=finish_material(mat,group)
                slot.link='OBJECT'
                slot.material=mats[mat]
    visit(master)
    master['Local mill finish']=True
