"""Assemble the four editable camera scenes and their silent 30 fps edit."""
from pathlib import Path
import os
import sys
import bpy

SOURCE = Path(__file__).resolve().parent
sys.path.insert(0, str(SOURCE))


def install(photo):
    import polar_hull, film_sky, film_direction as direction
    bpy.context.window.scene = photo
    polar_hull.install(photo)
    film_sky.apply()
    existing_edit = direction.MASTER in bpy.data.scenes
    edit, shots = direction.install()
    if existing_edit and not shots[0].get('Opening revision 2'):
        direction.reframe_south_pole(bpy.data.scenes['03  |  South Polar Ingress'],shots[0])
    import opening_revision
    opening_revision.install()
    import freight_take
    freight_take.install(shots[1])
    for shot in shots:
        shot.cycles.samples = 96
        shot.cycles.use_denoising = True
        shot.cycles.adaptive_threshold = .016
        shot.render.resolution_percentage = 40
    edit.render.resolution_percentage = 40
    return edit


if __name__ == '__main__':
    photo = bpy.data.scenes['01  |  Photographs']
    install(photo)
    bpy.context.window.scene = photo
    photo.frame_set(1)
    photo.camera = bpy.data.objects['01  |  The Captive Earth']
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.environ['DEV_DIRECTOR_STAGE'],compress=True)
