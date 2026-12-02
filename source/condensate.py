"""Optically thin ice-crystal exhaust above a few active processing sites."""
import math
import bpy
from mathutils import Vector


def scattering_material():
    material = bpy.data.materials.new('Condensate  /  sunlit particles escaping a vent')
    material.use_nodes = True
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    nodes.clear()

    def node(kind, label, x, y):
        value = nodes.new(kind)
        value.label, value.location = label, (x,y)
        return value

    def function(op, a, b, x, y, label):
        n = node('ShaderNodeMath',label,x,y)
        n.operation = op
        for i, v in enumerate([a,b]):
            if isinstance(v,bpy.types.NodeSocket):
                link(v,n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    coords = node('ShaderNodeTexCoord','Local flow volume',-930,190)
    separate = node('ShaderNodeSeparateXYZ','Axial distance',-740,20)
    link(coords.outputs['Generated'],separate.inputs[0])
    xy = node('ShaderNodeVectorMath','Offset from the nozzle axis',-710,310)
    xy.operation='SUBTRACT'
    link(coords.outputs['Generated'],xy.inputs[0])
    xy.inputs[1].default_value = (.5,.5,0)
    xy2 = node('ShaderNodeVectorMath','Radial cross section',-500,310)
    xy2.operation='MULTIPLY'
    xy2.inputs[1].default_value=(1,1,0)
    link(xy.outputs[0],xy2.inputs[0])
    radius=node('ShaderNodeVectorMath','Radial distance',-305,330)
    radius.operation='LENGTH'
    link(xy2.outputs[0],radius.inputs[0])
    z=separate.outputs['Z']
    width=function('MULTIPLY',z,.36,-510,30,'Free expansion')
    width=function('ADD',width,.049,-300,30,'Exit aperture')
    gradient=function('DIVIDE',radius.outputs['Value'],width,-35,240,'Normalized radius')
    radial=function('SUBTRACT',1,gradient,130,240,'Radial falloff')
    radial=function('MAXIMUM',radial,0,315,240,'Clear boundary')
    fade=function('SUBTRACT',1,z,-300,-80,'Altitude fade')
    fade=function('POWER',fade,2.4,-110,-90,'Dispersal')
    density=function('MULTIPLY',fade,radial,525,200,'Plume profile')
    noise=node('ShaderNodeTexNoise','Fine nonuniformity',-110,-300)
    noise.inputs['Scale'].default_value=5.1
    noise.inputs['Roughness'].default_value=.66
    link(coords.outputs['Generated'],noise.inputs['Vector'])
    density=function('MULTIPLY',density,noise.outputs['Fac'],710,155,'Column density')
    density=function('MULTIPLY',density,9.6,900,140,'Ice concentration')
    scatter=node('ShaderNodeVolumeScatter','Forward-scattering crystal mist',1110,150)
    scatter.inputs['Color'].default_value=(.72,.82,.90,1)
    scatter.inputs['Anisotropy'].default_value=.32
    link(density,scatter.inputs['Density'])
    out=node('ShaderNodeOutputMaterial','Optically thin plume',1330,150)
    link(scatter.outputs[0],out.inputs['Volume'])
    return material


def build(ports):
    if not ports:
        return
    group=bpy.data.collections.new('01.9  |  Refinery condensate')
    bpy.context.scene.collection.children.link(group)
    mat=scattering_material()
    vertices=[(x,y,z) for z in (0,1) for y in (-.5,.5) for x in (-.5,.5)]
    faces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
    mesh=bpy.data.meshes.new('Vent volume / unit bounds')
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(mat)
    for i,(origin,axis) in enumerate(ports):
        emitter=bpy.data.objects.new(f'Effluent {i+1:02}  /  volatile recovery',mesh)
        group.objects.link(emitter)
        emitter.location=origin
        emitter.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
        h=.50+i%3*.13
        emitter.scale=(h*.32,h*.31,h)
        emitter.display_type='WIRE'
