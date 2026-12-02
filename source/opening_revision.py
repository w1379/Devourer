"""Continuous approach and freight motion for the approved 24-second cut."""
from math import radians

import bpy
from mathutils import Vector

from film_direction import SCENE_NAMES


def run_through_cut(actor):
    anim = actor.animation_data
    curves = anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
    for curve in curves:
        curve.extrapolation = 'LINEAR'
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
        curve.update()


def lengthen_exhaust(shot):
    plume = shot.objects['Film 07 | Annular drive / resolved blue plasma sheet']
    # Keep the throat precisely on the existing casting; scale downstream only.
    plume.data = plume.data.copy()
    plume.data.name = 'Film 07 | Expanded axial exhaust envelope'
    throat = min(v.co.z for v in plume.data.vertices)
    for v in plume.data.vertices:
        v.co.z = throat + (v.co.z - throat) * 1.65
    plume.data.update()
    mat = plume.material_slots[0].material.copy()
    mat.name = 'Film 07 | Individual drive banks in vacuum'
    plume.material_slots[0].material = mat
    nodes = {n.label: n for n in mat.node_tree.nodes if n.label}
    nodes['Exhaust radiance'].inputs[1].default_value = 2.55
    ramp = nodes['Ion recombination'].color_ramp.elements
    for stop, (pos, value) in zip(list(ramp), ((0,.95),(.07,1),(.25,.79),(.48,.42),(.76,.12),(1,0))):
        stop.position = pos
        stop.color = (value, value, value, 1)
    # Deep notches between banks separate the pale roots and the cobalt gas.
    sector = nodes['Independent thrust sectors']
    sector.inputs[0].default_value = .61
    sector.inputs[1].links[0].from_node.inputs[1].default_value = .39
    nodes['Elongated exhaust filaments'].inputs[1].default_value = (164,164,2.4)


def approach(shot):
    hull = shot.objects['Film 07 | Ingress / southbound exhaust • ring advances north']
    earth = shot.objects['Film 07 | Ingress / geographic orientation']
    # Sample 00:03.000 of the first release before replacing its camera action.
    shot.frame_set(91)
    shot.view_layers[0].update()
    cam = shot.camera
    eye = cam.location.copy()
    orientation = cam.matrix_world.to_quaternion()
    forward = orientation @ Vector((0,0,-1))
    start_height = hull.location.z
    phase = hull.rotation_euler.z
    spin = earth.rotation_euler.z
    for obj in (hull, earth, cam):
        obj.animation_data_clear()
    cam.rotation_quaternion = orientation
    # Keep the original optical axis the whole time. The observer coasts with
    # part of the ring's northward velocity; Earth rises visibly into its bore.
    travel = 4.4
    for frame in (-9, 190):
        t = (frame-1)/179
        hull.location.z = start_height + travel*t
        hull.rotation_euler.z = phase + radians(1.7*t)
        earth.rotation_euler.z = spin + radians(.92*t)
        cam.location = eye + (Vector((0,0,travel*.62)) + forward*1.25)*t
        cam.keyframe_insert(data_path='location',frame=frame)
        hull.keyframe_insert(data_path='location', index=2, frame=frame)
        hull.keyframe_insert(data_path='rotation_euler', index=2, frame=frame)
        earth.keyframe_insert(data_path='rotation_euler', index=2, frame=frame)
    run_through_cut(hull)
    run_through_cut(earth)
    run_through_cut(cam)
    shot.frame_set(1)


def freight(shot):
    hero = shot.objects['Film 04 | H01 · Atlantic water and ore']
    for obj in (shot.camera, hero):
        run_through_cut(obj)
    shot.frame_set(1)


def install():
    previous = bpy.context.window.scene
    try:
        south, cargo = (bpy.data.scenes[n] for n in SCENE_NAMES[:2])
        bpy.context.window.scene = south
        if not south.get('Opening revision 2'):
            approach(south)
            lengthen_exhaust(south)
            south['Opening revision 2'] = 'Original frame 91 entrance; continuous polar insertion.'
        bpy.context.window.scene = cargo
        freight(cargo)
    finally:
        bpy.context.window.scene = previous
