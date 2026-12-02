"""Build the H01 carrier in Blender. Optionally pass an output .blend path after --."""
import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

SOURCE = Path(__file__).resolve().parent
sys.path.insert(0, str(SOURCE))
import harvest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?",
                        default=SOURCE.parent / "output" / "H01_Carrier.blend")
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    output = parser.parse_args(args).output.expanduser().resolve()
    if output.suffix.lower() != ".blend":
        parser.error("the output filename must end in .blend")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "H01 | Pelagic freight carrier"
    scene["physical_scale"] = "1 Blender unit = 1,000 km"
    master = harvest.pressure_car(harvest.palette(), intricate=True)
    carrier = bpy.data.objects.new("H01 | Carrier at scene scale", None)
    carrier.instance_type = "COLLECTION"
    carrier.instance_collection = master
    carrier.scale = (0.001,) * 3  # The editable master meshes use kilometres.
    carrier.empty_display_size = 8
    scene.collection.objects.link(carrier)

    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.shading.color_type = "MATERIAL"
                view.overlay.show_overlays = False
                view.clip_start = 0.0001
                view.region_3d.view_rotation = Vector((5, -9, 4)).to_track_quat("Z", "Y")
                view.region_3d.view_location = (0.028, 0, 0)
                view.region_3d.view_distance = 0.24
                view.region_3d.view_perspective = "ORTHO"

    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)


if __name__ == "__main__":
    main()
