"""Expose level, omnidirectional stereo stills from the freight and night-shift sets."""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
sys.path.insert(0, str(SOURCE))
from build import configure_device
from render import finished_png

from quest_pack import HEIGHT, WIDTH, WORK, tiles

# Surveyed points on the upper inner shoulder, viewed from the Night Shift side.
NIGHT_SITES = {
    "summit": (12.896737, 11.311314, 4.195357),
    "terrace": (13.975322, 12.257306, 4.793783),
    "yard": (13.643423, 10.479842, 4.045329),
    "drum": (15.148819, 8.275838, 3.868683),
}


def camera_for(scene, shot, site):
    if shot == "04":
        scene.frame_set(90)
        tracker = scene.camera
        eye = tracker.matrix_world.translation.copy()
        direction = tracker.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        baseline = .00165
    else:
        scene.frame_set(1)
        eye = Vector(NIGHT_SITES[site]) + Vector((0, 0, .035))
        direction = -eye
        baseline = .00064
    direction.z = 0
    data = bpy.data.cameras.new("Quest 360 " + shot)
    data.type = "PANO"
    data.panorama_type = "EQUIRECTANGULAR"
    data.clip_start, data.clip_end = .00005, 1500
    data.stereo.use_spherical_stereo = True
    data.stereo.convergence_mode = "PARALLEL"
    data.stereo.pivot = "CENTER"
    data.stereo.interocular_distance = baseline
    data.stereo.use_pole_merge = True
    data.stereo.pole_merge_angle_from = math.radians(55)
    data.stereo.pole_merge_angle_to = math.radians(78)
    cam = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return cam


def configure(scene, proof):
    configure_device(scene)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12 if proof else 48
    scene.cycles.adaptive_threshold = .08 if proof else .028
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_min_samples = 4 if proof else 8
    scene.cycles.use_denoising = True
    scene.cycles.denoising_use_gpu = True
    scene.cycles.use_animated_seed = False
    r = scene.render
    r.use_sequencer = r.use_compositing = r.use_motion_blur = False
    r.film_transparent = False
    r.use_persistent_data = True
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.resolution_percentage = 100
    r.use_multiview = True
    r.views_format = "STEREO_3D"
    r.image_settings.views_format = "INDIVIDUAL"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_depth = "8"
    r.image_settings.color_mode = "RGB"
    r.image_settings.compression = 12
    for view in r.views:
        view.use = view.name in ("left", "right")
        if view.use:
            view.file_suffix = "_" + view.name


def expose(scene, dest, w, h):
    paths = [dest.with_name(dest.name + "_" + eye + ".png") for eye in ("left", "right")]
    if all(finished_png(p, w, h) for p in paths):
        return
    scene.render.filepath = str(dest) + ".png"
    bpy.ops.render.render(write_still=True, scene=scene.name)
    if not all(finished_png(p, w, h) for p in paths):
        raise RuntimeError(f"Incomplete stereo exposure {dest} ({w} x {h})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shot", choices=("04", "05"))
    parser.add_argument("--site", choices=NIGHT_SITES, default="drum")
    parser.add_argument("--proof", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    scene = bpy.data.scenes["Film 04  |  Atlantic haulage" if args.shot == "04" else "01  |  Photographs"]
    bpy.context.window.scene = scene
    camera_for(scene, args.shot, args.site)
    configure(scene, args.proof)
    r = scene.render
    label = args.shot if args.shot == "04" else args.shot + "-" + args.site
    folder = WORK / ("proofs" if args.proof else "tiles") / label
    folder.mkdir(parents=True, exist_ok=True)
    if args.proof:
        r.use_border = False
        r.resolution_x, r.resolution_y = 1536, 768
        expose(scene, folder / "panorama", 1536, 768)
        return
    r.resolution_x, r.resolution_y = WIDTH, HEIGHT
    r.use_border = r.use_crop_to_border = True
    for x, y, (left, top, right, bottom) in tiles():
        r.border_min_x, r.border_max_x = left / WIDTH, right / WIDTH
        r.border_min_y, r.border_max_y = 1 - bottom / HEIGHT, 1 - top / HEIGHT
        print(f"Exposing {label} at {x},{y} with surrounding pixels", flush=True)
        expose(scene, folder / f"{x:05}_{y:05}", right - left, bottom - top)


if __name__ == "__main__":
    main()
