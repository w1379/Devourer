"""Geographically anchored, nonrepeating ash-plume geometry from two Terra MODIS swaths."""
from math import cos,radians,sin
from pathlib import Path
import bpy
import numpy as np
import earth

RADIUS=6.371
ASSETS=Path(__file__).resolve().parents[1]/'textures'/'Decline'

# Site / atlas / longitude / latitude / bearing / reach factor / cross-wind curvature.
SITES=[
 ('Etna / Ionian Sea','drift',15.0,37.75,-29,1.19,-.12),
 ('Southern Aegean arc','shear',25.39,36.40,-32,.82,.11),
 ('Mount Cameroon','shear',9.17,4.20,156,.81,-.06),
 ('Nabro / Danakil','drift',41.7,13.4,-152,1.10,.08),
 ('Jabal al-Tair / Red Sea','shear',41.83,15.55,-7,.64,-.16),
 ('Virunga / Albertine Rift','shear',29.22,-1.52,-164,.94,.16),
 ('Harrat Rahat / Arabian Shield','shear',39.80,24.10,-44,1.08,-.06),
 ('Eastern Anatolian arc','drift',43.82,39.34,20,.70,.16),
 ('Icelandic rift','drift',-18.9,64.5,-25,.95,.13),
 ('Luzon arc','drift',120.4,15.1,-143,.89,-.16),
 ('Sunda Strait','shear',105.42,-6.10,120,1.20,.12),
 ('Kyushu arc','shear',130.66,31.59,-4,.87,-.12),
 ('Kamchatka','drift',160.60,56.1,3,.92,.09),
 ('Ecuadorian Andes','drift',-78.4,-.7,172,.77,-.13),
 ('Andean Southern Volcanic Zone','shear',-72.1,-40.6,3,1.03,.09),
 ('Central Aleutians','shear',-173.0,52.2,-19,.81,.13),
 ('Afar axial depression','shear',40.43,12.98,173,.33,.10),
 ('Arabian paleoshelf / new fissure','drift',48.75,27.00,-9,.39,-.07),
 ('Red Sea axial rift / new offshore vent','shear',39.62,18.02,76,.32,-.04),
 ('Hellenic trench / new offshore vent','drift',24.56,34.30,23,.30,.08),
 ('Western Anatolia / Kula','shear',28.52,38.57,8,.29,-.04),
 ('Southern Japan / offshore pyroclasts','drift',140.14,27.25,33,.43,.10),
 ('Banda Sea / new submarine arc vent','shear',127.62,-5.56,-47,.43,-.08),
]

# Individual vent heads span tens of km, often barely resolved from deep orbit.
HEADS=[
 ('Hellenic trench',24.56,34.30),('Southern Aegean',25.39,36.40),
 ('Ionian submarine arc',15.41,38.31),('Mediterranean Ridge',21.09,34.03),
 ('Afar axial depression',40.43,12.98),('Dabbahu',40.48,13.04),
 ('Manda Hararo',40.86,12.28),('Red Sea axis — north',38.62,20.74),
 ('Red Sea axis — central',39.62,18.02),('Red Sea axis — south',41.1,16.1),
 ('Jabal al-Tair',41.83,15.55),('Harrat Ithnayn',40.08,26.54),
 ('Harrat Khaybar',39.94,25.69),('Arabian paleoshelf',48.75,27.0),
 ('Tidal vent / eastern Arabia',48.44,26.81),('Virunga / western field',29.19,-1.51),
 ('Natron basin',35.91,-2.78),('Eastern Anatolia',43.82,39.34),
 ('Sunda / Anak Krakatau',105.42,-6.1),('Banda Sea',127.62,-5.56),
 ('Mariana arc',144.83,18.16),('Kermadec arc',-178.40,-30.52),
 ('Tonga arc',-175.38,-20.54),('Aleutian arc',-173,52.2),
 ('Southern Andean arc',-72.1,-40.6),('Kuril arc',151.1,46.1)]


def _material(variant):
    existing=bpy.data.materials.get('Earth ash | MODIS '+variant)
    if existing:
        tex=next(n for n in existing.node_tree.nodes if n.type=='TEX_IMAGE')
        w,h=tex.image.size
        rgba=np.empty(w*h*4,dtype='float32')
        tex.image.pixels.foreach_get(rgba)
        return existing,rgba.reshape(h,w,4)
    mat=earth._material('Earth ash | MODIS '+variant,(.54,.49,.40))
    tex=earth._node(mat,'ShaderNodeTexImage','Reflectance, coverage, cloud-top profile',(-790,280))
    image=bpy.data.images.load(str(ASSETS/('plume-'+variant+'.png')),check_existing=True)
    image.colorspace_settings.name='Non-Color'
    if not image.packed_file:image.pack()
    tex.image=image;tex.extension='CLIP'
    chan=earth._node(mat,'ShaderNodeSeparateColor','Satellite-derived channels',(-502,280))
    earth._input(mat,tex.outputs[0],chan.inputs[0])
    albedo=earth._node(mat,'ShaderNodeMixRGB','Silicate grains and sunlit upper billows',(-210,430))
    earth._input(mat,chan.outputs[0],albedo.inputs[0])
    albedo.inputs[1].default_value=(.125,.108,.091,1)
    albedo.inputs[2].default_value=(.52,.465,.385,1)
    relief=earth._node(mat,'ShaderNodeBump','Folds in the upper plume',(-200,160))
    relief.inputs['Distance'].default_value=.0015;relief.inputs['Strength'].default_value=.30
    earth._input(mat,chan.outputs[2],relief.inputs['Height'])
    diff=earth._node(mat,'ShaderNodeBsdfDiffuse','Ash silicate scatter',(70,420))
    earth._input(mat,albedo.outputs[0],diff.inputs['Color']);earth._input(mat,relief.outputs[0],diff.inputs['Normal'])
    diff.inputs['Roughness'].default_value=.8
    clear=earth._node(mat,'ShaderNodeBsdfTransparent','Clear air',(70,135))
    m=earth._node(mat,'ShaderNodeMixShader','Concentration',(320,425))
    earth._input(mat,chan.outputs[1],m.inputs[0]);earth._input(mat,clear.outputs[0],m.inputs[1]);earth._input(mat,diff.outputs[0],m.inputs[2])
    out=earth._node(mat,'ShaderNodeOutputMaterial','Volcanic plume',(540,425))
    earth._input(mat,m.outputs[0],out.inputs[0])
    w,h=image.size;rgba=np.empty(w*h*4,dtype='float32');image.pixels.foreach_get(rgba)
    return mat,rgba.reshape(h,w,4)


def canopy_profile(label, j):
    # Texture, direction, downwind and transverse extents, wind shear, base and rise (km).
    if label=='Harrat Ithnayn':
        return ('head',66,.87,1.16,-.27,4.8,8.6)
    if label=='Harrat Khaybar':
        return ('stream',-47,1.51,.59,.41,2.65,3.8)
    jolt=sin(j*8.07+.3)
    if j%4==1:
        return ('stream',(j*71.7+13)%360,.87+.36*jolt,.90-.29*jolt,.30*cos(j),3.0,5.7+1.4*jolt)
    return ('head',(j*81.3)%360,1+.24*jolt,1-.28*jolt,.40*sin(j*3.5+.5),
            3.9+.85*cos(j),7.0+2.0*sin(j*1.8))


def build(collection,rig,heads_only=False):
    profiles={label+' / near-vent canopy':canopy_profile(label,j) for j,(label,_,_) in enumerate(HEADS)}
    fronts=[(label+' / near-vent canopy',profiles[label+' / near-vent canopy'][0],lon,lat,
             profiles[label+' / near-vent canopy'][1],.77+(j%7)*.083,0)
            for j,(label,lon,lat) in enumerate(HEADS)]
    entries=fronts if heads_only else SITES+fronts
    assets={k:_material(k) for k in {row[1] for row in entries}}
    dimensions={'drift':((.089,.395),(1.05,.81)), 'shear':((.394,.36),(1.12,1.25)),
                'head':((.294,.674),(.110,.110)), 'stream':((.055,.077),(.105,.085))}
    for site,variant,lon,lat,angle,scale,warp in entries:
        mat,img=assets[variant]
        h,w,_=img.shape;n=97 if site in profiles else 199
        s=np.linspace(0,1,n,dtype='float32');u,v=np.meshgrid(s,s)
        sample=img[(v*(h-1)).astype(int),(u*(w-1)).astype(int)]
        opacity=sample[:,:,1]
        rows,cols=np.nonzero(np.maximum.reduce([opacity[:-1,:-1],opacity[1:,:-1],opacity[1:,1:],opacity[:-1,1:]])>.018)
        first=rows*n+cols
        corners=np.stack((first,first+1,first+n+1,first+n),axis=1)
        indices,inverse=np.unique(corners,return_inverse=True)
        flat_u=u.ravel()[indices];flat_v=v.ravel()[indices]
        anchor,span=dimensions[variant]
        dx=(flat_u-anchor[0])*span[0]*scale
        dy=(flat_v-anchor[1])*span[1]*scale+warp*dx*np.sin((flat_u-anchor[0])*5.4)
        cloud_relief=sample[:,:,2].ravel()[indices]
        if site in profiles:
            _,_,longitudinal,transverse,shear,base,rise=profiles[site]
            # Deform around the surveyed vent. Each shoulder and the billowing edge move
            # with flight time and upper winds while zero offset remains zero.
            ax=flat_u-anchor[0];ay=flat_v-anchor[1]
            distance=np.clip(np.hypot(ax,ay),0,1)
            dx=dx*longitudinal + span[0]*scale*shear*distance*(ay+.32*ax)
            dy=dy*transverse + span[1]*scale*shear*distance*np.sin(3.7*ax-2.4*ay)
            cap=1-.35*distance if variant=='stream' else 1-.10*distance
            height=(base+rise*cloud_relief*cap)/1000
        else:
            height=.004+.0108*cloud_relief
        rotation=radians(angle);phi=radians(lon);theta=radians(lat)
        east=np.array((-sin(phi),cos(phi),0));north=np.array((-sin(theta)*cos(phi),-sin(theta)*sin(phi),cos(theta)))
        up=np.array((cos(theta)*cos(phi),cos(theta)*sin(phi),sin(theta)))
        plane=RADIUS*up + (dx*cos(rotation)-dy*sin(rotation))[:,None]*east+(dx*sin(rotation)+dy*cos(rotation))[:,None]*north
        pts=plane*((RADIUS+height)/np.linalg.norm(plane,axis=1))[:,None]
        mesh=bpy.data.meshes.new(site+' / drifting ash canopy')
        faces=inverse.reshape(-1,4)
        mesh.from_pydata(pts.tolist(),[],faces.tolist());mesh.update()
        mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
        uv=mesh.uv_layers.new(name='MODIS swath')
        uv.data.foreach_set('uv',np.stack((flat_u,flat_v),axis=1)[faces].reshape(-1))
        ob=collection.objects.get(site)
        if ob is None:
            ob=bpy.data.objects.new(site,mesh);collection.objects.link(ob);ob.parent=rig
        else:
            previous=ob.data;ob.data=mesh
            if not previous.users:
                bpy.data.meshes.remove(previous)
            mesh.name=site+' / drifting ash canopy'
        mesh.materials.append(mat)
        ob['source_coordinates']=f'Latitude {lat:+.2f}, longitude {lon:+.2f}'
        ob['cloud_top_altitude_km']=f'{height.min()*1000:.1f} to {height.max()*1000:.1f}'
    collection['individual_ash_canopies']=2


def refine(collection,rig):
    if collection.get('individual_ash_canopies',0)!=2:
        build(collection,rig,heads_only=True)
