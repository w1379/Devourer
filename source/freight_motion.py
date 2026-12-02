"""Steady rail speed with a slightly slower, parallel camera carriage."""
from bisect import bisect_left

import bpy
from mathutils import Vector

from motion import bezier, tangent
from opening_revision import run_through_cut


def install(shot):
    if 'freight_km_per_frame' in shot:
        return
    hero = shot.objects['Film 04 | H01 · Atlantic water and ore']
    camera = shot.camera
    knots = [Vector(hero[key]) for key in ('path_start', 'path_handle_1', 'path_handle_2', 'path_end')]
    # An arc-length lookup keeps the carrier's speed independent of Bézier parameterization.
    steps = 512
    mid = .6865
    ts = [mid + .04*(i/steps - .5) for i in range(steps+1)]
    path = [bezier(knots,t) for t in ts]
    distances = [0.]
    for a,b in zip(path, path[1:]):
        distances.append(distances[-1] + (b-a).length)
    shot.frame_set(90)
    axis = tangent(knots, mid)
    rotation = hero.rotation_quaternion.normalized()
    # Align the bogies with the local rail tangent, retaining their bank around the cable.
    rotation = (rotation @ Vector((0,0,1))).rotation_difference(axis) @ rotation
    optical_axis = camera.matrix_world.to_quaternion() @ Vector((0,0,-1))
    lateral = (axis - optical_axis*axis.dot(optical_axis)).normalized()
    speed = 1.0
    samples = []
    for frame in (-12, 1, 23, 46, 68, 90, 112, 135, 158, 180, 193):
        shot.frame_set(frame)
        offset_frames = frame - 90.5
        distance = distances[steps//2] + offset_frames*speed/1000
        i = bisect_left(distances,distance)
        frac = (distance-distances[i-1])/(distances[i]-distances[i-1])
        phase = ts[i-1] + frac*(ts[i]-ts[i-1])
        position = bezier(knots,phase)
        cam_position = (camera.location + position - hero.location
                        - lateral * (.00031*offset_frames))
        alignment = axis.rotation_difference(tangent(knots,phase)) @ rotation
        samples.append((frame,position,alignment,cam_position,camera.rotation_quaternion.normalized()))
    camera.animation_data_clear()
    hero.animation_data_clear()
    prior = samples[0][-1]
    for frame,position,alignment,eye,aim in samples:
        aim.make_compatible(prior)
        prior = aim
        for obj,pos,quat in ((hero,position,alignment),(camera,eye,aim)):
            obj.location = pos
            obj.rotation_quaternion = quat
            obj.keyframe_insert(data_path='location',frame=frame)
            obj.keyframe_insert(data_path='rotation_quaternion',frame=frame)
    for actor in (camera,hero):
        run_through_cut(actor)
    shot['freight_km_per_frame'] = speed
    shot.frame_set(1)
