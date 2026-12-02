"""Install shared surface revisions, keep the two epochs separate, save the set."""
import os
import sys
from pathlib import Path
import bpy

SOURCE=Path(__file__).resolve().parent
ROOT=SOURCE.parent
sys.path.insert(0,str(SOURCE))


def install(photo, draft=False):
    import cinematography as cine
    import continents, city_optics, intake_detail, secondary_spans, ingress, eclipse_plate
    # The intact terrestrial geography at first contact is a separate snapshot.
    # The ring itself is shared so hull edits appear at both historical times.
    continents.install(photo)
    city_optics.install()
    intake_detail.install(photo)
    import urban_fabric
    urban_fabric.install(photo)
    if not draft:
        import plate_provinces, continental_works
        plate_provinces.install(photo)
        continental_works.install(photo)
    secondary=secondary_spans.install(photo)
    sky=next(n for n in photo.world.node_tree.nodes if n.label=='Sky negative')
    sky.inputs['Strength'].default_value=.23
    if not draft:
        import imperial_lights
        imperial_lights.install(photo)
    ingress_scene=ingress.install(photo)
    if not draft:
        import decline, ruptures, tectonic_ash, melt, fault_mesh, orbital_terminals
        decline.install(photo)
        ruptures.install(photo)
        tectonic_ash.install(photo)
        melt.install(photo)
        fault_mesh.install(photo)
        orbital_terminals.install(photo)
        import freight_finish
        freight_finish.install(photo)
    eclipse=eclipse_plate.install(photo)
    eclipse.name='04  |  Second Contact'
    for name,pos,aim,roll,lens,raster in [*cine.PLATES,cine.UNDERWORLD,cine.RIFT,cine.AFAR]:
        camera=bpy.data.objects.get(name)
        if camera is None:
            camera=cine.camera(name,bpy.data.collections['05   |   Photographs'],pos,aim,roll,lens)
        cine.camera_transform(camera,pos,aim,roll)
        camera.data.lens=lens
        camera['raster']=list(raster)
    composition=cine.camera('Print  |  Meridian',bpy.data.collections['05   |   Photographs'],
                            (35,11,39),(1.2,-1.1,-1.7),-62,53)
    composition['raster']=[3000,4000]
    photo['epoch']='Active extraction, several decades after the initial tidal catastrophe and the fifty-year repair interval'
    photo['secondary_spans']=secondary['Secondary routes']
    photo['secondary_districts']=secondary['Secondary ground districts']
    photo.camera=bpy.data.objects[cine.PLATES[0][0]]
    import motion
    motion.revise_opening(bpy.data.scenes['02  |  The Deep Orbit'])
    motion.revise_earth_pass(bpy.data.scenes['02  |  The Deep Orbit'])
    photo.render.resolution_x,photo.render.resolution_y=cine.PLATES[0][-1]
    photo.render.filepath='//stills/01_The_Captive_Earth.png'
    photo.cycles.samples=144
    photo.cycles.adaptive_threshold=.012
    for s in (eclipse,ingress_scene):
        s.cycles.samples=144
        s.cycles.use_denoising=True
        s.cycles.adaptive_threshold=.012
        s.render.image_settings.file_format='PNG'
        s.render.image_settings.color_mode='RGB'
        s.render.image_settings.color_depth='16'
    credits=bpy.data.texts.get('CREDITS   |   地球与星空影像')
    if credits:
        credits.write('\nNASA/Goddard Space Flight Center Scientific Visualization Studio. '
                      'Gaia DR2: ESA/Gaia/DPAC. Deep Star Maps 2020 by Ernie Wright.\n')
        for name in ('decline-credits.md','tectonic-ash-credits.md','imperial-lights-credits.md'):
            path=SOURCE/name
            if path.is_file():
                credits.write('\n'+path.read_text(encoding='utf-8-sig')+'\n')
    readme=bpy.data.texts.get('READ ME   |   打开场景后')
    if readme:
        readme.write('\n03  |  South Polar Ingress  ·  战时的南极入环。\n'
                     '04  |  Second Contact  ·  采掘期，太阳越出地球边缘。\n')
    bpy.context.window.scene=photo
    photo.frame_set(1)
    return photo


def main():
    s=bpy.data.scenes['01  |  Photographs']
    install(s, bool(os.getenv('DEV_DRAFT')))
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version=0
    output=Path(os.getenv('DEV_BLEND_RESULT', str(ROOT/'Devourer.blend')))
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)


if __name__=='__main__':
    main()
