"""Editable Earth, at 1,000 km per Blender unit. Textures have geographic UVs."""
from pathlib import Path
from math import asin, atan2, cos, pi, radians, sin
import bpy
import numpy as np
from mathutils import Vector

TERRAIN_RADIUS = 6.371
CLOUD_RADIUS = 6.385
ATMOSPHERE_RADIUS = 6.435
TEXTURES = Path(__file__).resolve().parents[1] / "textures" / "Earth"
SUN_NODE = "Planet to sun (world)"
DEFAULT_SUN = (-48, -20, 44)


def _material(name, display):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*display, 1)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def _node(mat, kind, label, xy):
    node = mat.node_tree.nodes.new(kind)
    node.label = label
    node.location = xy
    return node


def _input(mat, value, socket):
    if isinstance(value, bpy.types.NodeSocket):
        mat.node_tree.links.new(value, socket)
    else:
        socket.default_value = value


def _math(mat, op, a, b, label, xy):
    node = _node(mat, 'ShaderNodeMath', label, xy)
    node.operation = op
    _input(mat, a, node.inputs[0])
    _input(mat, b, node.inputs[1])
    return node.outputs[0]


def _ramp(mat, value, points, label, xy):
    node = _node(mat, 'ShaderNodeValToRGB', label, xy)
    node.width = 245
    ramp = node.color_ramp
    ramp.interpolation = 'EASE'
    ramp.elements.remove(ramp.elements[-1])
    for i, (x, y) in enumerate(points):
        element = ramp.elements.new(x) if i else ramp.elements[0]
        element.position = x
        element.color = (y, y, y, 1)
    _input(mat, value, node.inputs['Fac'])
    return node.outputs['Color']


def _tex(mat, filename, noncolor, label, xy):
    tex = _node(mat, 'ShaderNodeTexImage', label, xy)
    tex.width = 260
    img = bpy.data.images.load(str(TEXTURES / filename), check_existing=True)
    if noncolor:
        img.colorspace_settings.name = 'Non-Color'
    if not img.packed_file:
        img.pack()
    tex.image = img
    return tex.outputs['Color']


def _solar_normal(mat, normal, direction, xy):
    dot = _node(mat, 'ShaderNodeVectorMath', 'Solar inclination in world space', xy)
    dot.operation = 'DOT_PRODUCT'
    dot.name = SUN_NODE
    _input(mat, normal, dot.inputs[0])
    _input(mat, Vector(direction).normalized(), dot.inputs[1])
    return dot.outputs['Value']


def set_sun(direction):
    """Align the atmosphere and unlit settlements to a new world-space solar direction."""
    for mat in bpy.data.materials:
        if mat.use_nodes and mat.node_tree:
            dot = mat.node_tree.nodes.get(SUN_NODE)
            if dot:
                dot.inputs[1].default_value = Vector(direction).normalized()


def _western_asia(mat, lowres_day, lowres_sea, lowres_flood):
    """Use geographic UV bounds for the higher-resolution low-orbit camera footprint."""
    uv = _node(mat, 'ShaderNodeTexCoord', 'Geographic UV', (-2250,1030))
    window = _node(mat, 'ShaderNodeMapping', '25–69° E · 16–55° N', (-2060,1030))
    window.inputs['Scale'].default_value = (360/44,180/39,1)
    window.inputs['Location'].default_value = (-205/44,-106/39,0)
    _input(mat, uv.outputs['UV'], window.inputs['Vector'])
    detail = _tex(mat, 'west-asia-500m.jpg', False, '500 m source · western Asia / NASA', (-1840,1250))
    masks = _tex(mat, 'west-asia-shorelines.png', True, 'Regional coastline, floodplain, blend', (-1840,910))
    for node in (detail.node,masks.node):
        node.extension = 'CLIP'
        _input(mat, window.outputs['Vector'], node.inputs['Vector'])
    channels = _node(mat, 'ShaderNodeSeparateColor', 'Regional surface data', (-1520,900))
    _input(mat, masks, channels.inputs[0])
    high_sea, high_flood, blend = channels.outputs[:3]
    result = []
    for low,high,label,y in [(lowres_day,detail,'Regional photomosaic',1190),
                             (lowres_sea,high_sea,'Fine coastline',925),
                             (lowres_flood,high_flood,'Fine inundation',665)]:
        combined = _node(mat, 'ShaderNodeMixRGB', label, (-1200,y))
        _input(mat, blend, combined.inputs[0])
        _input(mat, low, combined.inputs[1])
        _input(mat, high, combined.inputs[2])
        result.append(combined.outputs[0])
    return result


def _terrain(direction):
    mat = _material('Earth | Continental crust, ocean and surviving settlements', (.035, .095, .17))
    day = _tex(mat, 'earth-july.jpg', False, 'July surface · MODIS / Blue Marble', (-980, 530))
    sea = _tex(mat, 'ocean-mask.png', True, 'Coastlines · Natural Earth', (-980, 205))
    inundated = _tex(mat, 'tidal-lowlands.png', True, 'Tidal inundation · GEBCO relief', (-980, 850))
    day, sea, inundated = _western_asia(mat, day, sea, inundated)
    sea_factor = _math(mat, 'MULTIPLY', sea, .53, 'Deep-water scattering', (-645, 450))
    color = _node(mat, 'ShaderNodeMixRGB', 'Blue light returned by the water column', (-415, 540))
    _input(mat, sea_factor, color.inputs[0])
    _input(mat, day, color.inputs[1])
    color.inputs[2].default_value = (.009, .045, .13, 1)
    flood_color = _node(mat, 'ShaderNodeMixRGB', 'Brackish floodwater over the continental plains', (-120, 685))
    _input(mat, inundated, flood_color.inputs[0])
    _input(mat, color.outputs[0], flood_color.inputs[1])
    flood_color.inputs[2].default_value = (.022, .067, .074, 1)
    wet = _math(mat, 'MAXIMUM', sea, inundated, 'Extent of tidal water', (-845, 30))
    land_rough = _math(mat, 'MULTIPLY', wet, -.49, 'Sea and land gloss', (-645, 210))
    rough = _math(mat, 'ADD', land_rough, .78, 'Ocean wave slope distribution', (-420, 220))
    geo = _node(mat, 'ShaderNodeNewGeometry', 'Local horizon', (-980, -210))
    solar = _solar_normal(mat, geo.outputs['Normal'], direction, (-720, -155))
    darkness = _math(mat, 'MULTIPLY', solar, -1, 'Below horizon', (-505, -150))
    night = _ramp(mat, darkness, [(0, 0), (.18, 1)], 'Civil twilight', (-290, -130))
    city = _tex(mat, 'inland-night.png', True, 'VIIRS · reduced coastal population', (-480, -415))
    lit = _math(mat, 'MULTIPLY', city, night, 'Only night-facing lights', (35, -170))
    quiet = _math(mat, 'MULTIPLY', lit, .37, 'Dim surviving settlements', (235, -180))
    ground = _node(mat, 'ShaderNodeBsdfPrincipled', 'Airless surface response', (470, 510))
    _input(mat, flood_color.outputs[0], ground.inputs['Base Color'])
    _input(mat, rough, ground.inputs['Roughness'])
    ground.inputs['IOR'].default_value = 1.333
    ground.inputs['Emission Color'].default_value = (1, .70, .38, 1)
    _input(mat, quiet, ground.inputs['Emission Strength'])
    out = _node(mat, 'ShaderNodeOutputMaterial', 'Lithosphere', (800, 510))
    _input(mat, ground.outputs[0], out.inputs['Surface'])
    return mat


def _clouds():
    mat = _material('Earth | Tropospheric weather systems', (.81, .84, .87))
    weather = _tex(mat, 'clouds.jpg', True, 'Earth Clouds · Solar System Scope', (-850, 325))
    coverage = _ramp(mat, weather, [(0, 0), (.095, .018), (.26, .11), (.49, .48), (.75, .83), (1, 1)], 'Cloud optical coverage', (-490, 290))
    bump = _node(mat, 'ShaderNodeBump', 'Convective relief', (-465, 50))
    bump.inputs['Strength'].default_value = .22
    bump.inputs['Distance'].default_value = .007
    _input(mat, weather, bump.inputs['Height'])
    water = _node(mat, 'ShaderNodeBsdfDiffuse', 'Sunlit water droplets', (-155, 80))
    water.inputs['Color'].default_value = (.92, .95, 1, 1)
    water.inputs['Roughness'].default_value = .3
    _input(mat, bump.outputs[0], water.inputs['Normal'])
    air = _node(mat, 'ShaderNodeBsdfTransparent', 'Clear intervals', (-155, -120))
    mix = _node(mat, 'ShaderNodeMixShader', 'Patchy cloud deck', (120, 240))
    _input(mat, coverage, mix.inputs[0])
    _input(mat, air.outputs[0], mix.inputs[1])
    _input(mat, water.outputs[0], mix.inputs[2])
    out = _node(mat, 'ShaderNodeOutputMaterial', 'Cloud tops', (355, 240))
    _input(mat, mix.outputs[0], out.inputs['Surface'])
    return mat


def _atmosphere(direction):
    mat = _material('Earth | Daylight atmospheric scattering', (.10, .34, .78))
    geo = _node(mat, 'ShaderNodeNewGeometry', 'Outward horizon and sightline', (-1060, 370))
    incidence = _node(mat, 'ShaderNodeVectorMath', 'Cosine to the viewer', (-785, 470))
    incidence.operation = 'DOT_PRODUCT'
    _input(mat, geo.outputs['Incoming'], incidence.inputs[0])
    _input(mat, geo.outputs['Normal'], incidence.inputs[1])
    angle = _math(mat, 'ABSOLUTE', incidence.outputs['Value'], 0, 'Impact parameter', (-575, 480))
    falloff = _ramp(mat, angle, [(0,0), (.045,.002), (.077,.024), (.102,.15), (.128,.54), (.146,.63), (.175,.46), (.22,.32), (.32,.205), (.5,.12), (1,.046)], 'Tangent column through the atmosphere', (-355, 510))
    solar = _solar_normal(mat, geo.outputs['Normal'], direction, (-785, 75))
    lift = _math(mat, 'ADD', solar, .13, 'Refracted terminator', (-575, 90))
    day = _ramp(mat, lift, [(0,0), (.13,.055), (.30,.41), (.65,.85), (1,1)], 'Daylight scattering fraction', (-355, 125))
    window = _math(mat, 'MULTIPLY', falloff, day, 'Lit atmospheric column', (-20, 420))
    front = _math(mat, 'SUBTRACT', 1, geo.outputs['Backfacing'], 'Near hemisphere only', (-290, -155))
    amount = _math(mat, 'MULTIPLY', window, front, 'Integrated single scatter', (185, 420))
    troposphere = _ramp(mat, angle, [(.085, 0), (.14,.24), (.27,1)], 'Lower atmosphere path', (-355, 750))
    air_color = _node(mat, 'ShaderNodeMixRGB', 'Blue stratosphere into humid aerosol haze', (0,735))
    _input(mat, troposphere, air_color.inputs[0])
    air_color.inputs[1].default_value = (.092,.36,.89,1)
    air_color.inputs[2].default_value = (.26,.43,.68,1)
    blue = _node(mat, 'ShaderNodeEmission', 'Short-wave scattered sunlight', (400, 525))
    _input(mat, air_color.outputs[0], blue.inputs['Color'])
    _input(mat, amount, blue.inputs['Strength'])
    extinction = _node(mat, 'ShaderNodeMixRGB', 'Optical extinction along distant lowland sightlines', (400, 160))
    _input(mat, amount, extinction.inputs[0])
    extinction.inputs[1].default_value = (1,1,1,1)
    extinction.inputs[2].default_value = (.49,.56,.65,1)
    through = _node(mat, 'ShaderNodeBsdfTransparent', 'Transmitted space and surface', (655, 190))
    _input(mat, extinction.outputs[0], through.inputs['Color'])
    add = _node(mat, 'ShaderNodeAddShader', 'Scattered radiance along the sightline', (650, 415))
    _input(mat, through.outputs[0], add.inputs[0])
    _input(mat, blue.outputs[0], add.inputs[1])
    out = _node(mat, 'ShaderNodeOutputMaterial', 'Atmosphere', (890,415))
    _input(mat, add.outputs[0], out.inputs['Surface'])
    return mat


def _synoptic_system(collection, rig, name, filename, center, extent, rotation, top):
    """Drape a local storm on the globe, retaining real geometric cloud-top relief."""
    mat = _material('Earth weather | ' + name, (.8, .85, .92))
    texture = _tex(mat, filename, True, 'MODIS reflectance / opacity / cloud-top profile', (-760,220))
    channels = _node(mat, 'ShaderNodeSeparateColor', 'Weather plate channels', (-420,220))
    _input(mat, texture, channels.inputs[0])
    brightness, optical_depth, elevation = channels.outputs[:3]
    dye = _node(mat, 'ShaderNodeMixRGB', 'Depth inside the cloud deck', (-150,400))
    _input(mat, brightness, dye.inputs[0])
    dye.inputs[1].default_value = (.29,.33,.40,1)
    dye.inputs[2].default_value = (.975,.985,1,1)
    bump = _node(mat, 'ShaderNodeBump', 'Sub-grid cloudlets', (-140,115))
    bump.inputs['Strength'].default_value = .26
    bump.inputs['Distance'].default_value = .0018
    _input(mat, elevation, bump.inputs['Height'])
    dense = _node(mat, 'ShaderNodeBsdfDiffuse', 'Illuminated cloud top', (100,415))
    _input(mat, dye.outputs[0], dense.inputs['Color'])
    dense.inputs['Roughness'].default_value = .47
    _input(mat, bump.outputs[0], dense.inputs['Normal'])
    clear = _node(mat, 'ShaderNodeBsdfTransparent', 'Gaps through the deck', (100,205))
    mix = _node(mat, 'ShaderNodeMixShader', 'Optical depth of the storm', (355,410))
    _input(mat, optical_depth, mix.inputs[0])
    _input(mat, clear.outputs[0], mix.inputs[1])
    _input(mat, dense.outputs[0], mix.inputs[2])
    out = _node(mat, 'ShaderNodeOutputMaterial', 'Cloud field', (615,410))
    _input(mat, mix.outputs[0], out.inputs['Surface'])

    image = texture.node.image
    width, height = image.size
    rgba = np.empty(width * height * 4, dtype='float32')
    image.pixels.foreach_get(rgba)
    rgba = rgba.reshape(height,width,4)
    n = 215
    axis = np.linspace(0,1,n,dtype='float32')
    u,v = np.meshgrid(axis,axis)
    samples = rgba[(v*(height-1)).astype(int),(u*(width-1)).astype(int)]
    del rgba
    altitude = .002 + top * samples[:,:,2]
    longitude, latitude = map(radians, center)
    bearing = radians(rotation)
    east = np.array([-sin(longitude),cos(longitude),0])
    north = np.array([-sin(latitude)*cos(longitude),-sin(latitude)*sin(longitude),cos(latitude)])
    radial = np.array([cos(latitude)*cos(longitude),cos(latitude)*sin(longitude),sin(latitude)])
    x = (u-.5) * extent[0]
    y = (v-.5) * extent[1]
    displacement_east = x * cos(bearing) - y * sin(bearing)
    displacement_north = x * sin(bearing) + y * cos(bearing)
    coords = TERRAIN_RADIUS*radial + displacement_east[:,:,None]*east + displacement_north[:,:,None]*north
    coords *= ((TERRAIN_RADIUS+altitude)/np.linalg.norm(coords,axis=2))[:,:,None]
    opacity = samples[:,:,1]
    ys,xs = np.nonzero(np.maximum.reduce([opacity[:-1,:-1],opacity[1:,:-1],
                                         opacity[1:,1:],opacity[:-1,1:]])>.0008)
    ids = ys*n+xs
    faces = np.stack((ids,ids+1,ids+1+n,ids+n),axis=1)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(coords.reshape(-1,3).tolist(), [], faces.tolist())
    mesh.update()
    mesh.polygons.foreach_set('use_smooth', np.ones(len(faces),dtype=bool))
    uv = mesh.uv_layers.new(name='Local satellite swath')
    texcoord = np.stack((u.ravel(),v.ravel()),axis=1)
    uv.data.foreach_set('uv',texcoord[faces].reshape(-1))
    obj = bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    obj.parent = rig
    obj.data.materials.append(mat)
    obj['altitude_km'] = '2 to %.1f km' % ((.002 + top)*1000)
    return obj


def _sphere(collection, rig, radius, mat, name, template=None):
    if template is None:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=TERRAIN_RADIUS)
        sphere = bpy.context.object
        mesh = sphere.data
        mesh.name = 'Geographic ellipsoid | equirectangular coordinates'
        for old in list(sphere.users_collection):
            old.objects.unlink(sphere)
        collection.objects.link(sphere)
        # Longitude is measured counterclockwise from local +X. Poles have a
        # different UV at each adjacent face so meridians meet cleanly.
        uv = mesh.uv_layers.active
        uv.name = 'Longitude, latitude'
        coords = []
        for vert in mesh.vertices:
            v = vert.co.normalized()
            coords.append(((atan2(v.y, v.x)/(2*pi) + .5) % 1, asin(max(-1,min(1,v.z)))/pi + .5))
        for face in mesh.polygons:
            face.use_smooth = True
            local = [coords[i] for i in face.vertices]
            non_poles = [u for u, v in local if .00001 < v < .99999]
            crosses = max(non_poles) - min(non_poles) > .5
            us = [u + (1 if crosses and u < .5 else 0) for u,v in local]
            mid = sum(u + (1 if crosses and u < .5 else 0) for u in non_poles)/len(non_poles)
            for j, (u, v) in enumerate(local):
                uv.data[face.loop_start+j].uv = (us[j] if .00001 < v < .99999 else mid, v)
        mesh.materials.append(mat)
    else:
        sphere = bpy.data.objects.new(name, template.data)
        collection.objects.link(sphere)
        sphere.scale = (radius/TERRAIN_RADIUS,) * 3
    sphere.name = name
    sphere.parent = rig
    sphere.material_slots[0].link = 'OBJECT'
    sphere.material_slots[0].material = mat
    return sphere


def build(sun_direction=DEFAULT_SUN, prime_meridian=-107.0):
    """Build Earth and return the geography control. Angle is measured from world +X."""
    credits = bpy.data.texts.get('Earth | Texture credits') or bpy.data.texts.new('Earth | Texture credits')
    credits.clear()
    credits.write(Path(__file__).with_name('earth-credits.md').read_text(encoding='utf-8-sig'))
    collection = bpy.data.collections.new('EARTH | Surface, clouds and atmosphere')
    bpy.context.scene.collection.children.link(collection)
    rig = bpy.data.objects.new('Earth | Geographic orientation', None)
    collection.objects.link(rig)
    rig.empty_display_size = .72
    rig.rotation_euler[2] = radians(prime_meridian)
    rig['scale'] = '1 Blender unit = 1,000 km'
    rig['epoch'] = 'Early active extraction, after the great tides'
    ground = _sphere(collection, rig, TERRAIN_RADIUS, _terrain(sun_direction), 'Earth | Ocean and continents')
    clouds = _sphere(collection, rig, CLOUD_RADIUS, _clouds(), 'Earth | Clouds at 14 km', ground)
    air = _sphere(collection, rig, ATMOSPHERE_RADIUS, _atmosphere(sun_direction), 'Earth | Optical atmosphere', ground)
    _synoptic_system(collection, rig, 'Caspian | Frontal cloud streets', 'caspian-front.png',
                     (50.1,42.1), (1.60,1.14), -37, .0125)
    _synoptic_system(collection, rig, 'Persian Gulf | Tidal cyclone', 'gulf-cyclone.png',
                     (49.8,27.2), (1.42,1.36), 14, .0165)
    _synoptic_system(collection, rig, 'Red Sea | Broken cumulus bands', 'arabian-rainbands.png',
                     (37.3,25.7), (1.52,.79), -54, .0065)
    for ray in ('shadow', 'diffuse', 'glossy', 'transmission', 'volume_scatter'):
        setattr(air, 'visible_' + ray, False)
    # The shell's effective scatter is analytic and only evaluated for camera rays.
    air.display_type = 'WIRE'
    clouds.display_type = 'WIRE'
    return rig
