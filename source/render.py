"""Blender batch runner for photographic plates, proofs and the moving cameras."""
import os
from pathlib import Path
import sys
import bpy

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
sys.path.insert(0, str(SOURCE))
from build import configure_device
import cinematography as cine


def finished_png(path, width, height):
    if not path.is_file() or path.stat().st_size<48:
        return False
    with path.open('rb') as src:
        data=src.read(24)
        src.seek(-12,2)
        end=src.read()
    return (data[:8]==b'\x89PNG\r\n\x1a\n' and int.from_bytes(data[16:20],'big')==width
            and int.from_bytes(data[20:24],'big')==height and end[4:8]==b'IEND')


def main():
    if os.getenv('DEV_MOVIE'):
        bpy.context.window.scene = bpy.data.scenes['02  |  The Deep Orbit']
    s = bpy.context.scene
    configure_device(s)
    s.render.use_sequencer = False
    selection = os.environ.get('DEV_SHOTS', '1,2,3')
    output = Path(os.getenv('DEV_OUTPUT', str(ROOT / 'stills')))
    output.mkdir(parents=True, exist_ok=True)
    percentage = int(os.getenv('DEV_PCT', '100'))
    s.render.resolution_percentage = percentage
    s.cycles.samples = int(os.getenv('DEV_SAMPLES', '96'))
    s.cycles.adaptive_threshold = float(os.getenv('DEV_THRESHOLD', '0.018'))
    s.render.use_persistent_data = True
    s.cycles.denoising_use_gpu = True
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    if os.getenv('DEV_MOVIE'):
        review=bool(os.getenv('DEV_REVIEW'))
        s.render.resolution_x, s.render.resolution_y = (864,432) if review else (2304,1152)
        s.render.use_motion_blur = True
        s.render.motion_blur_shutter = .34
        s.render.image_settings.color_depth = '8'
        s.render.image_settings.compression = 15
        first = int(os.getenv('DEV_START', s.frame_start))
        last = int(os.getenv('DEV_END', s.frame_end))
        step = int(os.getenv('DEV_STEP', '1'))
        frames = range(first,last+1,step)
        if os.getenv('DEV_FRAMES'):
            frames = [int(value) for value in os.environ['DEV_FRAMES'].split(',')]
        if review and step==1 and not os.getenv('DEV_FRAMES'):
            # Native animation keeps the acceleration structures and render session
            # alive across exposures, and evaluates bound camera markers at each cut.
            width=s.render.resolution_x*percentage//100
            height=s.render.resolution_y*percentage//100
            remaining=[f for f in frames if os.getenv('DEV_REPLACE') or
                       not finished_png(output/f'{f:04}.png',width,height)]
            if not remaining:
                return
            runs=[]
            start=prior=remaining[0]
            for frame in remaining[1:]:
                if frame!=prior+1:
                    runs.append((start,prior))
                    start=frame
                prior=frame
            runs.append((start,prior))
            s.render.filepath=str(output/'####')
            s.render.use_file_extension=True
            for start,end in runs:
                s.frame_start,s.frame_end=start,end
                s.frame_set(start)
                bpy.ops.render.render(animation=True,scene=s.name)
            return
        for frame in frames:
            dest = output/f'{frame:04}.png'
            if finished_png(dest,s.render.resolution_x*percentage//100,
                            s.render.resolution_y*percentage//100) and not os.getenv('DEV_REPLACE'):
                continue
            s.frame_set(frame)
            for marker in sorted(s.timeline_markers, key=lambda m: m.frame):
                if marker.frame <= frame and marker.camera:
                    s.camera = marker.camera
            s.render.filepath = str(dest)
            bpy.ops.render.render(write_still=True)
            print('Exposed frame', frame, flush=True)
        return
    s.render.image_settings.color_depth = '16' if percentage == 100 else '8'
    s.render.image_settings.compression = 20
    for index in map(int, selection.split(',')):
        if index in (6,7):
            scene_name, name, slug = {
                6:('04  |  Second Contact','06  |  Second Contact','Second_Contact'),
                7:('03  |  South Polar Ingress','07  |  South Polar Ingress','South_Polar_Ingress')
            }[index]
            bpy.context.window.scene=bpy.data.scenes[scene_name]
            s=bpy.context.scene
            raster=(s.render.resolution_x,s.render.resolution_y)
        else:
            s=bpy.data.scenes['01  |  Photographs'] if '01  |  Photographs' in bpy.data.scenes else bpy.context.scene
            bpy.context.window.scene=s
            spec = {8:cine.UNDERWORLD,9:cine.RIFT,10:cine.AFAR}.get(index)
            name, pos, aim, roll, lens, raster = spec if spec else cine.PLATES[index-1]
            s.camera=bpy.data.objects[name]
            slug=name.split('|')[1].strip().replace(' ', '_')
        s.render.resolution_percentage=percentage
        s.cycles.samples=int(os.getenv('DEV_SAMPLES','144'))
        s.cycles.adaptive_threshold=float(os.getenv('DEV_THRESHOLD','.012'))
        s.cycles.denoising_use_gpu=True
        s.render.image_settings.file_format='PNG'
        s.render.image_settings.color_depth='16' if percentage==100 else '8'
        s.render.resolution_x, s.render.resolution_y = raster
        s.render.filepath = str(output/f'{index:02}_{slug}.png')
        bpy.ops.render.render(write_still=True)
        print('Exposed', name, s.render.filepath, flush=True)


if __name__ == '__main__':
    main()
