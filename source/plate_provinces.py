"""Geographic pressure-plate reconstruction at four exposed ring shoulders.

U follows the mean 20,000 km radius circle, S follows the hull cross section;
one unit equals 1,000 km. Individual deck fields share their shell datum, UVs
and occupied lighting atlas with the surrounding armor. The underlying keel is
actually recessed and selected old pressure sheets can be restored by modifier.
"""
from dataclasses import dataclass
import math
import bpy
import numpy as np
import ring
from continents import field, smooth


NAME = '08  /  Faulted armor provinces'
PREFIX = 'Plate province | '
I = np.int32
F = np.float32


@dataclass(frozen=True)
class Province:
    title: str
    u: float
    s: float
    length: float
    span: float
    seed: int


REGIONS = (
    Province('Ordos scarps and the drowned transfer canyon',8.8,12.48,9.3,2.67,433),
    Province('Cataract subsidence and abandoned settling basins',99.3,4.52,6.35,2.94,775),
    Province('Vela fold belt and the old dislocated slipway',58.0,12.47,11.2,2.77,992),
    Province('Ionic shelf, bright foundering repair shields',77.9,4.16,7.95,2.66,368),
)


def relative(u,s,p):
    return ((u-p.u+ring.ORBIT/2)%ring.ORBIT-ring.ORBIT/2,
            (s-p.s+ring.PERIMETER/2)%ring.PERIMETER-ring.PERIMETER/2)


def noise(x,y,dx,dy,seed):
    return field(x,y,1/dx,1/dy,seed)


def envelope(x,y,p):
    # Regional contacts follow convergent plate margins and run out against
    # surrounding mountain masses. None of the four is a rectangular overlay.
    sweep=.33*np.sin(x*.51+p.seed)+.21*noise(x,y,3.6,1.9,p.seed+14)
    transverse=(y-sweep)/p.span
    longitudinal=x/p.length
    border=(np.abs(longitudinal)**3.1+np.abs(transverse)**3.1)**(1/3.1)
    border+=.042*noise(x,y,2.3,1.4,p.seed+6)+.018*noise(x,y,.63,.51,p.seed+5)
    return smooth((1.10-border)/.25)


def segment_distance(x,y,points):
    distance=np.full_like(x,1e8,dtype=float)
    side=np.ones_like(distance)
    for (x0,y0),(x1,y1) in zip(points,points[1:]):
        a=x1-x0;b=y1-y0
        f=np.clip(((x-x0)*a+(y-y0)*b)/(a*a+b*b),0,1)
        dx=x-x0-f*a;dy=y-y0-f*b
        sq=dx*dx+dy*dy
        use=sq<distance
        side=np.where(use,np.sign(a*dy-b*dx),side)
        distance=np.minimum(distance,sq)
    return np.sqrt(distance),side


def gorge(x,y,points,width,depth,seed,kind=0):
    # A wide bench on the hanging wall and three major drops toward the floor.
    # Interior ledges intermittently truncate at oblique transfers.
    jitter=.14*noise(x,y,1.56,1.36,seed)+.039*noise(x,y,.36,.47,seed+3)
    d,side=segment_distance(x+jitter*.37,y+jitter,points)
    spread=1+.15*np.sin(x*1.69-y*.45+seed)+.12*noise(x,y,2.3,.89,seed+15)
    r=d/(width*spread*(1+side*(.15 if kind==0 else -.17)))
    if kind==0:
        outer=1-smooth((r-.80)/.43)
        step=1-smooth((r-.56)/.12)
        wall=1-smooth((r-.34)/.15)
        base=1-smooth((r-.15)/.17)
        return depth*(.13*outer+.20*step+.43*wall+.24*base)
    return depth*(.26*(1-smooth((r-.62)/.32))+.49*(1-smooth((r-.32)/.16))+.25*(1-smooth((r-.08)/.24)))


def bench(v,width=.065):
    return smooth((v+width*.5)/width)


def basin(x,y,cx,cy,l,w,angle,seed):
    # Restricted outlines and uneven broken rims encode former pressure cells.
    xx=x-cx;yy=y-cy
    co,si=np.cos(angle),np.sin(angle)
    a=(co*xx+si*yy)/l;b=(-si*xx+co*yy)/w
    a+=.066*noise(x,y,1.3,.94,seed);b+=.115*noise(x,y,1.77,.81,seed+1)
    q=(abs(a)**2.5+abs(b)**2.5)**.4
    return q+.070*noise(x,y,.53,.61,seed+11)


def plate_groups(x,y,seed,angle=.0):
    # Different growth ages have different reaches and dip directions. The
    # planes meet at sparse, offset weld scarps and open compensation trenches.
    co,si=math.cos(angle),math.sin(angle)
    xx=co*x+si*y;yy=-si*x+co*y
    xx+=.14*noise(x,y,1.5,2.1,seed+11); yy+=.085*noise(x,y,.83,1.5,seed+12)
    sites=np.asarray([(-8.2,-.9),(-6.2,1.7),(-4.7,-1.65),(-2.85,.65),
                      (-1.0,-1.52),(.63,1.73),(1.36,-.31),(3.80,-1.89),
                      (4.60,.92),(7.0,-.75),(8.5,1.85),(-.6,3.8),(-4.3,-4.0)])
    rng=np.random.default_rng(seed)
    height=rng.uniform(.15,.53,len(sites))
    xdip=rng.uniform(-.057,.078,len(sites))
    ydip=rng.uniform(-.11,.13,len(sites))
    hues=rng.integers(0,5,len(sites))
    first=np.full_like(x,1e8);second=first.copy()
    level=np.zeros_like(x);hue=np.zeros_like(x,dtype=I)
    for j,(cx,cy) in enumerate(sites):
        dx,dy=xx-cx,yy-cy
        score=.43*dx*dx+1.23*dy*dy + ((j*41+7)%13)*.055
        near=score<first
        second=np.where(near,first,np.minimum(second,score))
        level=np.where(near,height[j]+xdip[j]*dx+ydip[j]*dy,level)
        hue=np.where(near,hues[j],hue)
        first=np.minimum(first,score)
    margin=second-first
    joint=(1-smooth((margin-.04)/.36))
    return level, joint, hue


def ordos(x,y,k):
    warp=.16*noise(x,y,1.45,1.08,k)+.32*np.sin(.41*x-.7)
    cuts=(-.82+.13*x+.18*np.sin(.83*x))+warp
    flank=y-cuts
    h=.24+.022*x-.085*y
    h+=.24*bench(flank-.29,.22)+.17*bench(flank-1.03,.15)
    h+=.10*bench(-flank-1.22,.22)
    g=gorge(x,y,[(-10.4,1.4),(-7.6,1.1),(-6.3,.41),(-4.8,.78),(-3.78,.62),
                  (-2.6,-.34),(-1.0,-.53),(.19,-.26),(1.32,-.58),(2.43,-.47),
                  (3.81,.47),(5.60,.30),(7.4,1.13),(9.4,1.27)],.72,1.01,k)
    for j,(line,w,dep) in enumerate([
        ([(-7.5,-2.7),(-6.62,-1.39),(-5.65,-.94),(-5.12,-.16),(-4.80,.73)],.43,.72),
        ([(-3.14,2.95),(-2.78,1.70),(-2.97,.86),(-2.49,.28),(-2.61,-.32)],.42,.61),
        ([(1.14,-.55),(1.68,-1.36),(2.74,-1.73),(3.29,-2.71)],.51,.79),
        ([(4.31,.39),(4.12,1.02),(4.87,1.79),(4.53,2.87)],.34,.57)]):
        g=np.maximum(g,gorge(x,y,line,w,dep,k+29+j,1))
    p,joint,hue=plate_groups(x,y,k+6,-.04)
    return h+.25*(p-.31)-.062*joint-g,hue


def cataract(x,y,k):
    p,join,hue=plate_groups(x,y,k,.19)
    h=.26+.37*p+.025*x+.09*np.tanh(y-.49)-.08*join
    for j,(cx,cy,l,w,a,depth) in enumerate([(-.8,-.05,2.12,.98,.32,.95),(1.47,.61,1.52,.92,-.19,.77),(-3.60,-.85,1.25,.92,-.22,.65),(3.95,-1.05,1.73,.78,.58,.81)]):
        q=basin(x,y,cx,cy,l,w,a,k+29+j*12)
        floor=(.20*(1-bench(q-1.02,.21))+.23*(1-bench(q-.81,.08))+
               .34*(1-bench(q-.58,.07))+.23*(1-bench(q-.34,.12)))
        rim=.16*np.exp(-((q-1.13)/.13)**2)*(1+.30*np.sin(x*3+y))
        h+=rim-depth*floor
    spill=gorge(x,y,[(-5.26,-1.6),(-3.75,-.91),(-2.68,-.48),(-1.92,-.81),(-.80,-.30),
                     (.84,.54),(1.82,.39),(2.55,-.40),(3.51,-.62),(5.13,-1.71)],.36,.67,k+90,1)
    h-=spill*.60
    # Two oppositely dipping dams that failed across the old subsidence bowls.
    fault=x*.39+y-.34*np.sin(x*1.07)-.65-.15*noise(x,y,.91,.78,k+55)
    h+=.23*bench(fault,.14)-.21*bench(fault+.49,.16)
    second=gorge(x,y,[(-5.52,1.76),(-3.87,1.81),(-2.71,1.39),(-1.84,1.52),
                     (-.80,1.01),(.36,1.07),(1.31,.56),(2.42,.83),(3.57,.23)],
                  .40,.54,k+106,1)
    h-=second
    return h,hue


def vela(x,y,k):
    # Imbricated rafts with differently directed bedding on the opposite side
    # of an inherited transfer fault. Each thrust dies against the next sector.
    shift=.36*np.sin(x*.44+.8)+.19*noise(x,y,2.4,1.6,k)
    bias=.60*bench(x-1.58-.43*y,.35)-.46*bench(x+4.1+.2*y,.31)
    f=y-.12*x+shift+bias
    h=.09-.051*y
    for j,(edge,a) in enumerate([(-1.37,.46),(.00,.54),(1.50,.45)]):
        q=f-edge-.21*np.sin(x*(.48+j*.17)+j*4)
        extent=(.73+.22*np.sin(x*(.36+j*.12)+j*2.7))
        h+=a*(bench(q,.13)-smooth((q-.11)/1.30))*extent
        h-=.29*np.exp(-((q+.20)/.16)**2)*extent
    rupture=gorge(x,y,[(-11,-1.6),(-8.18,-1.08),(-6.12,-.86),(-5.43,-.08),(-3.62,-.24),
                        (-2.62,.37),(-1.54,.21),(.29,.82),(1.67,.63),(2.35,-.12),
                        (4.40,.23),(5.94,-.38),(7.72,.03),(9.8,-.57)],.52,.63,k+45)
    p,joint,hue=plate_groups(x,y,k+98,-.08)
    h+=.29*(p-.31)-.05*joint-rupture
    return h,hue


def ionic(x,y,k):
    p,joint,hue=plate_groups(x,y,k+5,-.22)
    slip=y-.15*x-.36*np.sin(.71*x+1.34)-.20*noise(x,y,1.14,1.73,k)
    h=.05+1.18*p-.11*y-.11*joint
    h+=.23*bench(slip+.32,.12)-.46*bench(slip-.15,.17)
    antiquity=basin(x,y,.36,-.25,2.06,1.0,-.30,k+66)
    h-=.24*(1-bench(antiquity-.87,.16))+.24*(1-bench(antiquity-.54,.08))
    main=gorge(x,y,[(-8.7,.39),(-6.1,.30),(-4.60,-.31),(-3.38,-.19),(-2.62,-1.0),
                    (-.93,-.90),(.18,-.15),(1.28,-.20),(2.05,.50),(2.78,.35),
                    (3.91,.82),(5.96,.65),(7.73,1.44)],.49,.63,k+81)
    side=gorge(x,y,[(.45,-.16),(-.13,.87),(-.86,1.24),(-1.00,2.75)],.38,.45,k+80,1)
    return h-np.maximum(main,side),hue


MODELS=(ordos,cataract,vela,ionic)


def section_values(s):
    stations=np.asarray(ring.STATION)
    s=s%ring.PERIMETER
    nodes=np.asarray([ring.section(k+.0000001) for k in stations])
    return tuple(np.interp(s,stations,nodes[:,j]) for j in range(4))


def project(u,s,h):
    r,z,nr,nz=section_values(s)
    radial=nr*h
    # Maintain the original two diameters. The terranes on the vertical outer
    # and inner walls derive their silhouette primarily from structural collapse.
    room=np.maximum(.015,np.where(radial>0,25.035-r,r-14.975))
    extra=np.abs(radial)-room*.70
    radial=np.where(extra>0,np.sign(radial)*room*(.70+.30*np.tanh(extra/(.30*room))),radial)
    return np.column_stack(((r+radial).ravel()*np.cos(u.ravel()/20),
                            (r+radial).ravel()*np.sin(u.ravel()/20),(z+h*nz).ravel()))


def lamination_atlas():
    """Original section through a million years of pressure bulkheads and trusses."""
    name='Empire | cut deck structure, optical density and displacement'
    existing=bpy.data.images.get(name)
    if existing:return existing
    w,h=1536,768
    rng=np.random.default_rng(70321)
    x,y=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h)
    grit=rng.normal(0,.018,(h,w)).astype(F)
    density=.71+grit+.09*np.cos(2*np.pi*(x*10+.14*np.sin(y*26)))
    elev=np.full((h,w),.54,dtype=F)
    for i,(level,height) in enumerate([(.061,.051),(.200,.078),(.335,.032),(.429,.061),
                                        (.597,.099),(.713,.037),(.858,.080),(.972,.020)]):
        band=y-level-.0028*np.sin(x*math.tau*(i%3+1)+i)
        use=abs(band)<height*.5
        cover=(np.sin((i%4+2)*x*math.tau+i)+.51*np.sin(5*x*math.tau+i*.31))>-.64
        gap=use&cover
        cells=17+(i*3)%16
        frac=(x*cells+.08*np.sin(x*2*math.tau+i))%1
        pier=np.minimum(frac,1-frac)<(.068+.023*np.cos(i))
        brace=np.minimum((frac+band/height*.82+i*.46)%1,(1-frac-band/height*.82-i*.46)%1)<.035
        return_wall=gap&(pier|brace)
        density[gap]=.18+grit[gap]*2
        elev[gap]=.28
        density[return_wall]=.72+grit[return_wall]
        elev[return_wall]=.64
        lip=(abs(abs(band)-height*.55)<.0030)&cover
        density[lip]=.91+grit[lip];elev[lip]=.75
    # Large welded repairs interrupt the original bearing walls.
    for _ in range(68):
        cx,cy=rng.random(2);sw=rng.uniform(.015,.096);sh=rng.uniform(.005,.041)
        dx=(x-cx+.5)%1-.5;dy=(y-cy+.5)%1-.5
        m=(abs(dx)<sw*.5)&(abs(dy)<sh*.5)
        density[m]=rng.uniform(.43,.86)+grit[m];elev[m]=rng.uniform(.54,.72)
        seam=m&((abs(dx)>sw*.5-.0014)|(abs(dy)>sh*.5-.0024))
        density[seam]=.26;elev[seam]=.38
    rgba=np.stack((np.clip(density,0,1),np.clip(elev,0,1),np.clip(.63+grit,0,1),np.ones_like(elev)),axis=-1).astype(F)
    image=bpy.data.images.new(name,width=w,height=h,alpha=False,is_data=True)
    image.colorspace_settings.name='Non-Color'
    image.pixels.foreach_set(rgba.ravel());image.pack()
    image['Sectional span in km']='Approximately 750 km horizontally and 285 km vertically; repeated in cut faces.'
    return image


def exposed_webs(group,p,pos,faces,wall_faces,height,materials):
    """Sparse remnants of structural frames at the exposed ends of old decks."""
    corners=faces[wall_faces]
    xyz=pos[corners]
    # Upper horizontal edge in the first triangle of each wall quad.
    h=height[corners]
    valid=(abs(h[:,0]-h[:,1])<.019)&(h[:,1]-h[:,2]>.078)
    corners=corners[valid]
    v0,v1,v2=(pos[corners[:,j]] for j in range(3))
    edge=v1-v0;span=np.linalg.norm(edge,axis=1);vertical=v1-v2
    hf=np.linalg.norm(vertical,axis=1)
    along=edge/np.maximum(span,1e-8)[:,None]
    up=vertical/np.maximum(hf,1e-8)[:,None]
    normal=np.cross(along,-up);normal/=np.maximum(1e-8,np.linalg.norm(normal,axis=1))[:,None]
    up=np.cross(along,normal)
    rng=np.random.default_rng(p.seed*89+6)
    u=np.arctan2(v0[:,1],v0[:,0])*20
    density=noise(u,v0[:,2],.80,.53,p.seed+18)
    take=(span>.015)&(span<.096)&(density>-.09)&(rng.random(len(span))<.19)
    v0,along,up,normal,span,hf=(g[take] for g in (v0,along,up,normal,span,hf))
    verts=[];quads=[];mt=[]
    def shape(center,w,d,hh,x1=1.,y1=1.,mat=0):
        if not len(center):return
        first=sum(len(q) for q in verts)
        k=np.arange(len(center),dtype=I)*8+first
        parts=[]
        for q in (0,1):
            for xx,yy in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                parts.append(center+along*(xx*w*(x1 if q==1 else 1.)*.5)[:,None]+
                             normal*(yy*d*(y1 if q==1 else 1.)*.5)[:,None]+up*(hh*q)[:,None])
        verts.append(np.stack(parts,axis=1).reshape(-1,3))
        for c in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            quads.append(k[:,None]+np.asarray(c));mt.append(np.full(len(k),mat,dtype=I))
    if not len(v0):return
    z=hf*rng.uniform(.31,.78,len(hf));d=span*rng.uniform(.13,.45,len(span))
    # A downward-tapered vertical web supports an overhanging cap. Both ends
    # physically enter the retaining wall, including on sharply turned faces.
    center=v0+along*(span*.52)[:,None]-up*(hf*.85)[:,None]+normal*(d*.30)[:,None]
    shape(center,span*.36,d*2,z,.91,.32,0)
    cap=center+up*(z-.005)[:,None]+normal*(d*.12)[:,None]
    shape(cap,span*.89,d*1.62,np.minimum(.013,z*.11),.94,.92,1)
    foot=center-up*.002
    shape(foot,span*.61,d*2.63,np.minimum(.010,z*.13),.92,.89,0)
    v=np.concatenate(verts);f=np.concatenate(quads)
    uv=np.zeros((len(f),4,2),dtype=F)
    mesh=bpy.data.meshes.new('Exposed age / '+p.title)
    assign(mesh,v,f,uv,np.concatenate(mt),materials)
    ob=bpy.data.objects.new('Exposed webs | '+p.title,mesh);group.objects.link(ob)
    ob['Visible structural remains']=len(v0)


def web_materials():
    result=[]
    for name,rgb,metal,rough in [('Exposed girders',(.097,.115,.121),.57,.49),
                                 ('Sheared flanges',(.224,.214,.183),.63,.44)]:
        m=bpy.data.materials.new('Pressure face / '+name);m.diffuse_color=(*rgb,1);m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF') or next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
        result.append(m)
    return result


def material_set():
    """Weathered structural iron, reworked from a succession of plate stocks."""
    mat=bpy.data.materials.new('Accretion / Faulted pressure sheets and exposed laminations')
    mat.diffuse_color=(.15,.164,.17,1);mat.use_nodes=True
    tree=mat.node_tree;tree.nodes.clear();link=tree.links.new
    def node(kind,name,xy):
        n=tree.nodes.new(kind);n.label=name;n.location=xy;return n
    def attr(name,x,y):
        a=node('ShaderNodeAttribute',name,(x,y));a.attribute_name=name;return a
    def wire(x,s):
        if isinstance(x,bpy.types.NodeSocket):link(x,s)
        else:s.default_value=x
    def calc(op,a,b,label,x,y):
        n=node('ShaderNodeMath',label,(x,y));n.operation=op
        wire(a,n.inputs[0]);wire(b,n.inputs[1]);return n.outputs[0]
    def mix(mode,f,a,b,label,x,y):
        n=node('ShaderNodeMixRGB',label,(x,y));n.blend_type=mode
        wire(f,n.inputs[0]);wire(a,n.inputs[1]);wire(b,n.inputs[2]);return n.outputs[0]
    def ramp(source,values,label,x,y):
        n=node('ShaderNodeValToRGB',label,(x,y));r=n.color_ramp
        r.interpolation='EASE';r.elements.remove(r.elements[-1])
        for i,(v,c) in enumerate(values):
            e=r.elements.new(v) if i else r.elements[0];e.position=v;e.color=(*([c]*3),1)
        link(source,n.inputs[0]);return n.outputs[0]
    tc=node('ShaderNodeTexCoord','World metric coordinates',(-1420,-250))
    steel=attr('Geologic face reflectance',-1410,790)
    layout=attr('Welded slab ruling',-1440,410)
    wall=attr('Exposed structural courses',-1400,-520)
    texture=node('ShaderNodeTexNoise','Kilometre scale oxidation and silt',(-1100,30))
    texture.inputs['Scale'].default_value=30;texture.inputs['Detail'].default_value=5;texture.inputs['Roughness'].default_value=.65
    link(tc.outputs['Object'],texture.inputs[0])
    large=node('ShaderNodeTexNoise','Wide drifts of weathered metal',(-1120,-215))
    large.inputs['Scale'].default_value=1.58;large.inputs['Detail'].default_value=4.8;large.inputs['Roughness'].default_value=.69
    link(tc.outputs['Object'],large.inputs[0])
    panes=node('ShaderNodeTexVoronoi','Old rolled sheets | weld distance',(-1090,510))
    panes.voronoi_dimensions='2D';panes.feature='DISTANCE_TO_EDGE';panes.inputs['Scale'].default_value=1.
    link(layout.outputs['Vector'],panes.inputs['Vector'])
    grain=node('ShaderNodeTexVoronoi','Differences between batches',(-1080,810))
    grain.voronoi_dimensions='2D';grain.feature='F1';grain.inputs['Scale'].default_value=1.
    link(layout.outputs['Vector'],grain.inputs['Vector'])
    separation=ramp(panes.outputs['Distance'],[(0,.46),(.004,.58),(.011,.87),(.022,1.)],'Pressed joints in armor stock',-570,510)
    fine=ramp(texture.outputs['Fac'],[(.17,.41),(.42,.78),(.70,1.)],'Sintered fines in old steel',-650,-50)
    haze=ramp(large.outputs['Fac'],[(.20,.65),(.55,.91),(.80,1.)],'Grey deposition / clean stock',-680,-215)
    gray=node('ShaderNodeRGBToBW','Monochrome casting variation',(-835,790));link(grain.outputs['Color'],gray.inputs[0])
    color=mix('MULTIPLY',.13,steel.outputs['Color'],gray.outputs[0],'Steel castings of adjacent periods',-655,767)
    color=mix('MULTIPLY',1,color,separation,'Recessed weld reflectance',-310,670)
    color=mix('MULTIPLY',.84,color,fine,'Fine oxidation',-100,560)
    color=mix('MULTIPLY',1,color,haze,'Long-standing oxidized regions',110,570)
    color=mix('MULTIPLY',.86,color,wall.outputs['Fac'],'Exposed stratification',315,520)
    atlas=bpy.data.images.get('Empire_cast_steel.jpg')
    if atlas:
        scale=node('ShaderNodeVectorMath','Scale of repairs in each sheet',(-880,-470));scale.operation='SCALE'
        scale.inputs['Scale'].default_value=.214;link(layout.outputs['Vector'],scale.inputs[0])
        tex=node('ShaderNodeTexImage','Cold repairs and mill marks',(-625,-470));tex.image=atlas
        link(scale.outputs[0],tex.inputs['Vector']);grey=node('ShaderNodeRGBToBW','Steel repairs / luminance',(-340,-545));link(tex.outputs[0],grey.inputs[0])
        amount=calc('MULTIPLY',grey.outputs[0],4.35,'Weathered working faces',-120,-520)
        amount=calc('ADD',amount,.51,'Repair contrast',85,-510)
        color=mix('MULTIPLY',1,color,amount,'Repairs retained beneath older strata',352,75)
    section=attr('Section of the inherited shell',-1110,-725)
    fields=node('ShaderNodeSeparateXYZ','Section versus rolled roof',(-840,-750))
    link(section.outputs['Vector'],fields.inputs[0])
    strata=node('ShaderNodeTexImage','Structural web, recesses and incomplete bulkheads',(-560,-745));strata.image=lamination_atlas()
    link(section.outputs['Vector'],strata.inputs['Vector'])
    channels=node('ShaderNodeSeparateColor','Sectional reflectance and profile',(-320,-740));link(strata.outputs[0],channels.inputs[0])
    shade=calc('MULTIPLY',channels.outputs[0],1.03,'Sectional exposure',-100,-735)
    shade=calc('ADD',shade,.34,'Indirect light at recess depth',115,-735)
    color=mix('MULTIPLY',fields.outputs[2],color,shade,'Exposed cross sections',410,-160)
    bsmall=node('ShaderNodeBump','Skin wear in the stock',(0,-355))
    bsmall.inputs['Strength'].default_value=.28;bsmall.inputs['Distance'].default_value=.0014
    link(texture.outputs['Fac'],bsmall.inputs['Height'])
    b=node('ShaderNodeBump','Recessed joints between distant plates',(300,-250))
    b.inputs['Strength'].default_value=.32;b.inputs['Distance'].default_value=.0008
    link(separation,b.inputs['Height']);link(bsmall.outputs[0],b.inputs['Normal'])
    bs=node('ShaderNodeBsdfPrincipled','Aged cast iron with exposed milled faces',(580,390))
    link(color,bs.inputs['Base Color']);bs.inputs['Metallic'].default_value=.37
    bs.inputs['Roughness'].default_value=.61;bs.inputs['IOR'].default_value=1.45
    wall_texture=mix('MIX',fields.outputs[2],texture.outputs['Fac'],channels.outputs[1],'Mill scale and exposed recess depth',120,-1040)
    micro=node('ShaderNodeBump','Section rib depth',(450,-600));micro.inputs['Strength'].default_value=.46
    micro.inputs['Distance'].default_value=.0029;link(wall_texture,micro.inputs['Height']);link(b.outputs[0],micro.inputs['Normal'])
    rough=calc('MULTIPLY',texture.outputs['Fac'],.24,'Hammered mill finish',-155,-65)
    rough=calc('ADD',rough,.51,'Weathered alloy roughness',200,-35)
    link(rough,bs.inputs['Roughness']);link(micro.outputs[0],bs.inputs['Normal'])
    surface=bs.outputs[0]
    city=bpy.data.node_groups.get('Empire / continental urban geography')
    if city:
        n=node('ShaderNodeGroup','Settlement geography / common cylindrical atlas',(540,40));n.node_tree=city
        paired=node('ShaderNodeAddShader','Civilization on the inherited shell',(900,385))
        link(surface,paired.inputs[0]);link(n.outputs[0],paired.inputs[1]);surface=paired.outputs[0]
    out=node('ShaderNodeOutputMaterial','Structural iron',(1160,385));link(surface,out.inputs['Surface'])
    return [mat]


def assign(mesh,coords,faces,uvs,material_indices,materials,smoothing=None):
    mesh.vertices.add(len(coords));mesh.vertices.foreach_set('co',coords.astype(F).ravel())
    mesh.loops.add(faces.size);mesh.loops.foreach_set('vertex_index',faces.astype(I,copy=False).ravel())
    mesh.polygons.add(len(faces));mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,faces.shape[1],dtype=I))
    for mat in materials:mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',material_indices.astype(I).ravel())
    if smoothing is not None:mesh.polygons.foreach_set('use_smooth',smoothing.ravel())
    uv=mesh.uv_layers.new(name='Cast-plate continuous coordinates',do_init=False)
    uv.uv.foreach_set('vector',uvs.astype(F).ravel())
    mesh.update(calc_edges=True)


def grid_faces(ny,nx):
    cells=np.arange(ny*nx,dtype=I).reshape(ny,nx)
    return np.stack((cells[:-1,:-1],cells[:-1,1:],cells[1:,1:],cells[1:,:-1]),axis=-1)


def maximum_extent(u,s,regions=REGIONS):
    values=np.zeros_like(u,dtype=float)
    for p in regions:
        x,y=relative(u,s,p)
        values=np.maximum(values,envelope(x,y,p))
    return values


def recessed_keel(photo,regions=REGIONS):
    old=next(o for o in photo.objects if o.name.startswith('00 | Keel'))
    source=old.data
    # Keep a native floor under every old deck joint. We lower the pressure
    # shell throughout the excavation, including the nominally inward shoulder.
    us=np.linspace(0,ring.ORBIT,801)
    ss=np.concatenate([np.linspace(a,b,max(2,int(np.ceil((b-a)/.115)))+1)[:-1]
                       for a,b in zip(ring.STATION,ring.STATION[1:])]+[np.asarray([ring.PERIMETER])])
    u,s=np.meshgrid(us,ss);extent=maximum_extent(u,s,regions)
    h=-1.45*extent
    # Recesses head into the ship rather than being clamped at the outer
    # envelope. Other hemispheres keep their exact keel.
    pos=project(u,s,h)
    faces=grid_faces(*u.shape).reshape(-1,4)
    band=np.searchsorted(ring.STATION[1:],((s[1:,:-1]+s[:-1,:-1])*.5),side='right')
    inds=np.where(band==13,6,np.where((band>=1)&(band<=3),5,0))
    coords=np.stack(((u+h*.59)/3.77,(s+h*.83)/3.77),axis=-1).reshape(-1,2)
    mesh=bpy.data.meshes.new('Keel | continuous pressure shell below excavated provinces')
    smooth_floors=extent[:-1,:-1].ravel()>.02
    assign(mesh,pos,faces,coords[faces],inds.ravel(),list(source.materials),smooth_floors)
    if 'Original mesh' not in old:
        source.use_fake_user=True
        old['Original mesh']=source.name
    old.data=mesh


def erase_old_sheets(photo,regions=REGIONS,old=None):
    if old is None:
        old=next(o for o in photo.objects if o.name.startswith('11 | Northern armor'))
    mesh=old.data
    vertices=np.empty(3*len(mesh.vertices),dtype=F);mesh.vertices.foreach_get('co',vertices);v=vertices.reshape(-1,3)
    u=np.mod(np.arctan2(v[:,1],v[:,0])*20,ring.ORBIT)
    r=np.hypot(v[:,0],v[:,1]);z=v[:,2]
    minimum=np.full(len(v),1e8);s=np.zeros(len(v))
    for j,(start,end) in enumerate(zip(ring.PROFILE,(*ring.PROFILE[1:],ring.PROFILE[0]))):
        a,b=start;c,d=end;dx,dz=c-a,d-b;ln2=dx*dx+dz*dz
        t=np.clip(((r-a)*dx+(z-b)*dz)/ln2,0,1)
        dist=(r-a-t*dx)**2+(z-b-t*dz)**2
        s=np.where(dist<minimum,ring.STATION[j]+t*np.sqrt(ln2),s)
        minimum=np.minimum(minimum,dist)
    extent=maximum_extent(u,s,regions)
    # Delete complete original sheets at their permanent seams. New-generation
    # cliffs are free to cross those seams and can descend below the old level.
    parent=list(range(len(v)))
    def find(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    edges=np.empty(2*len(mesh.edges),dtype=I);mesh.edges.foreach_get('vertices',edges)
    for a,b in edges.reshape(-1,2).tolist():
        x=find(a);y=find(b)
        if x!=y:parent[y]=x
    groups=np.fromiter((find(i) for i in range(len(v))),dtype=I,count=len(v))
    max_e=np.zeros(len(v),dtype=F);np.maximum.at(max_e,groups,extent)
    hide=max_e[groups]>.38
    attr=mesh.attributes.new('Removed during later construction','BOOLEAN','POINT')
    attr.data.foreach_set('value',hide)
    tree=bpy.data.node_groups.new('Excavated working faces | earlier armor plates','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    inp=tree.nodes.new('NodeGroupInput');out=tree.nodes.new('NodeGroupOutput')
    tag=tree.nodes.new('GeometryNodeInputNamedAttribute');tag.data_type='BOOLEAN';tag.inputs['Name'].default_value=attr.name
    delete=tree.nodes.new('GeometryNodeDeleteGeometry');delete.domain='POINT'
    tree.links.new(inp.outputs[0],delete.inputs['Geometry']);tree.links.new(tag.outputs['Attribute'],delete.inputs['Selection'])
    tree.links.new(delete.outputs['Geometry'],out.inputs[0])
    mod=old.modifiers.new('Prior shell age | removed armor sheets','NODES');mod.node_group=tree
    return len(np.unique(groups[hide]))


def construction_mesh(p,index,model=None):
    """Clip successive tilted structural courses against their true section.

    Two adjacent roof courses share an exact isoline in plan, with a separate
    vertical retaining wall between their elevations. The grid does not impose
    its pixel staircase on the edge of any scarp.
    """
    nx=max(190,int(2.30*p.length/.036));ny=max(107,int(2.5*p.span/.028))
    x,y=np.meshgrid(np.linspace(-1.18*p.length,1.18*p.length,nx),
                    np.linspace(-1.32*p.span,1.32*p.span,ny))
    extent=envelope(x,y,p)
    land,_=(model or MODELS[index])(x,y,p.seed)
    dip=.023*x+.048*y+.041*noise(x,y,2.17,1.31,p.seed+59)+.052*np.sin(x*.71-y*.26)
    period=(.228,.256,.215,.242)[index]
    grade=(land+dip)/period
    stride=8*nx*ny
    cell=grid_faces(ny,nx)
    keep=np.maximum.reduce((extent[:-1,:-1],extent[1:,:-1],extent[:-1,1:],extent[1:,1:]))>.001
    cell=cell[keep]
    faces=np.concatenate((cell[:,[0,1,2]],cell[:,[0,2,3]]))
    g=grade.ravel()[faces]
    levels=np.floor(g+.5).astype(I)
    min_lev=int(levels.min())
    result=[];wall_types=[]
    for k in range(min_lev,int(levels.max())+1):
        in_band=(levels.min(1)<=k)&(levels.max(1)>=k)
        f=faces[in_band];lev=levels[in_band]
        classes=np.sign(lev-k)+1
        codes=classes@np.array([1,3,9])
        offset=stride*(k-min_lev)
        for code in np.unique(codes):
            t=f[codes==code]
            cat=[int((code//i)%3) for i in (1,3,9)]
            vertices=[];entry=exit_=None
            for a in range(3):
                b=(a+1)%3
                v0,v1=cat[a],cat[b]
                if v0==1:vertices.append(offset+t[:,a]*8)
                if v0==v1:continue
                start=np.minimum(t[:,a],t[:,b])
                delta=np.abs(t[:,a]-t[:,b])
                side=np.where(delta==1,1,np.where(delta==nx,2,3))
                low=offset+8*start+side
                high=low+3
                endpoints=(low,high) if v0<v1 else (high,low)
                if min(v0,v1)==0 and max(v0,v1)==2:
                    vertices.extend(endpoints)
                else:
                    vertices.append(low if min(v0,v1)==0 else high)
                if min(v0,v1)==0:
                    if v0==0:entry=low
                    else:exit_=low
            if len(vertices)<3:continue
            for a in range(1,len(vertices)-1):
                result.append(np.column_stack((vertices[0],vertices[a],vertices[a+1])))
                wall_types.append(np.zeros(len(t),dtype=bool))
            if entry is not None and exit_ is not None:
                # Duplicate the boundary vertices on the upright side. This
                # gives a clean mechanical arris and independent face normals.
                other0=exit_-stride+3;other1=entry-stride+3
                tag=64*stride
                result.extend((np.column_stack((entry,exit_,other0))+tag,np.column_stack((entry,other0,other1))+tag))
                wall_types.extend((np.ones(len(t),dtype=bool),np.ones(len(t),dtype=bool)))
    encoded,inv=np.unique(np.concatenate(result),return_inverse=True)
    out=inv.reshape(-1,3).astype(I)
    is_wall=encoded>=64*stride
    encoded=encoded%(64*stride)
    k=encoded//stride+min_lev
    local=encoded%stride
    first=local//8;kind=local%8
    edge_type=np.maximum(0,(kind-1)%3)
    second=np.minimum(first+np.choose(edge_type,[1,nx,nx+1]),nx*ny-1)
    t=np.zeros(len(first),dtype=float)
    cut=kind>0
    g0=grade.ravel()[first[cut]];g1=grade.ravel()[second[cut]]
    target=k[cut]+np.where(kind[cut]<4,-.5,.5)
    t[cut]=np.clip((target-g0)/np.where(np.abs(g1-g0)>1e-13,g1-g0,1.),0,1)
    def interp(f):
        v=f.ravel()
        return (1-t)*v[first]+t*v[second]
    xx,yy=interp(x),interp(y)
    raw=interp(land)
    local_dip=interp(dip)
    ext=interp(extent)
    detail=.014*noise(xx,yy,.53,.41,p.seed+99)+.005*noise(xx,yy,.18,.26,p.seed+21)
    # Each broad tilted roof still carries its own differential settling.
    h=(.23*raw+.77*(k*period-local_dip)+detail)*ext+.030
    return xx,yy,h,raw,is_wall,out,np.concatenate(wall_types)


def make_province(group,index,p,materials,remnants,model=None):
    x,y,height,land,wall,faces,wall_faces=construction_mesh(p,index,model)
    u,s=p.u+x,p.s+y
    _,_,hue=plate_groups(x,y,p.seed+7,(.09,.23,-.19,.06)[index])
    palette=np.asarray([(.147,.154,.160),(.169,.180,.184),(.110,.125,.138),
                        (.159,.151,.135),(.128,.141,.145)])
    if index==2:palette*=1.09
    if index==3:palette*=1.15
    roof=palette[hue]
    sediment=.39*smooth((noise(x,y,1.60,.91,p.seed+29)-.02)/.70)
    rust=np.asarray((.120,.091,.071))
    roof=roof*(1-sediment[:,None])+rust*sediment[:,None]
    old=.51+.38*noise(x,y,1.23,1.41,p.seed+87)
    cliff=np.array((.062,.069,.072))+np.array((.065,.059,.049))*old[:,None]
    color=np.where(wall[:,None],cliff,roof)
    floor=.74*smooth((-.13-land)/.51)[:,None]
    color=color*(1-floor)+np.asarray((.047,.054,.060))*floor
    rgba=np.column_stack((color,np.ones_like(x)))
    var=noise(x,y,.66,.45,p.seed+67)
    strike=np.sin((height+.07*np.sin(.51*x-.33*y))/.085*math.tau+.25*var)
    band=np.where(wall,.90+.19*strike+.09*var,.94+.063*var)
    angle=(.47,-.19,.12,-.43)[index]
    a=np.cos(angle)*x+np.sin(angle)*y;b=-np.sin(angle)*x+np.cos(angle)*y
    axis1=a*3.2+.13*noise(x,y,1.8,1.2,p.seed+39)+.52*height
    axis2=np.where(wall,24*height+.24*b,b*5.8)+.60*np.tanh(a*.53)
    layout=np.column_stack((axis1,axis2,np.zeros_like(x)))
    uv=np.column_stack(((u+height*.59)/3.77,(s+height*.83)/3.77))
    pos=project(u,s,height)
    mesh=bpy.data.meshes.new(p.title+' / intersecting tilted structural courses')
    assign(mesh,pos,faces,uv[faces],np.zeros(len(faces),dtype=I),materials,np.ones(len(faces),dtype=bool))
    attr=mesh.attributes.new('Exposed structural courses','FLOAT','POINT');attr.data.foreach_set('value',band.astype(F).ravel())
    ruling=mesh.attributes.new('Welded slab ruling','FLOAT_VECTOR','POINT');ruling.data.foreach_set('vector',layout.astype(F).ravel())
    base=mesh.color_attributes.new('Geologic face reflectance','FLOAT_COLOR','POINT');base.data.foreach_set('color',rgba.astype(F).ravel())
    sectional=mesh.attributes.new('Section of the inherited shell','FLOAT_VECTOR','POINT')
    section=np.column_stack(((.84*x+.42*y)*1.21,height*3.56+.07*x-.10*y,wall.astype(F)))
    sectional.data.foreach_set('vector',section.astype(F).ravel())
    obj=bpy.data.objects.new(PREFIX+p.title,mesh);group.objects.link(obj)
    exposed_webs(group,p,pos,faces,wall_faces,height,remnants)
    obj['Lathe coordinates U/S (thousand km)']=[p.u,p.s]
    obj['Upper and lower terraces (km)']=[float(height.max()*1000),float(height.min()*1000)]
    obj['Cut structural wall triangles']=int(wall_faces.sum())


def install(photo):
    existing=bpy.data.collections.get(NAME)
    if existing:return existing
    empire=next(c for c in photo.collection.children if c.name.startswith('EMPIRE'))
    group=bpy.data.collections.new(NAME)
    materials=material_set()
    recessed_keel(photo)
    sheets=erase_old_sheets(photo)
    remnants=web_materials()
    for i,p in enumerate(REGIONS):make_province(group,i,p,materials,remnants)
    empire.children.link(group)
    group['Excavated earlier pressure plates']=sheets
    print('Structural geography:',sheets,'earlier plates displaced;',sum(len(o.data.polygons) for o in group.objects),'new surface triangles',flush=True)
    return group
