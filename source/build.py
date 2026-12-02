"""Build the editable Devourer scenes from the project's source and textures."""
import os
from pathlib import Path
import sys
import bpy

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
sys.path.insert(0, str(SOURCE))
import cinematography as cine


def configure_device(scene):
    preferences = bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            preferences.compute_device_type = backend
            preferences.refresh_devices()
        except (TypeError, RuntimeError):
            continue
        if any(device.type == backend for device in preferences.devices):
            for device in preferences.devices:
                device.use = device.type == backend
            scene.cycles.device = 'GPU'
            print('Cycles accelerator:', backend, flush=True)
            return
    scene.cycles.device = 'CPU'


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = cine.build()
    configure_device(scene)
    import ring, earth, harvest
    for name, builder in [('Iron continents', ring.build), ('Earth', earth.build), ('Cables & carriers', harvest.build)]:
        print('Building ' + name, flush=True)
        if name == 'Earth':
            builder(sun_direction=cine.SUN)
        else:
            builder()
    import condensate, motion
    ports = getattr(ring, 'FORGE_OUTLETS', [])
    condensate.build([(port['position'], port['normal']) for port in ports[::2]])
    motion.install(scene)
    text = bpy.data.texts.new('READ ME   |   打开场景后')
    text.write('吞食者   ·   THE DEVOURER\n\n外径 50,000 km   /   内径 30,000 km   /   地球平均半径 6,371 km\n'
               '1 Blender unit = 1,000 km. The north pole is +Z.\n'
               '05 | Photographs contains the still cameras. Each camera stores its delivery raster.\n'
               '场景 01 为静帧，02 为早期运镜。悬浮货舱和摄影机均有可编辑关键帧。\n'
               'Use F12 to render the active camera. Image textures are packed by default.\n')
    scene['epoch'] = 'Early harvest, after fifty years of imperial repairs'
    scene['physical_scale'] = '1 BU = 1000 km'
    credits = bpy.data.texts.new('CREDITS   |   地球与星空影像')
    credits.write((SOURCE/'earth-credits.md').read_text(encoding='utf-8-sig') +
                 '\nDeep Star Maps 2020. NASA’s Scientific Visualization Studio / Ernie Wright.\n'
                 'https://svs.gsfc.nasa.gov/4851/\n'
                 'Literary source: Liu Cixin, 吞食者, Science Fiction World, November 2002.\n')
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.clip_end = 2500
                space.region_3d.view_perspective = 'CAMERA'
                space.region_3d.view_camera_zoom = 2
                space.region_3d.view_distance = 64
                space.overlay.show_overlays = False
                space.shading.color_type = 'MATERIAL'
                space.shading.light = 'STUDIO'
                space.shading.show_cavity = True
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = None
    scene.camera = bpy.data.objects[cine.PLATES[0][0]]
    scene.render.filepath = '//stills/Render'
    if not os.getenv('DEV_BASE_ONLY'):
        from finalize import install
        install(scene)
        from director_scene import install as install_picture_edit
        install_picture_edit(scene)
        text.write('场景 05 保留四个镜头的无声剪辑，共 24 秒、30 帧/秒。\n')
    if not os.getenv('DEV_UNPACKED'):
        bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    destination = Path(os.environ.get('DEV_BLEND', str(ROOT/'Devourer.blend')))
    bpy.ops.wm.save_as_mainfile(filepath=str(destination), compress=True)
    print('Saved', destination, flush=True)


if __name__ == '__main__':
    main()
