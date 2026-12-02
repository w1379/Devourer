"""Ongoing capital works in the pressure shell's Afterslope and Cataract districts.

Distances are thousands of km in the shell's existing longitude / section chart.
The old plate, mature settlement and mountains are surveyed in the scene; a
road or repair yard stops when it reaches a pre-existing plant or a sheer face.
"""
import math
import random
from functools import lru_cache

import bpy
from mathutils import Vector
import ring
from urban_fabric import survey as survey_geometry


NAME = '08  /  Continental repair and mineral rights of way'

# Routes meet the older districts at (8.5,9.57), (4.5,16) and (105.6,6.43).
# The northern gallery follows the inside of the blue annulus, then turns
# towards the cylindrical quarter. The cataract road follows the folded margin.
PROVINCES = [
    ('Afterslope and the cylindrical quarter', 1844, [
        [(15.1,12.53),(13.9,12.42),(12.63,12.45),(11.61,12.72),(10.81,12.77),(9.96,12.53),(9.10,12.58),(8.45,12.78),(7.69,12.66),(6.57,12.74),(5.52,12.48),(4.41,12.55),(3.23,12.27),(2.10,12.34)],
        [(10.87,12.76),(10.32,12.32),(9.70,12.23),(9.43,11.82),(8.98,11.55),(8.73,11.12),(8.88,10.65),(8.59,10.27),(8.49,9.61)],
        [(7.72,12.68),(7.61,13.04),(7.11,13.27),(6.52,13.26),(6.10,13.73),(5.41,13.80),(4.98,14.27),(4.74,14.82),(4.51,15.64)],
        [(13.26,12.42),(12.98,12.03),(12.58,11.83),(12.27,11.38),(11.84,11.23),(11.55,10.84)],
    ]),
    ('Cataract export banks', 3817, [
        [(96.43,3.71),(97.10,3.77),(97.62,3.53),(98.11,3.50),(98.52,3.85),(99.10,4.06),(99.56,4.06),(100.05,4.28),(100.79,4.39),(101.45,4.71),(102.00,4.86),(102.33,5.18),(102.89,5.23),(103.66,5.75),(104.10,5.92),(105.43,6.41)],
        [(99.11,4.06),(98.99,4.43),(98.66,4.68),(98.74,5.17),(98.61,5.57),(98.90,5.87),(98.65,6.27)],
        [(100.77,4.38),(100.69,4.10),(100.46,3.89),(100.51,3.57),(100.25,3.34),(100.35,2.97),(100.13,2.64)],
    ]),
    ('Sill road to the Grey Marches', 5019, [
        [(49.65,12.65),(51.70,12.86),(53.10,12.54),(54.20,12.51),(55.03,12.78),(55.73,12.93),(56.67,12.78),(58.2,12.93),(59.18,12.56),(60.17,12.60),(61.48,12.41),(62.31,12.72),(63.28,12.65),(64.45,12.78),(65.30,12.45),(66.66,12.21),(67.58,12.43)],
        [(59.18,12.56),(59.58,12.09),(59.50,11.68),(60.09,11.18),(60.01,10.76),(59.77,10.21),(59.84,9.74),(59.45,9.28),(59.27,8.65)],
        [(53.10,12.54),(52.87,12.99),(52.42,13.27),(51.86,13.32),(51.54,13.75),(51.01,13.88),(50.65,14.24)],
    ]),
    ('Westwall iron road', 7317, [
        [(73.89,3.63),(74.82,3.72),(75.48,3.54),(76.22,3.81),(76.91,3.78),(77.87,3.94),(78.60,3.78),(79.28,4.05),(80.10,3.96),(80.79,4.18),(81.61,4.15),(82.29,4.46),(83.07,4.57)],
        [(76.91,3.78),(77.05,4.11),(77.44,4.37),(77.58,4.66),(77.96,4.89),(78.02,5.29)],
        [(80.10,3.96),(80.32,3.63),(80.21,3.35),(80.59,3.03),(80.66,2.68)],
    ]),
]


def finishes():
    specs=[
        ('Charred retention bed',(.032,.037,.040),.38,.77),
        ('Hot-rolled manganese plate',(.120,.137,.139),.54,.59),
        ('Quenched foundry plate',(.076,.091,.098),.61,.55),
        ('Rerolled grey-brown steel',(.157,.142,.114),.53,.63),
        ('Milled scarp edge',(.214,.219,.204),.68,.46),
        ('Mineral pipeline jacket',(.161,.178,.171),.69,.46),
        ('Weathered pressure pipe',(.107,.082,.059),.63,.62),
        ('Sensor conduit',(.060,.073,.082),.62,.52),
        ('Machined junction collars',(.230,.223,.194),.71,.43),
        ('Inspection glazing',(.020,.028,.028),.32,.38),
    ]
    result=[]
    for title,color,metal,rough in specs:
        mat=bpy.data.materials.new('Continental works / '+title)
        mat.use_nodes=True;mat.diffuse_color=(*color,1)
        tree=mat.node_tree;link=tree.links.new
        bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
        tc=tree.nodes.new('ShaderNodeTexCoord');tc.location=(-650,110)
        noise=tree.nodes.new('ShaderNodeTexNoise');noise.label='Oxide in the mill finish'
        noise.location=(-450,110);noise.inputs['Scale'].default_value=125;noise.inputs['Detail'].default_value=2
        link(tc.outputs['Object'],noise.inputs[0])
        ramp=tree.nodes.new('ShaderNodeValToRGB');ramp.location=(-200,110)
        for el,val,f in zip(ramp.color_ramp.elements,(.19,.81),(.72,1.21)):
            el.position=val;el.color=(*[c*f for c in color],1)
        link(noise.outputs['Fac'],ramp.inputs[0]);link(ramp.outputs[0],bs.inputs['Base Color'])
        result.append(mat)
    mat=bpy.data.materials.new('Continental works / amber inspection lamps');mat.use_nodes=True
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(.26,.13,.045,1)
    bs.inputs['Emission Color'].default_value=(1,.48,.19,1)
    bs.inputs['Emission Strength'].default_value=1.65
    return [*result,mat]


class Mesh:
    def __init__(self):
        self.verts=[];self.faces=[];self.materials=[]
        self.bridges=0

    def vertex(self,p):
        i=len(self.verts);self.verts.append(tuple(p));return i

    def face(self,ids,mat):
        self.faces.append(ids);self.materials.append(mat)

    def beam(self,a,b,n,w,h,mat):
        direction=b-a
        if direction.length<.0002:return
        side=n.cross(direction).normalized()*w/2
        foot=[a-side,b-side,b+side,a+side]
        top=[self.vertex(p+n*h) for p in foot];bottom=[self.vertex(p) for p in foot]
        self.face(top,mat)
        for j in range(4):self.face([bottom[j-1],bottom[j],top[j],top[j-1]],mat)

    def tube(self,points,normals,radius,mat,sides=8):
        previous=None
        for i,(p,n) in enumerate(zip(points,normals)):
            direction=(points[min(len(points)-1,i+1)]-points[max(0,i-1)]).normalized()
            side=direction.cross(n).normalized();up=side.cross(direction).normalized()
            ids=[self.vertex(p+radius*(math.cos(j*math.tau/sides)*up+math.sin(j*math.tau/sides)*side))
                 for j in range(sides)]
            if previous:
                for j in range(sides):self.face([previous[j],ids[j],ids[j-1],previous[j-1]],mat)
            previous=ids

    def save(self,name,coll,mats):
        if not self.faces:return
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.verts,[],self.faces)
        for m in mats:mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',self.materials)
        mesh.update()
        ob=bpy.data.objects.new(name,mesh);coll.objects.link(ob)
        return ob


class Survey:
    def __init__(self,empire,routes):
        points=[point for route in routes for point in route]
        x,y=zip(*points)
        self.tree,self.classes=survey_geometry(empire,(max(x)+min(x))/2,(max(y)+min(y))/2,
                                               (max(x)-min(x))/2+1.75,(max(y)-min(y))/2+1.55)

    @lru_cache(maxsize=220000)
    def at(self,u,s):
        base,axis=ring.world_frame(u,s,0)
        p,n,idx,_=self.tree.ray_cast(base+axis*2.9,-axis,3.33)
        if p is None or n.dot(axis)<.58 or self.classes[idx]!=1:return None
        return p,n

    def __call__(self,u,s):
        return self.at(round(u,5),round(s,5))


def route_samples(knots,step=.049):
    points=[Vector(p) for p in knots];result=[]
    for i,(a,b) in enumerate(zip(points,points[1:])):
        p=points[max(i-1,0)];q=points[min(i+2,len(points)-1)]
        count=max(2,math.ceil((b-a).length/step))
        for j in range(count):
            t=j/count
            result.append(.5*(2*a+(-p+b)*t+(2*p-5*a+4*b-q)*t*t+(-p+3*a-3*b+q)*t*t*t))
    return result+[points[-1]]


def trace(survey,route):
    segments=[];run=[]
    for pt in route:
        h=survey(*pt)
        if h is None or (run and (run[-1][0]-h[0]).length>.125):
            if len(run)>2:segments.append(run)
            run=[]
        if h:run.append(h)
    if len(run)>2:segments.append(run)
    return segments


def bridges(survey,runs,pipes,halfwidth,rank,road,pipe,rig):
    """Carry a right of way over its younger fault notch where the chord is clear."""
    count=0
    for left,right in zip(runs,runs[1:]):
        p,n=left[-1];q,m=right[0]
        a,b=p+n*.034,q+m*.034
        d=b-a;span=d.length
        if span<.155 or span>(1.26 if rank==0 else .64):continue
        unit=d/span;up=(n+m).normalized();v=unit.cross(up).normalized()
        if abs(unit.dot(up))>.36:continue
        if unit.dot((p-left[-2][0]).normalized())<.66 or unit.dot((right[1][0]-q).normalized())<.66:continue
        if any(survey.tree.ray_cast(a+v*off+unit*.013,unit,span-.026)[0] is not None
               for off in (-halfwidth*.6,0,halfwidth*.6)):continue
        count+=1
        road.beam(a,b,up,halfwidth*1.70,.005,2)
        for off,radius,mat in pipes:
            A=p+v*off+n*(.012+radius);B=q+v*off+m*(.012+radius)
            pipe.tube([A,A.lerp(B,.07)+up*.019,A.lerp(B,.93)+up*.019,B],[n,n,m,m],radius,mat)
        steps=max(3,math.ceil(span/.071));depth=min(.084,.14*span)
        for sign in (-1,1):
            top=[];bottom=[]
            for j in range(steps+1):
                t=j/steps;post=a.lerp(b,t)+v*(sign*halfwidth*.72)
                # An underslung truss leaves the pressurised maintenance aisle exposed.
                top.append(post+up*.008)
                bottom.append(post-up*(.011+depth*math.sin(math.pi*t)**.79))
            rig.tube(top,[up]*(steps+1),.0045,4,6)
            rig.tube(bottom,[up]*(steps+1),.0053,2,6)
            for j in range(steps):
                lo=bottom[j] if j%2 else bottom[j+1];hi=top[j+1] if j%2 else top[j]
                rig.tube([lo,hi],[v,v],.0034,4,5)
        for t in (.035,.965):
            p=a.lerp(b,t)
            rig.beam(p-v*halfwidth,p+v*halfwidth,up,.016,.013,8)
    return count


def galleries(survey,knots,rank,road,pipe,rig,rng):
    route=route_samples(knots)
    pipes=[(-.034,.012,5),(-.009,.0085,6),(.009,.0053,7)] if rank==0 else [(-.018,.0075,5),(-.001,.005,7)]
    halfwidth=.068 if rank==0 else .042
    runs=trace(survey,route)
    road.bridges+=bridges(survey,runs,pipes,halfwidth,rank,road,pipe,rig)
    for run in runs:
        positions=[v[0] for v in run];normals=[v[1] for v in run]
        sides=[];along=[]
        for j,(p,n) in enumerate(run):
            d=(positions[min(len(run)-1,j+1)]-positions[max(0,j-1)]).normalized()
            sides.append(d.cross(n).normalized());along.append(d)
        # A dark bed and two raised, asymmetrical flanges define the service cut.
        profiles=[(-1,.006,2),(-.88,.012,4),(-.75,.003,0),(.39,.003,0),(.48,.012,2),(.80,.015,1),(1,.006,2)]
        last=None
        for i,(p,n) in enumerate(run):
            ids=[road.vertex(p+n*z+sides[i]*t*halfwidth) for t,z,m in profiles]
            if last:
                for k in range(1,len(ids)):road.face([last[k],ids[k],ids[k-1],last[k-1]],profiles[k][2])
            last=ids
        for ix,(offset,radius,mat) in enumerate(pipes):
            centers=[p+n*(.012+radius)+side*offset for (p,n),side in zip(run,sides)]
            pipe.tube(centers,normals,radius,mat)
            for j in range(2+ix,len(run)-1,5+ix):
                q=centers[j];axis=along[j];length=.008 if ix==0 else .005
                rig.tube([q-axis*length,q+axis*length],[normals[j]]*2,radius*1.25,8)
        for j in range(3,len(run)-2,4 if rank==0 else 5):
            p,n=run[j];v=sides[j];d=along[j]
            rig.beam(p-v*halfwidth*.82+n*.003,p+v*halfwidth*.41+n*.003,n,.014,.008,2)
            if rng.random()<.24:
                q=p+v*halfwidth*.75+n*.016
                rig.beam(q-d*.008,q+d*.008,n,.006,.004,10)
        # Crossing bridges span the entire yard, interrupting long parallel strokes.
        for j in range(7,len(run)-3,rng.randrange(12,23)):
            p,n=run[j];v=sides[j];d=along[j];q=p+n*.044
            rig.beam(q-v*halfwidth*1.5,q+v*halfwidth*1.28,n,.038,.010,2)
            for k in (-.018,.018):
                rig.beam(q-v*halfwidth*1.5+d*k+n*.01,q+v*halfwidth*1.28+d*k+n*.01,n,.004,.005,4)
    return route


def split(poly,axis,threshold):
    result=[[],[]]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        x=a.dot(axis)-threshold;y=b.dot(axis)-threshold
        result[x>0].append(a)
        if (x>0)!=(y>0):
            hit=a+(b-a)*(x/(x-y));result[0].append(hit);result[1].append(hit)
    return result


def parcels(poly,rng,finish):
    axis=rng.uniform(-.18,.18)
    v=Vector((math.cos(axis),math.sin(axis)))
    w=Vector((-v.y,v.x))
    x=[p.dot(v) for p in poly];y=[p.dot(w) for p in poly]
    wx,wy=max(x)-min(x),max(y)-min(y)
    if max(wx,wy)<rng.uniform(.078,.170) or min(wx,wy)<.024:
        if rng.random()>.115:yield poly,finish
        return
    normal,vals=(v,x) if wx*rng.uniform(.65,1.45)>wy else (w,y)
    a,b=min(vals),max(vals)
    for child in split(poly,normal,a+(b-a)*rng.uniform(.34,.66)):
        if len(child)>=3:yield from parcels(child,rng,finish if rng.random()<.74 else rng.choice((1,2,3)))


def repair_yard(survey,center,axis,span,depth,mats,hardware,rng):
    along=Vector((math.cos(axis),math.sin(axis)));side=Vector((-along.y,along.x))
    # A new contract inherits the valley boundary; later tranches re-use only
    # part of an older alignment and usually change the cutting direction.
    keys=[(-.51,-.22),(-.39,-.48),(-.03,-.50),(.31,-.41),(.51,-.16),(.46,.31),(.22,.50),(-.27,.44),(-.49,.21)]
    poly=[Vector(((x+rng.uniform(-.042,.042))*span,(y+rng.uniform(-.05,.05))*depth)) for x,y in keys]
    finish=rng.choice((1,1,2,2,3))
    for cell,grade in parcels(poly,rng,finish):
        core=sum(cell,Vector((0,0)))/len(cell)
        p2=center+along*core.x+side*core.y
        h=survey(*p2)
        if h is None:continue
        origin,n=h;corners=[]
        for xy in cell:
            delta=xy-core;shrink=max(.78,1-.0024/max(delta.length,.0001))
            local=core+delta*shrink
            uv=center+along*local.x+side*local.y
            sample=survey(*uv)
            if sample is None:break
            p,sn=sample
            if sn.dot(n)<.86 or abs((p-origin).dot(n))>.013:break
            corners.append(p)
        if len(corners)!=len(cell):continue
        if (corners[1]-corners[0]).cross(corners[-1]-corners[0]).dot(n)<0:corners.reverse()
        lift=rng.uniform(.003,.009);a=[];b=[];c=[]
        for vertex in corners:
            a.append(mats.vertex(vertex+n*.0007))
            b.append(mats.vertex(vertex+n*(lift*.71)))
            c.append(mats.vertex(vertex.lerp(origin,.025)+n*lift))
        for j in range(len(a)):
            mats.face([a[j-1],a[j],b[j],b[j-1]],0)
            mats.face([b[j-1],b[j],c[j],c[j-1]],grade)
        mats.face(c,grade)
        if rng.random()<.24:
            e=max(zip(corners,corners[1:]+corners[:1]),key=lambda ed:(ed[1]-ed[0]).length)
            a,b=e
            if (b-a).length>.031:
                p=a.lerp(origin,.22)+n*lift;q=b.lerp(origin,.22)+n*lift
                hardware.beam(p.lerp(q,.22),p.lerp(q,.77),n,.0035,.0017,rng.choice((0,4)))


def exchange(survey,uv,heading,length,rng,steel):
    """A bank of low cowlings, loading spurs and transverse pressure locks."""
    ref=survey(*uv);forward=survey(*(uv+heading*.055))
    if ref is None or forward is None:return
    p,n=ref;ax=forward[0]-p;ax=(ax-n*ax.dot(n)).normalized();v=n.cross(ax).normalized()
    if ax.length<.95:return
    size=length*.53;perp=Vector((-heading.y,heading.x))
    corners=[survey(*(uv+heading*i*size+perp*j*.054)) for i,j in ((-1,1),(1,1),(1,-1),(-1,-1))]
    if any(not h or abs((h[0]-p).dot(n))>.018 for h in corners):return
    p=p+n*.010
    # Raised retention walls and an open central unloading well join the spurs.
    for i in (-1,1):
        rail=p+v*(.049*i)
        steel.beam(rail-ax*size*1.10,rail+ax*size,n,.012,.012,2)
    for k in range(rng.randrange(2,4)):
        lo=rng.uniform(-.98,-.52)*size;hi=rng.uniform(.51,.97)*size
        shift=(k-.88)*.035
        radius=rng.uniform(.011,.017);height=rng.uniform(.015,.027)
        # Each hood is independent. The alternation of dusty insulation and
        # structural ribs reads from the primary camera as a parallel sorting bank.
        strips=max(4,int((hi-lo)/.027));last=None
        for j in range(strips+1):
            t=j/strips;x=lo+(hi-lo)*t
            cap=min(1,.51+9*t,.51+9*(1-t))
            profile=[(-1,0),(-1,.38),(-.78,.80),(-.42,.96),(.45,1),(.83,.76),(1,.35),(1,0)]
            row=[steel.vertex(p+ax*x+v*(shift+yy*radius*cap)+n*(zz*height*cap+.003)) for yy,zz in profile]
            if last:
                for m in range(1,len(row)):
                    mat=(2 if m in (1,7) else 4 if j%4==1 and m in (3,4,5) else 3 if k==2 else 1)
                    steel.face([last[m-1],row[m-1],row[m],last[m]],mat)
            if j in (0,strips):steel.face(row if j==0 else list(reversed(row)),0)
            last=row
        rail=p+v*(shift-.010)
        steel.beam(rail+ax*(lo-.065),rail+ax*(hi+.070),n,.0039,.003,8)
    for t in (-.69,.18,.74):
        q=p+ax*(t*size)+n*.028
        steel.beam(q-v*.055,q+v*.058,n,.009,.008,2)
        if rng.random()<.36:
            k=q-v*.047+n*.008
            steel.beam(k-v*.009,k+v*.009,n,.003,.002,10)


def district(survey,name,seed,routes,collection,mats):
    rng=random.Random(seed)
    slabs,road,pipe,hardware,depots=(Mesh() for _ in range(5));plotted=[]
    for i,knots in enumerate(routes):
        ground=galleries(survey,knots,i,road,pipe,hardware,rng)
        j=rng.randint(1,5);branch=0
        while j<len(ground)-2:
            pt=ground[j];v=(ground[j+1]-ground[j-1]).normalized();w=Vector((-v.y,v.x))
            sign=1 if branch%2 else -1
            length=rng.uniform(.32,.96 if i==0 else .61)
            reach=rng.uniform(.22,.64)
            stem=[pt,pt+v*.09+w*sign*.09,pt+v*.16+w*sign*(reach*.70),pt+v*.25+w*sign*reach]
            # Spur exits the trunk at a shallow angle into one side of its yard.
            if branch%3!=1:galleries(survey,[tuple(p) for p in stem],2,road,pipe,hardware,rng)
            anchor=stem[-1]
            if branch%3!=1:
                exchange(survey,anchor,v,rng.uniform(.19,.42),rng,depots)
            for k in range(rng.randint(2,5)):
                centre=anchor+v*rng.uniform(-.39,.61)*length+w*sign*(.06+k*.17+rng.uniform(-.10,.10))
                if any((centre-p).length<.20 for p in plotted):continue
                plotted.append(centre)
                angle=math.atan2(v.y,v.x)+rng.uniform(-.57,.53)
                repair_yard(survey,centre,angle,length*rng.uniform(.53,1.4),rng.uniform(.19,.40),slabs,hardware,rng)
            j+=rng.randrange(6,14) if i==0 else rng.randrange(7,16);branch+=1
    for part,mesh in [('Replated yards and welded shoulders',slabs),('Service cuts and tracks',road),
                      ('Mineral and instrument pipes',pipe),('Trestles, collars and inspection glazing',hardware),
                      ('Ore sorting exchanges and loading locks',depots)]:
        mesh.save(name+' | '+part,collection,mats)
    collection['Surveyed maintenance yards']=len(plotted)
    collection['Bridges spanning verified clear chords']=road.bridges


def install(photo):
    if existing:=bpy.data.collections.get(NAME):return existing
    empire=bpy.data.collections['EMPIRE  /  50,000 km generation ship']
    master=ring.collection(NAME,empire);mats=finishes()
    bpy.context.view_layer.update()
    for name,seed,routes in PROVINCES:
        survey=Survey(empire,routes)
        coll=ring.collection(name,master);district(survey,name,seed,routes,coll,mats)
        survey.at.cache_clear()
    master['Units']='1 Blender unit = 1,000 km. Individual contract plates span approximately 20–160 km.'
    return master
