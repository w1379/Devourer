"""Four native animated cameras and editable cubic-path carrier traffic."""
from math import sin,cos,radians,degrees,atan2,tan
import bpy
from mathutils import Vector
import cinematography as cine

LENGTH = 504


def bezier(p, t):
    s = 1-t
    return s*s*s*p[0] + 3*s*s*t*p[1] + 3*s*t*t*p[2] + t*t*t*p[3]


def tangent(p,t):
    s = 1-t
    return (s*s*(p[1]-p[0]) + 2*s*t*(p[2]-p[1]) + t*t*(p[3]-p[2])).normalized()


def animate_traffic():
    hero_offsets = {}
    for obj in list(bpy.data.objects):
        if 'path_factor' not in obj:
            continue
        p=[Vector(obj[k]) for k in ('path_start','path_handle_1','path_handle_2','path_end')]
        t = obj['path_factor']
        ascending = obj.name.startswith('H01') or sum(map(ord,obj.name))%4 != 0
        travel = (.063 if ascending else -.045) / (p[3]-p[0]).length
        reference=obj.rotation_quaternion.copy()
        for f in (1,127,246,328,LENGTH):
            phase=t+(f-1)/(LENGTH-1)*travel
            obj.location=bezier(p,phase)
            obj.rotation_quaternion=tangent(p,t).rotation_difference(tangent(p,phase)) @ reference
            obj.keyframe_insert(data_path='location',frame=f,group='Low gravity transit')
            obj.keyframe_insert(data_path='rotation_quaternion',frame=f,group='Low gravity transit')
            if obj.name.startswith('H01'):
                hero_offsets[f]=obj.location-bezier(p,t)
    return hero_offsets


def horizon(azimuth, latitude, radius, bearing, dip, bank):
    az,la,be=map(radians,(azimuth,latitude,bearing))
    up=Vector((cos(la)*cos(az),cos(la)*sin(az),sin(la)))
    north=Vector((-sin(la)*cos(az),-sin(la)*sin(az),cos(la)))
    east=Vector((-sin(az),cos(az),0))
    forward=cos(be)*north+sin(be)*east-tan(radians(dip))*up
    position=radius*up
    screenup=forward.to_track_quat('-Z','Y').inverted() @ up
    return position,position+12*forward,degrees(atan2(-screenup.x,screenup.y))+bank


def take(scene,coll,name,lens,positions):
    first,pos,aim,roll=positions[0]
    cam=cine.camera(name,coll,pos,aim,roll,lens)
    for frame,pos,aim,roll in positions:
        cine.camera_transform(cam,pos,aim,roll)
        cam.keyframe_insert(data_path='location',frame=frame,group='Camera move')
        cam.keyframe_insert(data_path='rotation_quaternion',frame=frame,group='Camera move')
    marker=scene.timeline_markers.new(name,frame=first)
    marker.camera=cam
    return cam


def revise_opening(scene):
    cam=next(marker.camera for marker in scene.timeline_markers if marker.frame==1)
    cam.animation_data_clear()
    cam.data.lens=17.6
    for f,pos,target,roll in [
        (1,(12.12,-24.53,9.42),(6.90,3.54,-1.19),130.7),
        (126,(11.19,-22.96,8.94),(6.65,3.18,-1.29),132.5)]:
        cine.camera_transform(cam,pos,target,roll)
        cam.keyframe_insert(data_path='location',frame=f,group='Continental flyover')
        cam.keyframe_insert(data_path='rotation_quaternion',frame=f,group='Continental flyover')


def revise_earth_pass(scene):
    marker=next(m for m in scene.timeline_markers if m.frame==247)
    cam=marker.camera
    marker.name=cam.name='III   /   The Afar fracture'
    cam.animation_data_clear()
    cam.data.lens=cine.AFAR[4]
    for frame,pos,aim,roll in [
        (247,(1.66,-10.32,.49),(2.53,-6.07,1.12),-46.23),
        (327,(1.92,-10.08,.37),(2.51,-5.94,1.05),-45.33)]:
        cine.camera_transform(cam,pos,aim,roll)
        cam.keyframe_insert(data_path='location',frame=frame,group='Twilight over Afar')
        cam.keyframe_insert(data_path='rotation_quaternion',frame=frame,group='Twilight over Afar')


def install(photo):
    photo.name='01  |  Photographs'
    movie=bpy.data.scenes.new('02  |  The Deep Orbit')
    for group in photo.collection.children:
        movie.collection.children.link(group)
    movie.world=photo.world
    comp=photo.compositing_node_group.copy()
    comp.name='Photochemical finish  /  motion negative'
    for node in comp.nodes:
        if node.type=='R_LAYERS':
            node.scene=movie
    movie.compositing_node_group=comp
    movie.render.engine='CYCLES'
    movie.cycles.device=photo.cycles.device
    movie.cycles.samples=40
    movie.cycles.use_denoising=True
    movie.cycles.max_bounces=6
    movie.cycles.transparent_max_bounces=12
    movie.view_settings.view_transform=photo.view_settings.view_transform
    movie.view_settings.look=photo.view_settings.look
    movie.unit_settings.system='METRIC'
    movie.unit_settings.scale_length=1e6
    movie.unit_settings.length_unit='KILOMETERS'
    movie.render.resolution_x,movie.render.resolution_y=2304,1152
    movie.render.resolution_percentage=100
    movie.render.fps=24
    movie.render.use_motion_blur=True
    movie.render.motion_blur_shutter=.34
    movie.render.filepath='//work/animation/'
    movie.frame_start,movie.frame_end=1,LENGTH
    movie.render.use_sequencer=False
    movie.render.image_settings.color_mode='RGB'
    movie.render.image_settings.file_format='PNG'
    motion=bpy.data.collections.new('06   |   Cinematic cameras')
    movie.collection.children.link(motion)

    edit=bpy.context.preferences.edit
    original=edit.keyframe_new_interpolation_type
    edit.keyframe_new_interpolation_type='LINEAR'
    offsets=animate_traffic()
    first=take(movie,motion,'I   /   Over the iron continent',33,[
        (1,(10.9,-21.3,7.75),(-1.63,-.10,.12),8.0),
        (126,(8.05,-20.7,7.48),(-2.08,.38,-.06),6.8)])

    carrier_pos=Vector((.981568,-11.816958,.784993))
    carrier_aim=Vector((1.050531,-11.667777,.757534))
    positions=[]
    for frame,offset,drift,pan,roll in [
        (127,offsets.get(127,Vector((0,0,0))),(-.021,.003,.009),(-.002,0,.002),-15.5),
        (246,offsets.get(246,Vector((0,0,0))),(.026,-.012,-.007),(.004,0,-.001),-11.5)
    ]:
        positions.append((frame,carrier_pos+offset+Vector(drift),carrier_aim+offset+Vector(pan),roll))
    take(movie,motion,'II   /   Atlantic lift',20,positions)
    take(movie,motion,'III   /   Above the deluge',26,[
        (247,*horizon(-80.7,38.7,7.47,115,20,-12)),
        (327,*horizon(-79.25,37.6,7.43,114,20.8,-9.8))])
    take(movie,motion,'IV   /   The captive Earth',53,[
        (328,(16,-73,47),(0,-1.8,-.95),-10.5),
        (504,(14,-87.5,54),(0,-1.4,-1.1),-12.2)])
    edit.keyframe_new_interpolation_type=original

    movie.camera=first
    photo.frame_set(1)
    movie.frame_set(1)
