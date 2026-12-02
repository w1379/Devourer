"""Install the moving Atlantic span, its travelling cargo works and unloading head."""
import bpy

import freight_districts
import freight_dock
import freight_motion
import freight_rope
import freight_surface


def install(shot):
    current=bpy.context.window.scene
    try:
        bpy.context.window.scene=shot
        freight_motion.install(shot)
        freight_districts.install(shot)
        freight_rope.install(shot)
        freight_dock.install(shot)
        freight_surface.install(shot)
        shot['Atlantic haulage revision']='Continuous haulage, locked-coil cable and shot-local Pelagic works.'
        shot.frame_set(1)
    finally:
        bpy.context.window.scene=current
