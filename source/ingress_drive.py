"""Independent historical solar exposure and damaged propulsion at insertion."""
import bpy
from mathutils import Vector
import cinematography as cine
import earth
import imperial_lights


def southern_sun(scenes, direction):
    sun=Vector(direction).normalized()
    lights=bpy.data.collections.get('Ingress | Sun at southern declination')
    if not lights:
        lights=bpy.data.collections.new('Ingress | Sun at southern declination')
        base=next(o for o in scenes[0].objects if o.type=='LIGHT' and o.data.type=='SUN')
        lamp=base.copy();lamp.data=base.data.copy()
        lamp.name='Ingress | Sun during southern approach';lights.objects.link(lamp)
    lamp=next(iter(lights.objects))
    lamp.location=sun*70;lamp.rotation_euler=(-sun).to_track_quat('-Z','Y').to_euler()
    world=bpy.data.worlds.get('Ingress | Southern solstice sky')
    if not world:
        world=scenes[0].world.copy();world.name='Ingress | Southern solstice sky'
    disk=next(n for n in world.node_tree.nodes if n.label=='Angle from true Sun')
    disk.inputs[1].default_value=sun
    for scene in scenes:
        for group in list(scene.collection.children):
            if group!=lights and 'Solar illumination' in group.name:
                scene.collection.children.unlink(group)
        if lights.name not in scene.collection.children:
            scene.collection.children.link(lights)
        scene.world=world
        scene['ingress_solar_offset']=list(sun-Vector(cine.SUN).normalized())
    for material in bpy.data.materials:
        if material.name.startswith('Ingress /') and material.use_nodes:
            node=material.node_tree.nodes.get(earth.SUN_NODE)
            if node:node.inputs[1].default_value=sun
    # Geometry and optical materials are shared with the extraction epoch.
    # A scene-vector offset preserves the original direction in all later shots.
    tree=bpy.data.node_groups[imperial_lights.GROUP]
    if tree.nodes.get('Historical sun at insertion') is None:
        base=next(n for n in tree.nodes if n.type=='GROUP_INPUT').outputs['Direction to Sun']
        targets=[edge.to_socket for edge in base.links]
        shift=tree.nodes.new('ShaderNodeAttribute');shift.attribute_type='VIEW_LAYER'
        shift.attribute_name='ingress_solar_offset';shift.location=(-1530,-900)
        add=tree.nodes.new('ShaderNodeVectorMath');add.operation='ADD'
        add.name=add.label='Historical sun at insertion';add.location=(-1190,-775)
        tree.links.new(base,add.inputs[0]);tree.links.new(shift.outputs['Vector'],add.inputs[1])
        for target in targets:tree.links.new(add.outputs[0],target)


def load_shedding():
    material=bpy.data.materials['Ingress / optically thin annular exhaust']
    tree=material.node_tree
    radiance=next(n for n in tree.nodes if n.label=='Exhaust radiance')
    radiance.inputs[1].default_value=1.62
    if tree.nodes.get('Damaged drive sectors'):return
    xy=next(n for n in tree.nodes if n.label=='Project to transverse plane').outputs[0]
    curb=tree.nodes.new('ShaderNodeTexNoise');curb.location=(-640,-1490)
    curb.label='Offline districts and unequal throttle';curb.inputs['Scale'].default_value=6.2
    curb.inputs['Detail'].default_value=2.1;tree.links.new(xy,curb.inputs['Vector'])
    ramp=tree.nodes.new('ShaderNodeValToRGB');ramp.location=(-370,-1490)
    stops=[(.26,.06),(.41,.14),(.49,.40),(.58,.78),(.72,1)]
    for i,(pos,v) in enumerate(stops):
        p=ramp.color_ramp.elements[i] if i<2 else ramp.color_ramp.elements.new(pos)
        p.position=pos;p.color=(v,v,v,1)
    tree.links.new(curb.outputs['Fac'],ramp.inputs[0])
    shape=tree.nodes.new('ShaderNodeMath');shape.operation='MULTIPLY'
    shape.name=shape.label='Damaged drive sectors';shape.location=(-60,-1310)
    field=radiance.inputs[0].links[0].from_socket
    tree.links.new(field,shape.inputs[0]);tree.links.new(ramp.outputs[0],shape.inputs[1])
    tree.links.new(shape.outputs[0],radiance.inputs[0])
