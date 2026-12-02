"""Celestial pinpoints and the photographic exposure of terrestrial melt at eclipse."""

import bpy


STAR_GROUP = 'Sidereal sky | Unresolved field stars'
THERMAL_PROP = 'eclipse_melt_lift'
ECLIPSE = '04  |  Second Contact'


def labelled(tree, label):
    return next(n for n in tree.nodes if n.label == label)


def new_node(tree, kind, label, location):
    node = tree.nodes.new(kind)
    node.location, node.label = location, label
    return node


def stops(node, values):
    ramp = node.color_ramp
    ramp.elements.remove(ramp.elements[-1])
    for i, (position, rgb) in enumerate(values):
        item = ramp.elements.new(position) if i else ramp.elements[0]
        item.position = position
        item.color = (*rgb, 1)
    ramp.interpolation = 'EASE'


def field_stars():
    existing = bpy.data.node_groups.get(STAR_GROUP)
    if existing:
        return existing
    tree = bpy.data.node_groups.new(STAR_GROUP, 'ShaderNodeTree')
    tree.interface.new_socket(name='Sky direction', in_out='INPUT', socket_type='NodeSocketVector')
    tree.interface.new_socket(name='Starlight', in_out='OUTPUT', socket_type='NodeSocketColor')
    start = new_node(tree, 'NodeGroupInput', 'Fixed celestial direction', (-790, 120))
    unit = new_node(tree, 'ShaderNodeVectorMath', 'Unit celestial sphere', (-600, 120))
    unit.operation = 'NORMALIZE'
    tree.links.new(start.outputs['Sky direction'], unit.inputs[0])

    # The unit sphere cuts through a 3D scattered field. Grazing intersections
    # naturally give many dim small stars and very few bright on-axis cores.
    cells = new_node(tree, 'ShaderNodeTexVoronoi', 'Unresolved stellar images', (-390, 110))
    cells.voronoi_dimensions = '3D'
    cells.feature = 'F1'
    cells.distance = 'EUCLIDEAN'
    cells.inputs['Scale'].default_value = 57.3
    tree.links.new(unit.outputs['Vector'], cells.inputs['Vector'])

    profile = new_node(tree, 'ShaderNodeValToRGB', 'Optical core and weak shoulder', (-135, 210))
    stops(profile, [
        (0.000, (1, 1, 1)), (0.032, (.73,) * 3), (0.061, (.23,) * 3),
        (0.082, (.045,) * 3), (0.108, (0, 0, 0)),
    ])
    tree.links.new(cells.outputs['Distance'], profile.inputs[0])
    random = new_node(tree, 'ShaderNodeSeparateColor', 'Stellar colour class', (-140, -65))
    random.mode = 'RGB'
    tree.links.new(cells.outputs['Color'], random.inputs['Color'])
    colour = new_node(tree, 'ShaderNodeValToRGB', 'Reflector bandpass and colour temperatures', (65, -110))
    stops(colour, [
        (0.00, (.15, .18, .25)), (.25, (.22, .27, .35)), (.47, (.33, .35, .38)),
        (.70, (.37, .35, .30)), (.88, (.44, .33, .24)), (1.00, (.55, .44, .34)),
    ])
    tree.links.new(random.outputs['Red'], colour.inputs[0])
    shaped = new_node(tree, 'ShaderNodeMixRGB', 'Polychromatic point spread', (330, 110))
    shaped.blend_type = 'MULTIPLY'
    shaped.inputs[0].default_value = 1.
    tree.links.new(profile.outputs['Color'], shaped.inputs[1])
    tree.links.new(colour.outputs['Color'], shaped.inputs[2])
    out = new_node(tree, 'NodeGroupOutput', 'Radiance', (550, 110))
    tree.links.new(shaped.outputs[0], out.inputs[0])
    return tree


def enrich_world(world):
    tree = world.node_tree
    bg = labelled(tree, 'Sky negative')
    if bg.inputs['Color'].is_linked and bg.inputs['Color'].links[0].from_node.label == 'Survey and faint field stars':
        return
    survey = bg.inputs['Color'].links[0].from_socket
    gate = labelled(tree, 'Photographic star exposure')
    gate.inputs[1].default_value = 1.14
    bg.inputs['Strength'].default_value = .295
    mapping = labelled(tree, 'Sky orientation')
    field = new_node(tree, 'ShaderNodeGroup', 'Additional faint field stars', (-390, -310))
    field.node_tree = field_stars()
    tree.links.new(mapping.outputs['Vector'], field.inputs['Sky direction'])
    blend = new_node(tree, 'ShaderNodeMixRGB', 'Survey and faint field stars', (-105, -140))
    blend.blend_type = 'ADD'
    blend.inputs[0].default_value = 1.
    tree.links.new(survey, blend.inputs[1])
    tree.links.new(field.outputs['Starlight'], blend.inputs[2])
    tree.links.new(blend.outputs[0], bg.inputs['Color'])


def expose_melt(scene):
    ground = scene.objects['Earth | Ocean and continents']
    tree = ground.material_slots[0].material.node_tree
    scene[THERMAL_PROP] = .38
    scene.id_properties_ui(THERMAL_PROP).update(
        description='Additional radiance of the exposed terrestrial melt for this photograph',
        min=0., max=2., soft_max=.8)
    emission = labelled(tree, 'Molten rock radiance')
    strength = emission.inputs['Strength']
    if strength.links[0].from_node.label == 'Thermal exposure at second contact':
        return
    original = strength.links[0].from_socket
    attr = new_node(tree, 'ShaderNodeAttribute', 'Melt exposure from the current scene', (-650, -5480))
    attr.attribute_type = 'VIEW_LAYER'
    attr.attribute_name = THERMAL_PROP
    gain = new_node(tree, 'ShaderNodeMath', 'Unity outside the eclipse exposure', (-425, -5480))
    gain.operation = 'ADD'
    gain.inputs[1].default_value = 1.
    tree.links.new(attr.outputs['Fac'], gain.inputs[0])
    apply_gain = new_node(tree, 'ShaderNodeMath', 'Thermal exposure at second contact', (-190, -5180))
    apply_gain.operation = 'MULTIPLY'
    tree.links.new(original, apply_gain.inputs[0])
    tree.links.new(gain.outputs[0], apply_gain.inputs[1])
    tree.links.new(apply_gain.outputs[0], strength)


def apply(scenes=None):
    """Run before copying the four film scenes; the 06 scene carries its own gain."""
    scenes = list(bpy.data.scenes if scenes is None else scenes)
    worlds = {s.world for s in scenes if s.world and s.world.use_nodes}
    for world in worlds:
        if any(n.label == 'Sky negative' for n in world.node_tree.nodes):
            enrich_world(world)
    eclipse = next((s for s in scenes if s.name == ECLIPSE), None)
    if eclipse:
        expose_melt(eclipse)
