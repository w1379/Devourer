"""Accreted iron continents. One scene unit is a thousand kilometres.

Continuous cast foundations support the folded, terraced shell. A province has
its own asymmetric boundary, ridgeline, incised service valleys and built strata.
The original pressure hull shows through the gaps between the continents.
"""
import math
import random
import numpy as np
import bpy
from mathutils import Vector
import ring

TAU = math.tau
PROVINCES = [
    # arc, cross section, axial and transverse half-widths, altitude, landscape
    (3.2, 7.1, 9.4, 3.9, 1.16, 'Old shield'),
    (18.2, 9.4, 6.2, 3.6, 1.05, 'Reservoir terraces'),
    (33.5, 7.5, 10.8, 4.7, 1.35, 'Iron isthmus'),
    (52.3, 9.6, 9.5, 3.7, 1.12, 'Grey marches'),
    (69.9, 6.9, 11.0, 4.0, 1.42, 'Black cordillera'),
    (88.4, 9.5, 9.7, 4.0, 1.22, 'Confluence'),
    (108.7, 7.6, 12.2, 4.8, 1.43, 'Iron watershed'),
    (121.2, 10.1, 4.2, 2.4, .87, 'Outer harbor'),
    (12.3, 22.7, 12.0, 4.7, 1.18, 'Dorsal shield'),
    (40.7, 23.4, 11.3, 4.3, 1.21, 'Black alluvium'),
    (64.2, 24.7, 9.1, 3.5, 1.00, 'Rift country'),
    (83.1, 23.4, 12.1, 4.7, 1.27, 'Great southern shelf'),
    (111.4, 23.9, 11.8, 4.2, 1.08, 'Drowned foundries'),
    (91.2, 3.55, 9.7, 5.5, 1.18, 'Western cataract'),
    (111.5, 3.05, 10.4, 4.9, 1.06, 'Foreland overthrust'),
    (68.5, 3.35, 7.0, 4.7, 1.22, 'Furnace promontory'),
    (35.5, 12.95, 9.2, 3.0, 1.18, 'Interior escarpment'),
    (19.3, 13.45, 5.5, 1.8, .90, 'Lower basin'),
]


def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)


def field(x,y,nx,ny,seed):
    """Interpolated value noise sampled on physical, unequal spatial scales."""
    x=(x+1.7)*nx
    y=(y+1.8)*ny
    i=np.floor(x).astype(int)
    j=np.floor(y).astype(int)
    fx=smooth(x-i)
    fy=smooth(y-j)
    grid=np.random.default_rng(seed).random((83,127),dtype='f')*2-1
    a=grid[j%83,i%127]*(1-fx)+grid[j%83,(i+1)%127]*fx
    b=grid[(j+1)%83,i%127]*(1-fx)+grid[(j+1)%83,(i+1)%127]*fx
    return a*(1-fy)+b*fy


def topography(index,spec,x,y):
    cu,cs,L,W,peak,_=spec
    seed=461+index*173
    xw=x+.21*field(x,y,1.58,1.70,seed)
    skew=.51 if index>=13 else .13*math.sin(index)
    yw=y+.17*field(x,y,2.3,2.65,seed+9)+x*skew
    border=(np.abs(xw)**2.25+np.abs(yw)**2.25)**(1/2.25)
    border+=.047*field(x,y,8,6,seed+13)
    footprint=1-smooth((border-.67)/.34)
    swell=field(xw,yw,1.85,2.80,seed+5)
    warp=field(xw,yw,2.1,2.5,seed+20)
    line=.16*np.sin(4.2*x+index*.7)+.26*warp+.11*x
    spine=np.exp(-np.abs((yw-line)/.32)**1.37)
    side=np.exp(-np.abs((yw+line*.37+.48-.17*warp)/.17)**1.26)
    ridges=.09*(1-np.abs(field(xw,yw,5.8,8.3,seed+32)))
    altitude=peak*(.34+.23*swell+.62*spine+.30*side+ridges)
    # Oblique cuts divide the continental shell into catchments. The knife-edge
    # transition gives these valleys vertical retaining faces visible from orbit.
    for k in range(3):
        angle=.55+.29*math.sin(index+2*k)
        center=(-.55 + k*.51)+.02*math.sin(index*3.7+k)
        grade=xw*angle+yw*.42-center + .065*field(x,y,4.3,3.8,seed+39+k)
        valley=1-smooth((np.abs(grade)-.022)/(.035+.012*k))
        altitude*=1-(.54+.10*k)*valley
    elevation=altitude*footprint
    # A few pre-existing cities/ports cut through the younger material.
    u=cu+x*L
    s=cs+y*W
    for a,b,us,ss in ((8.5,9.57,2.4,.87),(59.2,8.35,2.9,1.0),
                         (82.1,12.65,2.65,.75),(105.6,6.43,3.15,.94)):
        dx=(u-a+ring.ORBIT*.5)%ring.ORBIT-ring.ORBIT*.5
        rr=(dx/us)**2+((s-b)/ss)**2
        elevation*=.16+.84*smooth((rr-.63)/1.6)
    # Long sloping beds terminate against short transverse shear faces. Their offsets
    # keep the contour from forming continuous, concentric steps across a province.
    tilt=.065*field(xw,yw,4.5,3.9,seed+75)+.029*field(xw,yw,12,9,seed+76)
    step=.101+.018*math.sin(index*2.32)
    level=(elevation+tilt)/step
    strata=(np.floor(level)+smooth((level%1-.66)/.27))*step
    small=field(xw,yw,19,14,seed+64)
    micro=field(xw,yw,55,34,seed+65)
    fault=xw+.49*yw+.055*field(x,y,4,7,seed+80)
    crosscuts=field(fault,yw-.29*xw,26,5,seed+82)
    ledges=(smooth((crosscuts-.10)/.23)-.4)*(.022+.027*spine)
    return .63*(strata-tilt)+.37*elevation+(.028*small+.010*micro+ledges)*footprint-.038


def geometry(u,s,h):
    stations=np.asarray(ring.STATION)
    s=s%ring.PERIMETER
    radius=np.interp(s,stations,[p[0] for p in (*ring.PROFILE,ring.PROFILE[0])])
    z=np.interp(s,stations,[p[1] for p in (*ring.PROFILE,ring.PROFILE[0])])
    n=np.array([ring.section(k+.000001)[2:] for k in stations])
    nr=np.interp(s,stations,n[:,0])
    nz=np.interp(s,stations,n[:,1])
    addition=h*nr
    limit=np.where(addition>0,25.025-radius,radius-14.98)
    limit=np.maximum(.02,limit)
    excess=np.abs(addition)-limit*.67
    r=radius+np.where(excess>0,np.sign(addition)*limit*(.67+.33*np.tanh(excess/(.33*limit))),addition)
    ang=u/20
    return np.column_stack((r.ravel()*np.cos(ang).ravel(),r.ravel()*np.sin(ang).ravel(),(z+h*nz).ravel()))


def materials():
    # We keep the forge atlas but use a distinctly darker, rougher family of
    # surfaces on the accumulated world than on the exposed structural vessel.
    source=bpy.data.materials['Empire | 02 • Mill steel']
    mats=[]
    for title,tint,metal,roughness in [
        ('Sintered iron',(.35,.41,.45),.49,.59),
        ('Slagged basalt steel',(.22,.26,.285),.36,.76),
        ('Weathered field plate',(.56,.54,.47),.51,.62),
        ('Deep oxide',(.51,.34,.22),.44,.67),
        ('Exposed strata',(.41,.46,.48),.62,.55),
        ('Shielding bed',(.31,.31,.26),.32,.79)]:
        mat=source.copy()
        mat.name='Accretion / '+title
        tree=mat.node_tree
        p=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs['Metallic'].default_value=metal
        p.inputs['Emission Strength'].default_value=.16
        base=p.inputs['Base Color']
        old=base.links[0].from_socket
        mult=tree.nodes.new('ShaderNodeVectorMath')
        mult.operation='MULTIPLY'
        mult.inputs[1].default_value=tint
        mult.label='Foundry province surface'
        mult.location=(300,420)
        tree.links.new(old,mult.inputs[0])
        band=tree.nodes.new('ShaderNodeAttribute')
        band.attribute_name='Casting bed'
        band.label='Exposed bands in the iron escarpment'
        band.location=(100,630)
        multiply=tree.nodes.new('ShaderNodeVectorMath')
        multiply.operation='SCALE'
        multiply.location=(400,590)
        tree.links.new(mult.outputs[0],multiply.inputs[0])
        tree.links.new(band.outputs['Fac'],multiply.inputs['Scale'])
        tree.links.new(multiply.outputs[0],base)
        raw=p.inputs['Roughness']
        incoming=raw.links[0].from_socket
        mix=tree.nodes.new('ShaderNodeMath')
        mix.operation='MULTIPLY_ADD'
        mix.inputs[1].default_value=.51
        mix.inputs[2].default_value=roughness-.34
        tree.links.new(incoming,mix.inputs[0])
        tree.links.new(mix.outputs[0],raw)
        uv=tree.nodes.new('ShaderNodeTexCoord')
        uv.label='Geographic survey coordinates'
        uv.location=(-460,-670)
        noise=tree.nodes.new('ShaderNodeTexNoise')
        noise.label='Fractured highland castings'
        noise.location=(-250,-670)
        noise.inputs['Scale'].default_value=14
        noise.inputs['Detail'].default_value=4.5
        noise.inputs['Roughness'].default_value=.64
        tree.links.new(uv.outputs['Object'],noise.inputs['Vector'])
        scatter=tree.nodes.new('ShaderNodeMath')
        scatter.operation='MULTIPLY_ADD'
        scatter.label='Abraded steel and oxidized patches'
        scatter.location=(130,-330)
        tree.links.new(noise.outputs['Fac'],scatter.inputs[0])
        scatter.inputs[1].default_value=.18
        tree.links.new(mix.outputs[0],scatter.inputs[2])
        tree.links.new(scatter.outputs[0],raw)
        bump=tree.nodes.new('ShaderNodeBump')
        bump.label='Kilometre-scale fracture and joint relief'
        bump.location=(130,-580)
        bump.inputs['Distance'].default_value=.0033
        bump.inputs['Strength'].default_value=.39
        tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        if p.inputs['Normal'].is_linked:
            tree.links.new(p.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
        tree.links.new(bump.outputs[0],p.inputs['Normal'])
        mat.diffuse_color=(*[v*.34 for v in tint],1)
        mats.append(mat)
    return mats


def relief_mesh(group,index,spec,mats):
    cu,cs,L,W,peak,title=spec
    close=index in (0,6,13,14,15)
    nx=int(L*(57 if close else 29))+1
    ny=int(W*(63 if close else 35))+1
    x,y=np.meshgrid(np.linspace(-1.12,1.12,nx),np.linspace(-1.12,1.12,ny))
    u=cu+x*L
    s=cs+y*W
    h=topography(index,spec,x,y)
    pos=geometry(u,s,h)
    g=np.arange(nx*ny,dtype='i').reshape(ny,nx)
    corners=np.stack((g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]),axis=-1)
    h4=(h[:-1,:-1]+h[1:,1:])*.5
    keep=h4>-.014
    corners=corners[keep].copy()
    mesh=bpy.data.meshes.new(title+' / elevation grid')
    mesh.vertices.add(len(pos))
    mesh.vertices.foreach_set('co',pos.astype('f').ravel())
    mesh.loops.add(corners.size)
    mesh.loops.foreach_set('vertex_index',corners.ravel())
    mesh.polygons.add(len(corners))
    mesh.polygons.foreach_set('loop_start',np.arange(0,corners.size,4,dtype='i'))
    for mat in mats: mesh.materials.append(mat)
    dy,dx=np.gradient(h,2.24*W/(ny-1),2.24*L/(nx-1))
    slope=np.hypot(dx,dy)[:-1,:-1]
    broad=field(x,y,1.8,2.4,331+index)[:-1,:-1]
    strata=np.floor(h4/.09)
    m=np.where(broad>.38,2,np.where(broad<-.34,5,0))
    m=np.where((slope>.28)&(broad<-.34),3,m)
    m=np.where((slope>.45)&(broad>.37),4,m)
    mesh.polygons.foreach_set('material_index',m[keep].astype('i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(corners),dtype=bool))
    bed=mesh.attributes.new('Casting bed','FLOAT','POINT')
    steep=smooth((np.hypot(dx,dy)-.16)/.56)
    phase=(h+.023*field(x,y,.77,1.05,index*3+7))/.123
    beds=.86+.22*steep*np.cos(phase*math.tau)+.085*np.sin(phase*2.18+.32)
    bed.data.foreach_set('value',beds.astype('f').ravel())
    uv=mesh.uv_layers.new(name='Cast-plate continuous coordinates',do_init=False)
    coords=np.stack(((u+h*.59)/3.77,(s+h*.83)/3.77),axis=-1).reshape(-1,2)
    uv.uv.foreach_set('vector',coords[corners].astype('f').ravel())
    mesh.update(calc_edges=True)
    obj=bpy.data.objects.new(f'{index+1:02}  /  {title}',mesh)
    group.objects.link(obj)
    return u,s,h


def district_works(group,spec,index,grids,shell_mats):
    """Crestline freight terraces and small built islands rather than uniform noise."""
    cu,cs,L,W,peak,title=spec
    u,s,h=grids
    ny,nx=h.shape
    def ground(uu,ss):
        ix=np.clip(int((uu-u[0,0])/(u[0,-1]-u[0,0])*(nx-1)),0,nx-1)
        iy=np.clip(int((ss-s[0,0])/(s[-1,0]-s[0,0])*(ny-1)),0,ny-1)
        return float(h[iy,ix])
    rng=random.Random(821903+index*71)
    mesh=ring.ShellMesh(group,f'{index+1:02}  /  {title} · inhabited ridges',shell_mats)
    for station in range(30):
        x=cu+rng.uniform(-.85,.85)*L
        y=cs+rng.uniform(-.65,.65)*W
        span=rng.uniform(.35,1.6)
        heading=rng.uniform(-.37,.37)
        for j in range(rng.randrange(12,37)):
            uu=x+rng.gauss(0,.38)*span
            ss=y+heading*(uu-x)+rng.gauss(0,.092)*span
            alt=ground(uu,ss)
            if alt<.22: continue
            base_r,_,normal_r,_=ring.section(ss)
            raised_r=base_r+normal_r*alt
            if raised_r>base_r+.66*(25.025-base_r) or raised_r<base_r-.66*(base_r-14.98):
                continue
            length=rng.uniform(.027,.23)
            width=rng.uniform(.017,.073)
            tall=rng.uniform(.018,.115)
            mat=rng.choices([0,1,2,3,6,7],[15,21,18,3,20,11])[0]
            mesh.rect(uu,length,ss,width,alt-.031,tall+.047,mat,5)
            if rng.random()<.23:
                mesh.rect(uu+length*.23,length*.35,ss+width*.15,width*.64,
                          alt+tall-.008,rng.uniform(.022,.115),1,6)
            if rng.random()<.20:
                mesh.rect(uu+length*.1,length*.61,ss+width*.13,width*.12,
                          alt+tall+.015,.004,rng.choice((8,9)),5)
    mesh.finish()


def install(scene):
    if bpy.data.collections.get('05  /  Accreted steel continents'):
        return
    empire=bpy.data.collections['EMPIRE  /  50,000 km generation ship']
    group=ring.collection('05  /  Accreted steel continents',empire)
    shells=materials()
    names=['01 • Carbonized armor','02 • Mill steel','03 • Forged titanium',
           '04 • Silicate shielding','05 • Ancient oxide','06 • Service trench / cast basalt',
           '07 • Inhabited strata','08 • Inside of a pressure flange','Hearth glass',
           'Limestone work lamps','Aft annular emitter / standby','Refractory copper / insulated furnace']
    detailed=[bpy.data.materials['Empire | '+n] for n in names]
    for i,spec in enumerate(PROVINCES):
        grids=relief_mesh(group,i,spec,shells)
        district_works(group,spec,i,grids,detailed)
    group['Formation']='Accreted iron continents with interleaved industrial sediment, faults and inhabited watersheds.'
