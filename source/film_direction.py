"""Editable 30 fps negative and four-scene picture edit for the 24-second film.

The historical and present-day stills are the starting points. Only the moving
parts unique to a take are copied. All steel, terrain, cables and vehicle
castings retain links to the master artwork.
"""
from math import radians

import bpy
from mathutils import Matrix, Vector

import cinematography as cine
import eclipse_plate
import ingress_drive
import motion


FPS = 30
FRAMES = 180
MASTER = '05  |  The Devourer · picture edit'
SCENE_NAMES = ('Film 07  |  South polar approach', 'Film 04  |  Atlantic haulage',
               'Film 06  |  The emerging Sun', 'Film 01  |  The captive Earth')
LABELS = ('07 · 南极入环', '04 · 货运上行', '06 · 日缘初露', '01 · 被俘的地球')


def film_format(scene, end_frame):
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.fps, scene.render.fps_base = FPS, 1
    scene.frame_start, scene.frame_end = 1, end_frame


def negative(source, name):
    scene = source.copy()
    scene.name = name
    film_format(scene, FRAMES)
    scene.render.use_sequencer = False
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = .34
    scene.render.filepath = '//work/film_negative/' + name[5:7] + '/####'
    finish = source.compositing_node_group.copy()
    finish.name = 'Negative | ' + name
    scene.compositing_node_group = finish
    for node in finish.nodes:
        if node.type == 'R_LAYERS':
            node.scene = scene
    # The eclipse aureole has resolution-dependent blur. Drivers must read the
    # film negative's size, including when working at proxy resolution.
    if finish.animation_data:
        for fc in finish.animation_data.drivers:
            for var in fc.driver.variables:
                for target in var.targets:
                    if target.id == source:
                        target.id = scene
    scene.frame_set(1)
    return scene


def private_collection(parent, name, label):
    original = parent.children[name]
    local = original.copy()
    local.name = label
    parent.children.unlink(original)
    parent.children.link(local)
    return local


def local_actor(collection, original, label):
    actor = original.copy()
    actor.name = label
    actor.animation_data_clear()
    collection.objects.unlink(original)
    collection.objects.link(actor)
    return actor


def private_rig(scene, group_name, suffix):
    """Copy the few transform objects, preserve all heavy linked mesh data."""
    group = private_collection(scene.collection, group_name, 'Film 07 | ' + suffix)
    originals = tuple(group.objects)
    copies = {o: local_actor(group, o, 'Film 07 | ' + o.name) for o in originals}
    for old, new in copies.items():
        if old.parent in copies:
            new.parent = copies[old.parent]
    return copies


def camera_for(scene, source_name):
    source = bpy.data.objects[source_name]
    cam = source.copy()
    cam.name = 'Camera | ' + scene.name
    cam.data = source.data.copy()
    cam.data.name = cam.name
    cam.animation_data_clear()
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def expose(camera, frame, position, target, bank):
    cine.camera_transform(camera, position, target, bank)
    camera.keyframe_insert(data_path='location', frame=frame, group='Camera carriage')
    camera.keyframe_insert(data_path='rotation_quaternion', frame=frame, group='Optical axis')


def keyed(obj, path, frame, group):
    obj.keyframe_insert(data_path=path, frame=frame, group=group)


def reframe_south_pole(still, shot):
    """Set the release photograph and the matching, independently moving camera."""
    still_cam = still.objects['07  |  South Polar Ingress']
    still.camera = still_cam
    base_hull = still.objects['Ingress / southbound exhaust • ring advances north']
    base_hull.rotation_euler.z = radians(18)
    base_hull.location.z = -8.5
    # These surveyed coordinates are expressed in the *fixed* photographic
    # frame. The animation never parents its camera to the travelling vessel.
    datum = (Matrix.Translation((0,0,-8.5)) @ Matrix.Rotation(radians(18),4,'Z')
             @ Matrix.Rotation(radians(180),4,'X'))
    still_eye, still_aim = (14,-54,47), (-2.8,-4,-4.5)
    still_cam.data.lens = 49
    cine.camera_transform(still_cam, datum @ Vector(still_eye), datum @ Vector(still_aim), 168)
    ingress_drive.load_shedding()
    ingress_drive.southern_sun((still, shot), (-48,15,-20))

    alternative_name = 'Ingress / alternate O · above the northern rim'
    if alternative_name not in still.objects:
        alt = cine.camera(alternative_name, still.collection.children['Ingress / photograph'],
                          (42,-21,11.5), (0,0,-5.25), -7.9, 29.4)
        alt['raster'] = list(still_cam['raster'])

    hull = shot.objects['Film 07 | Ingress / southbound exhaust • ring advances north']
    earth = shot.objects['Film 07 | Ingress / geographic orientation']
    initial_earth_rotation = still.objects['Ingress / geographic orientation'].rotation_euler.z
    cam = shot.camera
    current = shot.frame_current
    cam.data.lens = still_cam.data.lens
    hull.animation_data_clear()
    earth.animation_data_clear()
    cam.animation_data_clear()
    earth.rotation_mode = 'XYZ'
    prefs = bpy.context.preferences.edit
    interpolation = prefs.keyframe_new_interpolation_type
    try:
        # Three camera stations have smoothly matched velocities. Keep spin
        # and translation at a constant physical rate through the shot.
        prefs.keyframe_new_interpolation_type = 'LINEAR'
        for frame, height, turn, earth_turn in ((1,-10.45,13.,-3.), (FRAMES,-8.25,23.,3.8)):
            hull.location.z = height
            hull.rotation_euler.z = radians(turn)
            earth.rotation_euler.z = initial_earth_rotation + radians(earth_turn)
            keyed(hull, 'location', frame, 'Northbound insertion')
            keyed(hull, 'rotation_euler', frame, 'Spin of pressure hull')
            keyed(earth, 'rotation_euler', frame, 'Sidereal motion')
        prefs.keyframe_new_interpolation_type = 'BEZIER'
        for frame, eye, aim, roll in (
            (1,(10,-46,56),(-2.55,-3.55,-4.95),165.6),
            (90,(14,-52.5,48.5),still_aim,168.0),
            (FRAMES,(16,-54,45),(-2.92,-4.25,-4.1),169.4),
        ):
            expose(cam, frame, datum @ Vector(eye), datum @ Vector(aim), roll)
    finally:
        prefs.keyframe_new_interpolation_type = interpolation
    shot.frame_set(current)
    return shot


def south_pole(source):
    shot = negative(source, SCENE_NAMES[0])
    private_rig(shot, 'Ingress / ring and aft propulsion', 'Advancing ring and exhaust')
    private_rig(shot, 'Ingress / Antarctic Earth and weather', 'Earth and cloud envelope')
    camera_for(shot, '07  |  South Polar Ingress')
    reframe_south_pole(source, shot)
    return shot


def atlantic(source):
    shot = negative(source, SCENE_NAMES[1])
    harvest = private_collection(shot.collection, '03 | Harvest · the suspended ocean',
                                 'Film 04 | Atlantic mining')
    traffic = private_collection(harvest, '03.3 | Freight carriers', 'Film 04 | Cable traffic')
    original = traffic.objects['H01 | Pelagic freight carrier']
    hero = local_actor(traffic, original, 'Film 04 | H01 · Atlantic water and ore')
    curve = [Vector(hero[key]) for key in ('path_start','path_handle_1','path_handle_2','path_end')]
    reference_phase = hero['path_factor']
    anchor = motion.bezier(curve, reference_phase)
    direction = motion.tangent(curve, reference_phase)
    # The original may currently be evaluated at a different timeline frame.
    # Recover its orientation at the reference pose from its keyed action.
    original_rotation = original.rotation_quaternion.copy()
    camera = camera_for(shot, '04  |  The Freight Line')
    eye = Vector(cine.PLATES[3][1])
    focus = Vector(cine.PLATES[3][2])
    # Track along the real riser while letting the loaded nose gain screen
    # position. Strands of the stationary armoured rope pass beneath the bogies.
    for frame in (1,46,90,135,FRAMES):
        t = (frame-1)/(FRAMES-1)
        phase = .669 + .035*t
        hero.location = motion.bezier(curve, phase)
        hero.rotation_quaternion = direction.rotation_difference(motion.tangent(curve, phase)) @ original_rotation
        keyed(hero, 'location', frame, 'Working selection on the Atlantic main rope')
        keyed(hero, 'rotation_quaternion', frame, 'Grip alignment')
        offset = hero.location - anchor
        drift = Vector((-.022,.006,.009)).lerp(Vector((.026,-.010,-.004)),t)
        pan = Vector((-.011,.001,.004)).lerp(Vector((.015,-.003,-.002)),t)
        expose(camera, frame, eye+offset+drift, focus+offset+pan, -15.4 + 3.8*t)
    return shot


def second_contact(source):
    shot = negative(source, SCENE_NAMES[2])
    camera = camera_for(shot, '06  |  Second Contact')
    # Cross the tangent ray by just 64 km. The edge of the real, occultable
    # solar disk appears at the moving limb. The ring tracks at a different rate.
    for frame, bearing, impact, distance, target_x, target_y, roll in (
        (1,130.0,6.288,21.62,-5.98,.69,-18.8),
        (90,132.0,6.312,21.37,-5.86,.76,-18.0),
        (FRAMES,134.1,6.352,21.12,-5.74,.83,-17.2),
    ):
        eye, target = eclipse_plate.camera_vectors(cine.SUN,bearing,impact,distance,target_x,target_y)
        expose(camera, frame, eye, target, roll)
    return shot


def captive_earth(source):
    shot = negative(source, SCENE_NAMES[3])
    camera = camera_for(shot, '01  |  The Captive Earth')
    # Pull clear of the continent while orbiting into the principal still's
    # bearing. A slightly wider lens gives the full circumference room in 16:9.
    camera.data.lens = 49.2
    for frame, eye, target, roll in (
        (1,(22.3,-77.0,59.0),(-.5,-1.8,-1.1),-12.3),
        (121,(16.1,-82.6,63.2),(-.08,-1.72,-1.26),-13.85),
        (FRAMES,(15.0,-83.7,64.0),(0,-1.70,-1.30),-14.0),
    ):
        expose(camera, frame, eye, target, roll)
    return shot


def install():
    """Return (edit scene, ordered shot scenes). Local frames run 1 through 180."""
    if MASTER in bpy.data.scenes:
        return bpy.data.scenes[MASTER], tuple(bpy.data.scenes[n] for n in SCENE_NAMES)
    photo = bpy.data.scenes['01  |  Photographs']
    saved_frame = photo.frame_current
    photo.frame_set(1)
    prefs = bpy.context.preferences.edit
    previous = prefs.keyframe_new_interpolation_type
    try:
        prefs.keyframe_new_interpolation_type = 'LINEAR'
        shots = (south_pole(bpy.data.scenes['03  |  South Polar Ingress']),
                 atlantic(photo), second_contact(bpy.data.scenes['04  |  Second Contact']),
                 captive_earth(photo))
    finally:
        prefs.keyframe_new_interpolation_type = previous
        photo.frame_set(saved_frame)
    edit = bpy.data.scenes.new(MASTER)
    film_format(edit, FRAMES*len(shots))
    edit.render.engine = 'CYCLES'
    edit.view_settings.view_transform = photo.view_settings.view_transform
    edit.view_settings.look = photo.view_settings.look
    edit.render.use_sequencer = True
    edit.render.use_compositing = False
    edit.render.filepath = '//work/film_edit/####'
    edit['Camera negatives'] = 'Four independent 30 fps Cycles scenes, 180 frames each.'
    seq = edit.sequence_editor_create()
    for i, (label, source) in enumerate(zip(LABELS, shots)):
        start = 1+i*FRAMES
        source.frame_set(1)
        strip = seq.strips.new_scene(label, source, 1, start)
        strip.scene_camera = source.camera
        strip.scene_input = 'CAMERA'
        edit.timeline_markers.new(label, frame=start)
    edit.frame_set(1)
    return edit, shots
