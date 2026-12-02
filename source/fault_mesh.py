"""Continuous, locally refined tidal fault relief for the harvest-era Earth.

Each source sample is an unsigned raw G byte. The native shape key stores the
result in kilometres at the project's 1 BU = 1,000 km scale. No render-time
subdivision, displace nodes or external dependencies are necessary after saving.
"""
from math import log2
from pathlib import Path
import bpy
import numpy as np
from fault_geography import ATLASES


RADIUS = 6.371
NX, NY = 256, 128
LEVELS = 7                         # equatorial spacing from 156 km to 1.22 km
WIDTH, HEIGHT = NX << LEVELS, NY << LEVELS
DATA = Path(__file__).resolve().parents[1] / 'textures' / 'Tectonics'
RELIEF = 'Surveyed fault topography'
KM_PER_BYTE = 7 / 127
I32 = np.int32


def read_heights(name):
    """Decode one atlas without retaining a float RGBA copy of the 8K source."""
    filename = f'{name}_faults.png'
    path = DATA / filename
    # imbuf's byte_buffer is not exposed in Python 5.2. Use channel reads from
    # the bundled OpenImageIO binding if available; fall back to Blender's reader.
    try:
        import OpenImageIO as oiio
    except ImportError:
        oiio = None
    if oiio and path.is_file():
        inp = oiio.ImageInput.open(str(path))
        try:
            arr = inp.read_image(0, 0, 1, 2, oiio.UINT8)
            if arr is not None:
                return np.ascontiguousarray(np.flipud(np.asarray(arr).squeeze()))
        finally:
            inp.close()
    # A standard PNG has eight bit channels. The runtime includes the native
    # libpng codec. Loading as 'Non-Color' returns the source byte values.
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        image.colorspace_settings.name = 'Non-Color'
        w, h = image.size
        floats = np.empty(h*w*image.channels, dtype=np.float32)
        image.pixels.foreach_get(floats)
        return np.rint(floats.reshape(h,w,image.channels)[:,:,1]*255).astype(np.uint8)
    finally:
        bpy.data.images.remove(image)


def mip_corner_reduce(array, reduction):
    # Pad odd north / east edges. Every mip texel bounds its four descendants.
    h,w = array.shape
    pad = (h % 2, w % 2)
    if any(pad):
        array = np.pad(array, ((0,pad[0]),(0,pad[1])), mode='edge')
    return reduction(reduction(array[::2,::2],array[1::2,::2]),
                     reduction(array[::2,1::2],array[1::2,1::2]))


class Atlas:
    def __init__(self, bounds, heights):
        self.west,self.south,self.east,self.north = bounds
        self.heights = heights
        self.h,self.w = heights.shape
        self.xscale = self.w/(self.east-self.west)
        self.yscale = self.h/(self.north-self.south)
        self.levels = [(heights,heights)]
        while min(self.levels[-1][0].shape) > 2:
            a,b = self.levels[-1]
            self.levels.append((mip_corner_reduce(a,np.minimum),mip_corner_reduce(b,np.maximum)))

    def inside(self, lon, lat, margin=0):
        return ((lon >= self.west-margin) & (lon <= self.east+margin) &
                (lat >= self.south-margin) & (lat <= self.north+margin))

    def sample(self, lon, lat):
        # Pixel-centred coordinates, identical to Blender's flat image sampler.
        x = np.clip((lon-self.west)*self.xscale-.5, 0, self.w-1)
        y = np.clip((lat-self.south)*self.yscale-.5, 0, self.h-1)
        ix,iy = x.astype(I32), y.astype(I32)
        right,up = np.minimum(ix+1,self.w-1), np.minimum(iy+1,self.h-1)
        fx,fy = x-ix,y-iy
        values = self.heights
        return ((1-fy)*((1-fx)*values[iy,ix]+fx*values[iy,right]) +
                fy*((1-fx)*values[up,ix]+fx*values[up,right]))

    def envelope(self, lon, lat, radius):
        # At this mip level the footprint covers at most two pixels per axis,
        # or three across where the bilinear source footprint crosses a corner.
        extent = 2*radius*max(self.xscale,self.yscale) + 2
        lvl = min(len(self.levels)-1,max(0,int(np.ceil(log2(extent)))))
        lo,hi = self.levels[lvl]
        bin_size = 1<<lvl
        x = (lon-self.west)*self.xscale-.5
        y = (lat-self.south)*self.yscale-.5
        def bounds(a,r,s,p):
            first = np.clip(np.floor((a-r*s)/bin_size).astype(I32),0,p-1)
            last = np.clip(np.floor((a+r*s+1)/bin_size).astype(I32),0,p-1)
            return first,last
        a,b = bounds(x,radius,self.xscale,lo.shape[1])
        c,d = bounds(y,radius,self.yscale,lo.shape[0])
        return (np.minimum(np.minimum(lo[c,a],lo[c,b]),np.minimum(lo[d,a],lo[d,b])),
                np.maximum(np.maximum(hi[c,a],hi[c,b]),np.maximum(hi[d,a],hi[d,b])))


class Survey:
    def __init__(self, arrays=None):
        self.atlases = {}
        for name in ('global','africa','andes'):
            values = read_heights(name) if arrays is None else arrays[name]
            self.atlases[name] = Atlas(ATLASES[name][0],values)

    def heights(self, lon, lat):
        values = self.atlases['global'].sample(lon,lat)
        for name in ('africa','andes'):
            atlas = self.atlases[name]
            use = atlas.inside(lon,lat)
            if np.any(use):
                values[use] = atlas.sample(lon[use],lat[use])
        return (values-128)*KM_PER_BYTE

    def bounds(self, lon, lat, radius):
        lo,hi = self.atlases['global'].envelope(lon,lat,radius)
        for name in ('africa','andes'):
            atlas = self.atlases[name]
            intersect = atlas.inside(lon,lat,radius)
            if np.any(intersect):
                lower,upper = atlas.envelope(lon[intersect],lat[intersect],radius)
                inner = atlas.inside(lon[intersect],lat[intersect],-radius)
                lo[intersect] = np.where(inner,lower,np.minimum(lo[intersect],lower))
                hi[intersect] = np.where(inner,upper,np.maximum(hi[intersect],upper))
        return lo.astype(np.float32),hi.astype(np.float32)


def contains(sorted_ids, ids):
    if not len(sorted_ids):
        return np.zeros(len(ids),dtype=bool)
    idx = np.searchsorted(sorted_ids,ids)
    return sorted_ids[np.minimum(idx,len(sorted_ids)-1)] == ids


def children(ids, width):
    x = (ids % width) * 2
    y = (ids // width) * 2
    bl = (2*width)*y + x
    return np.sort(np.concatenate((bl,bl+1,bl+2*width,bl+2*width+1)))


def split_levels(survey):
    splits = []
    cells = np.arange(NX*NY,dtype=I32)
    thresholds = [1.4,2.0,2.6,4.0,8,16,32]
    budgets = [NX*NY,15000,20000,23000,41000,38000,19000]
    # A tight native sampling grid follows scars, while broad flat uplands
    # simplify. The small Dead Sea / Sinai and Afar footprints retain 1.2-km
    # samples for the low-orbit plates. Global 8K charts are coarser.
    for l in range(LEVELS):
        w = NX<<l
        size = 360/w
        lon = (cells%w+.5)*size-180
        lat = (cells//w+.5)*size-90
        lo,hi = survey.bounds(lon,lat,.5*size)
        variation = hi-lo
        isclose = (((lon>29)&(lon<43)&(lat>20)&(lat<35)) |
                   ((lon>37.4)&(lon<43)&(lat>9.7)&(lat<15.2)))
        threshold = np.full(len(cells),thresholds[l],dtype=float)
        if l >= 4:
            highres = (survey.atlases['africa'].inside(lon,lat) |
                       survey.atlases['andes'].inside(lon,lat))
            threshold *= np.where(highres,1,3.1)
        if l >= 5:
            threshold *= np.where(isclose,.64,1.55)
        if l == 6:
            threshold *= np.where(isclose,.86,2.3)
        eligible = np.flatnonzero(variation >= threshold)
        if len(eligible) > budgets[l]:
            # Spend the last refinement levels on resolvable curvature, not
            # on uniform slopes. Protect the two regional photography areas.
            pick = eligible
            x,y=lon[pick],lat[pick]
            half=size*.5
            h0=survey.heights(x,y)
            aa=survey.heights(x-half,y-half); bb=survey.heights(x+half,y-half)
            cc=survey.heights(x+half,y+half); dd=survey.heights(x-half,y+half)
            error=np.minimum(abs(h0-(aa+cc)*.5),abs(h0-(bb+dd)*.5))
            for ex,ey,hh in ((x,y-half,(aa+bb)*.5),(x+half,y,(bb+cc)*.5),
                             (x,y+half,(cc+dd)*.5),(x-half,y,(dd+aa)*.5)):
                error=np.maximum(error,abs(survey.heights(ex,ey)-hh))
            score=variation[pick]/threshold[pick] * (.32+np.minimum(error,3))
            chosen=np.argpartition(score,-budgets[l])[-budgets[l]:]
            eligible=np.sort(eligible[chosen])
        split = cells[eligible]
        splits.append(split)
        cells = children(split,w)
    # A leaf has at most one extra edge vertex. Propagate refinement toward
    # parents across the two sides that touch a different parent cell.
    for l in range(LEVELS-1,0,-1):
        w = NX<<l
        pw = w//2
        cells = splits[l]
        x,y = cells%w,cells//w
        px,py = x//2,y//2
        adjacent_x = (px+np.where(x%2,1,-1))%pw
        adjacent_y = np.clip(py+np.where(y%2,1,-1),0,(NY<<(l-1))-1)
        required = np.concatenate([py*pw+px,py*pw+adjacent_x,adjacent_y*pw+px])
        splits[l-1] = np.union1d(splits[l-1],required.astype(I32))
    return splits


def planar_key(x,y):
    return x + y*(WIDTH+1)


def emit_triangles(survey, splits):
    output = []
    cells = np.arange(NX*NY,dtype=I32)
    for l in range(LEVELS+1):
        w,h = NX<<l,NY<<l
        size = 1<<(LEVELS-l)
        split = splits[l] if l<LEVELS else np.empty(0,dtype=I32)
        leaf = cells[~contains(split,cells)]
        x,y = leaf%w,leaf//w
        mask = np.zeros(len(leaf),dtype=np.uint8)
        if len(split):
            neighbors = [((y-1)*w+x,y>0), (y*w+(x+1)%w,True),
                         ((y+1)*w+x,y<h-1), (y*w+(x-1)%w,True)]
            for i,(neighbor,valid) in enumerate(neighbors):
                mask |= ((contains(split,neighbor)&valid).astype(np.uint8) << i)
        a = planar_key(x*size,y*size)
        b = a+size
        d = a+size*(WIDTH+1)
        c = d+size
        plain = mask == 0
        if np.any(plain):
            # Choose the diagonal whose interpolated centre best follows the
            # measured floor. The hot valley bottom stays exposed between walls.
            aa,bb,cc,dd = (key[plain] for key in (a,b,c,d))
            lng = x[plain]*(360/w)-180
            lat = y[plain]*(180/h)-90
            dx = 360/w
            h0 = survey.heights(lng+dx*.5,lat+dx*.5)*2
            ac = abs(survey.heights(lng,lat)+survey.heights(lng+dx,lat+dx)-h0)
            bd = abs(survey.heights(lng+dx,lat)+survey.heights(lng,lat+dx)-h0)
            diag = np.where(abs(ac-bd)<.012, (x[plain]+y[plain])%2==0, ac<bd)
            output.extend([np.column_stack((aa,bb,np.where(diag,cc,dd))),
                           np.column_stack((np.where(diag,aa,bb),cc,dd))])
        for tags in np.unique(mask[~plain]):
            select = mask == tags
            circ = []
            for i, (start, end) in enumerate(((a,b),(b,c),(c,d),(d,a))):
                circ.append(start[select])
                if tags & (1<<i):
                    circ.append((start[select]+(end[select]-start[select])//2))
            center = a[select]+(c[select]-a[select])//2
            for first,second in zip(circ,circ[1:]+circ[:1]):
                output.append(np.column_stack((first,second,center)))
        cells = children(split,w)
    triangles = np.concatenate(output).astype(I32,copy=False)
    # Merge the date line and both singular poles topologically. UV coordinates
    # are reconstructed per face corner, so texturing remains periodic.
    x,y = triangles%(WIDTH+1),triangles//(WIDTH+1)
    triangles = (y*WIDTH+np.where((y==0)|(y==HEIGHT),0,x%WIDTH)).astype(I32)
    ok = (triangles[:,0]!=triangles[:,1]) & (triangles[:,1]!=triangles[:,2]) & (triangles[:,2]!=triangles[:,0])
    keys,inverse = np.unique(triangles[ok],return_inverse=True)
    return keys,inverse.reshape(-1,3).astype(I32)


def surface_geometry(survey):
    splits = split_levels(survey)
    keys,faces = emit_triangles(survey,splits)
    u,v = (keys%WIDTH)/WIDTH,(keys//WIDTH)/HEIGHT
    lon,lat = u*360-180,v*180-90
    height = survey.heights(lon,lat)
    a,b = np.deg2rad(lon),np.deg2rad(lat)
    directions = np.column_stack((np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)))
    basis = (directions*RADIUS).astype('f')
    deformed = (directions*(RADIUS+height*.001)[:,None]).astype('f')
    uv = np.column_stack((u,v))[faces].astype('f')
    pole = (uv[:,:,1]==0)|(uv[:,:,1]==1)
    uu = uv[:,:,0]
    span = np.max(np.where(pole,-2,uu),axis=1)-np.min(np.where(pole,2,uu),axis=1)
    uu += ((span>.5)[:,None] & (uu<.5))
    if pole.any():
        rows,cols = np.nonzero(pole)
        uu[rows,cols] = .5*(uu[rows,(cols+1)%3]+uu[rows,(cols+2)%3])
    return basis,deformed,faces,uv,height


def mesh_from_survey(ground, survey):
    base,displaced,tris,uv,height = surface_geometry(survey)
    old = ground.data
    slots = [(s.link,s.material) for s in ground.material_slots]
    mesh = bpy.data.meshes.new('Earth | continuous triangulated fault provinces')
    mesh.vertices.add(len(base));mesh.vertices.foreach_set('co',base.ravel())
    mesh.loops.add(tris.size);mesh.loops.foreach_set('vertex_index',tris.ravel())
    mesh.polygons.add(len(tris))
    mesh.polygons.foreach_set('loop_start',np.arange(0,tris.size,3,dtype=I32))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(tris),dtype=bool))
    mesh.update(calc_edges=True)
    layer = mesh.uv_layers.new(name=old.uv_layers.active.name)
    layer.uv.foreach_set('vector',uv.ravel())
    for m in old.materials:
        mesh.materials.append(m)
    ground.data = mesh
    for slot,(link,material) in zip(ground.material_slots,slots):
        slot.link,slot.material = link,material
    ground.shape_key_add(name='Reference ellipsoid')
    key = ground.shape_key_add(name=RELIEF)
    key.data.foreach_set('co',displaced.ravel())
    key.value = 1
    key.slider_min = 0
    key.slider_max = 1
    ground['Height source'] = 'Tectonics G channel, zero 128, 7/127 km per byte. Earth-local geodetic UV.'
    ground['Relief range km'] = [float(height.min()),float(height.max())]
    ground['Fine survey spacing km'] = 2*np.pi*6371/WIDTH
    print(f'Fault ground: {len(base):,} vertices, {len(tris):,} triangles, {height.min():.3f} to {height.max():.3f} km',flush=True)


def coords(mesh):
    buf = np.empty(3*len(mesh.vertices),dtype='f')
    mesh.vertices.foreach_get('co',buf)
    return buf.reshape(-1,3)


def geographic(v):
    norm = np.linalg.norm(v,axis=1)
    unit = v/norm[:,None]
    lon = np.rad2deg(np.arctan2(unit[:,1],unit[:,0]))
    lat = np.rad2deg(np.arcsin(np.clip(unit[:,2],-1,1)))
    return norm,unit,lon,lat


def shape_offsets(obj, local_coords, name):
    # These are different objects but the earlier atmosphere and original ground
    # were built on a shared ellipsoid. Break only the copy being fitted.
    if obj.data.users > 1:
        slots = [(s.link,s.material) for s in obj.material_slots]
        obj.data = obj.data.copy()
        for slot,(link,mat) in zip(obj.material_slots,slots):
            slot.link,slot.material=link,mat
    if not obj.data.shape_keys:
        obj.shape_key_add(name='Reference altitude')
    key = obj.shape_key_add(name=name)
    key.data.foreach_set('co',local_coords.astype('f').ravel())
    key.value=1


def fit_weather(photo, survey):
    coll = next(c for c in photo.collection.children if c.name.startswith('EARTH |'))
    changed = []
    for ob in coll.all_objects:
        if ob.type != 'MESH' or ob.name == 'Earth | Ocean and continents':
            continue
        shell = 'mean_altitude_km' in ob
        weather = 'cloud_top_altitude_km' in ob or 'altitude_km' in ob
        aerosol = 'vertical_range_km' in ob
        if ob.data.shape_keys and ob.data.shape_keys.key_blocks.get('Clearance over displaced terrain'):
            continue
        fissures = ob.name == 'Volcanic arcs | Night-side thermal fissures'
        if not (shell or weather or aerosol or fissures):
            continue
        v = coords(ob.data)
        norm,unit,lon,lat = geographic(v)
        if shell:
            altitude = ob['mean_altitude_km']
            if altitude > 8.6:
                continue
            # Bound the entire 1.4-degree atmospheric facet. The extra margin
            # accounts for chord sag on the original sparse atmospheric sphere.
            _,upper = survey.bounds(lon,lat,360/NX*1.02)
            target = (upper-128)*KM_PER_BYTE + 1.34
            offset = np.maximum(0,target-altitude)
            if offset.max()<.025:
                continue
            result = v+unit*(offset*.001/ob.scale[0])[:,None]
        elif aerosol:
            # The continental skirts span whole fault provinces. Raise only
            # facets over high walls; the low basin fog elsewhere keeps its
            # original height. The bound includes the full width of a facet.
            altitude = (norm-RADIUS)*1000
            if not len(v):
                continue
            lons = np.unique(np.round(lon,3))
            gap = np.diff(lons)
            typical = float(np.median(gap[gap>.005])) if np.any(gap>.005) else .23
            lats = np.unique(np.round(lat,3))
            gap = np.diff(lats)
            if np.any(gap>.005):
                typical = max(typical,float(np.median(gap[gap>.005])))
            _,upper = survey.bounds(lon,lat,1.02*typical)
            offset = np.maximum(0,(upper-128)*KM_PER_BYTE+.33-altitude)
            if not np.any(offset>.025):
                continue
            result = v+unit*(offset*.001)[:,None]
        elif weather:
            altitude = (norm-RADIUS)*1000
            # Small local swaths keep their authored weather morphology. Lift
            # only an intersecting swath, radially, by one consistent amount.
            _,upper = survey.bounds(lon,lat,.07)
            shortage = (upper-128)*KM_PER_BYTE + .55 - altitude
            lift = max(0,float(shortage.max()))
            if lift < .025:
                continue
            result = v+unit*lift*.001
        else:
            height = survey.heights(lon,lat)
            if not np.any(np.abs(height)>.03):
                continue
            # Preserve each existing vent's offset and move it with its host rock.
            result = v+unit*(height*.001)[:,None]
        shape_offsets(ob,result,'Clearance over displaced terrain')
        changed.append(ob.name)
    print('Fault survey adjusted weather/vent meshes:', ', '.join(sorted(changed)) or 'none',flush=True)


def fit_foundations(photo, survey):
    earth_rig = photo.objects['Earth | Geographic orientation']
    to_geo = np.asarray(earth_rig.matrix_world.inverted(),dtype=float)
    from_geo = np.asarray(earth_rig.matrix_world,dtype=float)
    names = ('Terrestrial concessions |','Satellite coastal intakes and mineheads')
    fixed = [o for o in photo.objects if o.type=='MESH' and o.name.startswith(names)]
    detailed = next((c for c in bpy.data.collections if c.name.startswith('03.2b |')),None)
    if detailed:
        fixed.extend(o for o in detailed.objects if o.type=='MESH')
    count=0
    for ob in fixed:
        world = np.asarray(ob.matrix_world,dtype=float)
        geo = to_geo@world
        src = coords(ob.data)
        xyz = src@geo[:3,:3].T+geo[:3,3]
        radius,unit,lon,lat = geographic(xyz)
        # Foundations follow the local terrain. The crowns above 30 km, linked
        # to the original cable pathways, keep their precise designed sockets.
        altitude = (radius-RADIUS)*1000
        t = np.clip((altitude-4.5)/25.5,0,1)
        blend = 1-t*t*(3-2*t)
        height = survey.heights(lon,lat)*blend
        if np.max(np.abs(height)) < .06:
            continue
        inverse = np.linalg.inv(world)@from_geo
        delta = (unit*(height*.001)[:,None])@inverse[:3,:3].T
        shape_offsets(ob,src+delta,'Foundations on faulted rock')
        count+=1
    print(f'Fault survey fitted {count} built foundation meshes',flush=True)


def install(photo_scene):
    ground = photo_scene.objects['Earth | Ocean and continents']
    installed = ground.data.shape_keys and ground.data.shape_keys.key_blocks.get(RELIEF)
    survey = Survey()
    if not installed:
        mesh_from_survey(ground,survey)
        fit_foundations(photo_scene,survey)
    fit_weather(photo_scene,survey)
    return ground
