"""Lighting, optical finish and cameras for the Devourer set. Units in megametres."""
from pathlib import Path
from math import radians
import bpy
from mathutils import Vector, Quaternion

ROOT = Path(__file__).resolve().parent.parent
SUN = (-48, -20, 44)
FPS = 24


def collection(name):
    result = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(result)
    return result


def camera_transform(camera, position, aim, roll):
    camera.location = position
    pointing = (Vector(aim) - Vector(position)).to_track_quat('-Z', 'Y')
    camera.rotation_mode = 'QUATERNION'
    camera.rotation_quaternion = pointing @ Quaternion((0, 0, 1), radians(roll))


def camera(name, group, position, aim, roll, lens):
    optics = bpy.data.cameras.new(name)
    optics.lens = lens
    optics.sensor_width = 36
    optics.clip_start = 0.002
    optics.clip_end = 1500
    optics.passepartout_alpha = 1.0
    obj = bpy.data.objects.new(name, optics)
    group.objects.link(obj)
    camera_transform(obj, position, aim, roll)
    return obj


def lighting(scene):
    rig = collection('04   |   Solar illumination')
    lamp = bpy.data.lights.new('Sun  /  photosphere', 'SUN')
    lamp.energy = 3.45
    lamp.angle = radians(0.53)
    lamp.color = (1.0, 0.946, 0.86)
    emitter = bpy.data.objects.new('Sun  /  0.53 degree disc', lamp)
    rig.objects.link(emitter)
    emitter.location = SUN
    emitter.rotation_euler = (-Vector(SUN)).to_track_quat('-Z', 'Y').to_euler()

    world = bpy.data.worlds.new('Sidereal sphere  /  Hipparcos · Tycho · UCAC3')
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()

    def new(kind, label, x, y):
        node = tree.nodes.new(kind)
        node.label, node.location = label, (x, y)
        return node
    link = tree.links.new
    texcoord = new('ShaderNodeTexCoord', 'Celestial reference', -840, 120)
    mapping = new('ShaderNodeMapping', 'Sky orientation', -630, 120)
    mapping.inputs['Rotation'].default_value = (0.32, -0.8, 1.72)
    link(texcoord.outputs['Generated'], mapping.inputs['Vector'])
    sky = new('ShaderNodeTexEnvironment', 'NASA · Deep Star Maps 2020', -410, 120)
    sky.image = bpy.data.images.load(str(ROOT / 'textures/NASA_Deep_Star_Maps_8k.exr'), check_existing=True)
    link(mapping.outputs['Vector'], sky.inputs['Vector'])
    gate = new('ShaderNodeGamma', 'Photographic star exposure', -160, 130)
    gate.inputs[1].default_value = 1.20
    link(sky.outputs['Color'], gate.inputs[0])
    sky_bg = new('ShaderNodeBackground', 'Sky negative', 50, 120)
    sky_bg.inputs['Strength'].default_value = 0.46
    link(gate.outputs[0], sky_bg.inputs['Color'])

    fill = new('ShaderNodeBackground', 'Diffuse exposure floor · cold reflected light', 50, -100)
    fill.inputs['Color'].default_value = (0.22, 0.32, 0.49, 1)
    fill.inputs['Strength'].default_value = 0.22
    path = new('ShaderNodeLightPath', 'Sky visibility', 40, 390)
    mix = new('ShaderNodeMixShader', 'Photographic sky / indirect light', 310, 210)
    link(path.outputs['Is Camera Ray'], mix.inputs[0])
    link(fill.outputs[0], mix.inputs[1])
    link(sky_bg.outputs[0], mix.inputs[2])
    output = new('ShaderNodeOutputWorld', 'World', 550, 210)
    link(mix.outputs[0], output.inputs['Surface'])
    solar_disc(world)


def solar_disc(world):
    """A visible photosphere occupies the same angle and direction as the Sun lamp."""
    tree=world.node_tree
    link=tree.links.new
    def node(kind,label,xy):
        n=tree.nodes.new(kind)
        n.location,n.label=xy,label
        return n
    coords=next(n for n in tree.nodes if n.type=='TEX_COORD')
    disk=node('ShaderNodeVectorMath','Angle from true Sun',(-630,630))
    disk.operation='DOT_PRODUCT'
    link(coords.outputs['Generated'],disk.inputs[0])
    disk.inputs[1].default_value=Vector(SUN).normalized()
    edge=node('ShaderNodeMapRange','0.53 degree photosphere',(-370,630))
    edge.clamp=True
    edge.inputs['From Min'].default_value=.9999873
    edge.inputs['From Max'].default_value=.9999900
    link(disk.outputs['Value'],edge.inputs['Value'])
    sun=node('ShaderNodeBackground','Solar disk in the camera negative',(-70,720))
    sun.inputs['Color'].default_value=(1,.92,.77,1)
    sun.inputs['Strength'].default_value=75
    disk_mix=node('ShaderNodeMixShader','Occultable solar disk',(160,610))
    bg=next(n for n in tree.nodes if n.label=='Sky negative')
    mix=next(n for n in tree.nodes if n.label=='Photographic sky / indirect light')
    link(edge.outputs[0],disk_mix.inputs[0])
    link(bg.outputs[0],disk_mix.inputs[1])
    link(sun.outputs[0],disk_mix.inputs[2])
    link(disk_mix.outputs[0],mix.inputs[2])


def optical_finish(scene):
    group = bpy.data.node_groups.new('Photochemical finish  /  practical halation', 'CompositorNodeTree')
    group.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    scene.compositing_node_group = group
    raw = group.nodes.new('CompositorNodeRLayers')
    raw.location = (0, 0)
    glare = group.nodes.new('CompositorNodeGlare')
    glare.location = (260, 0)
    glare.label = 'Tight bloom on high-energy speculars and beacons'
    glare.inputs['Type'].default_value = 'Fog Glow'
    glare.inputs['Quality'].default_value = 'High'
    glare.inputs['Threshold'].default_value = 1.35
    glare.inputs['Size'].default_value = 0.35
    glare.inputs['Strength'].default_value = 0.16
    out = group.nodes.new('NodeGroupOutput')
    out.location = (550, 0)
    group.links.new(raw.outputs['Image'], glare.inputs['Image'])
    group.links.new(glare.outputs['Image'], out.inputs['Image'])


# Name, sensor position, optical axis target, bank angle, focal length, final raster.
PLATES = [
    ('01  |  The Captive Earth', (15,-82,63), (0,-1.7,-1.3), -14, 59, (6144,3996)),
    ('02  |  The Sounding', (11.44149,-23.45852,9.07), (6.74096,3.28778,-1.25), 132, 17.6, (4096,2240)),
    ('03  |  Tidal Limit', (2.32353,-5.75093,3.02520), (10.14014,.29560,4.55488), -55.463, 20, (4096,2160)),
    ('04  |  The Freight Line', (.981568,-11.816958,.784993), (1.050531,-11.667777,.757534), -14, 20, (4096,2048)),
    ('05  |  Night Shift', (30,19,10), (-3.2,0,0.7), -8, 32, (4096,2160)),
]
UNDERWORLD = ('08  |  Under the Iron Sky', (-20.8402233,-3.3007672,-7.55),
              (-1.0950413,6.9138184,.55), 8, 15.8, (4096,2160))
RIFT = ('09  |  The Broken Levant', (3.331791,-7.483326,5.735765),
        (1.923952,-5.286015,2.991003), 130.2767, 65, (4096,1944))
AFAR = ('10  |  The Afar Fracture', (1.7941222,-10.2034806,.4281249),
        (2.5235948,-5.9818187,1.0851777), -45.7613094, 32.9379183, (4096,2150))


def setup_cameras(scene):
    plates = collection('05   |   Photographs')
    for name, pos, aim, roll, lens, raster in [*PLATES,UNDERWORLD,RIFT,AFAR]:
        obj = camera(name, plates, pos, aim, roll, lens)
        obj['raster'] = list(raster)
    scene.camera = bpy.data.objects[PLATES[0][0]]
    scene.render.resolution_x, scene.render.resolution_y = PLATES[0][-1]


def build():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.max_bounces = 6
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 12
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '16'
    scene.render.film_transparent = False
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1e6
    scene.unit_settings.length_unit = 'KILOMETERS'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    lighting(scene)
    optical_finish(scene)
    setup_cameras(scene)
    return scene
