"""The Devourer's cableways, terrestrial concessions and pressure freight.

The large coordinate system uses 1000 km per Blender unit. Machinery inside
the carrier master collection is authored in km and instanced at 0.001 scale.
Local Z of a carrier points to the ring. Its cable passes through local XY=0.
"""

import math
import random
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector


TAU = math.tau
UP = Vector((0, 0, 1))
EARTH_RADIUS = 6.371
EARTH_MERIDIAN = -107.0
SEED = 193907


def collection(name, parent=None):
    result = bpy.data.collections.new(name)
    if parent is not None:
        parent.children.link(result)
    return result


def make_material(name, color, metal, rough, glow=0.0, wear=False):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    tree = m.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = rough
    if glow:
        shader.inputs['Emission Color'].default_value = (*color, 1)
        shader.inputs['Emission Strength'].default_value = glow
    if wear:
        coords = tree.nodes.new('ShaderNodeTexCoord')
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 1.7
        noise.inputs['Detail'].default_value = 3.0
        noise.inputs['Roughness'].default_value = .68
        tree.links.new(coords.outputs['Object'], noise.inputs['Vector'])
        scale = tree.nodes.new('ShaderNodeVectorMath')
        scale.operation = 'MULTIPLY'
        scale.inputs[1].default_value = (.6,.6,.067)
        tree.links.new(coords.outputs['Object'],scale.inputs[0])
        streak = tree.nodes.new('ShaderNodeTexNoise')
        streak.inputs['Scale'].default_value = 1.0
        streak.inputs['Detail'].default_value = 4.3
        streak.inputs['Roughness'].default_value = .72
        tree.links.new(scale.outputs[0],streak.inputs['Vector'])
        weather = tree.nodes.new('ShaderNodeMixRGB')
        weather.inputs[0].default_value = .68
        tree.links.new(noise.outputs['Fac'],weather.inputs[1])
        tree.links.new(streak.outputs['Fac'],weather.inputs[2])
        tone = tree.nodes.new('ShaderNodeValToRGB')
        tone.color_ramp.elements[0].position = .29
        tone.color_ramp.elements[0].color = (*(n*.28 for n in color), 1)
        middle=tone.color_ramp.elements.new(.45)
        middle.color=(*(n*.75 for n in color),1)
        tone.color_ramp.elements[-1].position=.68
        tone.color_ramp.elements[-1].color = (*(min(n*1.13,1) for n in color),1)
        tree.links.new(weather.outputs[0], tone.inputs[0])
        tree.links.new(tone.outputs['Color'], shader.inputs['Base Color'])
        bump = tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .12
        bump.inputs['Distance'].default_value = .000075
        tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        tree.links.new(bump.outputs[0], shader.inputs['Normal'])
    return m


def palette():
    specs = [
        ('Graphite | structural carbon', (.085,.097,.106), .64,.46),
        ('Cable | galvanized steel', (.36,.405,.44), .59,.39),
        ('Cable | dark tempered strand', (.20,.24,.265), .56,.42),
        ('Winches | weathered refractory metal', (.245,.26,.256), .68,.40),
        ('Freight | weathered bone ceramic', (.55,.535,.455), .38,.45,0,True),
        ('Feed pipes | oxide coating', (.295,.127,.059), .49,.42,0,True),
        ('Aluminium | bright machined edges', (.53,.56,.56), .74,.3),
        ('Dredges | sediment berm', (.17,.116,.075), .12,.90),
        ('Harbour | dark water works', (.058,.113,.137), .40,.42),
        ('Signal | warm work lamps', (1,.44,.13), .20,.34,2.3),
        ('Signal | pearl white', (.68,.86,1), .14,.35,2.1),
        ('Freight | soot-streaked panels', (.285,.30,.287), .44,.52,0,True),
        ('Cargo | persimmon enamel', (.45,.194,.072), .42,.46,0,True),
        ('Vessels | abraded ceramic', (.385,.387,.35), .44,.49,0,True),
        ('Vessels | replacement cladding', (.65,.645,.57), .43,.42,0,True),
        ('Vessels | oxide primer', (.27,.183,.098), .43,.47,0,True),
    ]
    return [make_material('HW / '+name,*rest) for name,*rest in specs]


def basis_from_z(axis, reference=UP):
    z = Vector(axis).normalized()
    if abs(reference.dot(z)) > .94:
        reference = Vector((0,1,0))
    x = reference.cross(z).normalized()
    return x,z.cross(x).normalized(),z


class Geometry:
    def __init__(self, mats):
        self.mats = mats
        self.verts, self.faces, self.indices, self.smooth = [], [], [], []
        self.axes = None

    def frame(self, center=None, axes=None):
        self.axes = (Vector(center), *axes) if axes is not None else None

    def vertices(self, points):
        start = len(self.verts)
        if self.axes:
            p,x,y,z = self.axes
            self.verts.extend(tuple(p+a*x+b*y+c*z) for a,b,c in points)
        else:
            self.verts.extend(tuple(point) for point in points)
        return start

    def face(self, verts, mat, smooth=False):
        self.faces.append(tuple(verts))
        self.indices.append(mat)
        self.smooth.append(smooth)

    def clipped_box(self, p, size, mat, bevel=0.12):
        x,y,z = p
        a,b,h = (s/2 for s in size)
        c = min(a,b)*bevel
        shape = ((-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c))
        s = self.vertices((x+u,y+v,z+w) for w in (-h,h) for u,v in shape)
        self.face([s+i for i in reversed(range(8))], mat)
        self.face([s+8+i for i in range(8)], mat)
        for i in range(8):
            j=(i+1)%8
            self.face((s+i,s+j,s+8+j,s+8+i),mat)

    def profile(self,a,b,levels,mat,sides=12,smooth=True,phase=0):
        a,b=Vector(a),Vector(b)
        u,v,d=basis_from_z(b-a)
        rings=[(math.cos(i*TAU/sides+phase)*u+math.sin(i*TAU/sides+phase)*v) for i in range(sides)]
        s=self.vertices(a+t*(b-a)+r*rr for t,r in levels for rr in rings)
        self.face((s+i for i in reversed(range(sides))),mat)
        for j in range(len(levels)-1):
            for i in range(sides):
                n=(i+1)%sides
                self.face((s+j*sides+i,s+j*sides+n,s+(j+1)*sides+n,s+(j+1)*sides+i),mat,smooth)
        self.face((s+(len(levels)-1)*sides+i for i in range(sides)),mat)

    def rod(self,a,b,r,mat,sides=6):
        self.profile(a,b,((0,r),(1,r)),mat,sides)

    def cylindrical_tile(self,x,y,lo,hi,a0,a1,r,mat):
        """Six longitudinal strips hold specularity across a curved jacket panel."""
        seg=5
        s=self.vertices((x+math.cos(a0+(a1-a0)*j/seg)*rr,
                         y+math.sin(a0+(a1-a0)*j/seg)*rr,z)
                        for rr in (r-.14,r) for z in (lo,hi) for j in range(seg+1))
        level=seg+1
        for j in range(seg):
            a,b=s+2*level+j,s+3*level+j
            self.face((a,a+1,b+1,b),mat,False)
            self.face((s+j,s+j+1,a+1,a),mat)
            self.face((s+level+j,b,b+1,s+level+j+1),mat)
        self.face((s,s+2*level,s+3*level,s+level),mat)
        self.face((s+seg,s+level+seg,s+3*level+seg,s+2*level+seg),mat)

    def arc_wall(self, r0,r1,z0,z1,start,end,mat,count=23):
        s=self.vertices((r*math.cos(start+(end-start)*i/count),r*math.sin(start+(end-start)*i/count),z)
                        for i in range(count+1) for r,z in ((r0,z0),(r1,z0),(r1,z1),(r0,z1)))
        for i in range(count):
            for k in range(4):
                n=(k+1)%4
                self.face((s+i*4+k,s+(i+1)*4+k,s+(i+1)*4+n,s+i*4+n),mat)
        self.face((s+3,s+2,s+1,s),mat)
        self.face((s+count*4+i for i in range(4)),mat)

    def finish(self,name,coll):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts,[],self.faces)
        for m in self.mats:
            mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',self.indices)
        mesh.polygons.foreach_set('use_smooth',self.smooth)
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        coll.objects.link(obj)
        return obj


def add_curve(coll, name, mat, paths, radius, resolution=1):
    curve=bpy.data.curves.new(name,'CURVE')
    curve.dimensions='3D'
    curve.resolution_u=1
    curve.bevel_depth=radius
    curve.bevel_resolution=resolution
    curve.materials.append(mat)
    for line,weight in paths:
        spline=curve.splines.new('POLY')
        spline.points.add(len(line)-1)
        for pt,v in zip(spline.points,line):
            pt.co=(*v,1)
            pt.radius=weight
    obj=bpy.data.objects.new(name,curve)
    coll.objects.link(obj)
    return obj


def jacket_panels(g,equip,x,y,lo,hi,r,base,rng):
    sectors=rng.randint(13,18)
    start=rng.uniform(-.65,.65)
    for i in range(sectors):
        a=start+i*TAU/sectors
        splits=(lo,lo+(hi-lo)*rng.uniform(.35,.72),hi) if rng.random()<.67 else (lo,hi)
        for low,high in zip(splits,splits[1:]):
            m=rng.choices((base,13,14,11,15),weights=(74,14,7,3,2))[0] if base==4 else rng.choices((base,15,11),weights=(67,27,6))[0]
            g.cylindrical_tile(x,y,low+.11,high-.12,a+.009,a+TAU/sectors-.009,r+.20+rng.uniform(-.034,.07),m)
        theta=a+.52*TAU/sectors
        normal=Vector((math.cos(theta),math.sin(theta),0))
        tan=Vector((-math.sin(theta),math.cos(theta),0))
        center=Vector((x,y,(lo+hi)*.50))+normal*(r+.32)
        equip.frame(center,(tan,UP,normal))
        if rng.random()<.35:
            equip.clipped_box((0,0,.075),(rng.uniform(.9,2.6),rng.uniform(1.5,3.8),.16),11,.49)
            if rng.random()<.62:
                equip.profile((0,0,.12),(0,0,.28),((0,.46),(.3,.54),(1,.46)),6,9,False)
        if rng.random()<.24:
            for j in range(rng.randint(2,5)):
                equip.clipped_box((-.8+j*.185,rng.uniform(-.04,.04),.045),(.08,.63,.07),4 if m in (12,15) else 5)
        equip.frame()


def domes_and_valves(g,equip,x,y,z_end,sign,r,length,rng):
    # Nested endcap petals follow the spun vessel profile. A black slotted iris
    # and its bolted purge flange sit on the tip; externally accessible valves
    # are connected to the fore/aft service manifolds.
    rows=((.017,.51),(.05,.83),(.089,.975),(.122,1.0))
    for j in range(3):
        f0,r0=rows[j]; f1,r1=rows[j+1]
        sectors=(15,21,27)[j]
        phase=j*.182
        for i in range(sectors):
            a=TAU*i/sectors+phase
            a0=a+.010; a1=a+TAU/sectors-.010
            t0=.028; t1=.971
            count=4
            s=g.vertices((x+(r*(r0+(r1-r0)*t)+.17)*math.cos(a0+(a1-a0)*k/count),
                          y+(r*(r0+(r1-r0)*t)+.17)*math.sin(a0+(a1-a0)*k/count),
                          z_end-sign*length*(f0+t*(f1-f0)))
                         for t in (t0,t1) for k in range(count+1))
            m=rng.choices((4,13,14,11),(55,32,8,5))[0]
            for k in range(count):
                face=(s+k,s+k+1,s+count+2+k,s+count+1+k)
                g.face(face if sign<0 else face[::-1],m)
    g.profile((x,y,z_end+sign*1.29),(x,y,z_end+sign*2.0),((0,.47*r),(.65,.47*r),(1,.44*r)),11,32)
    g.profile((x,y,z_end+sign*2.01),(x,y,z_end+sign*2.46),((0,.36*r),(.2,.37*r),(1,.36*r)),0,32)
    for i in range(12):
        a=TAU*i/12
        nx,ny=math.cos(a),math.sin(a)
        p=Vector((x+.41*r*nx,y+.41*r*ny,z_end+sign*2.11))
        equip.rod(p,p+Vector((0,0,sign*.25)),.19,6,6)
    for i in range(-5,6):
        cy=i*.50
        l=2*math.sqrt(max(.02,(r*.29)**2-cy**2))
        equip.clipped_box((x,y+cy,z_end+sign*2.55),(l,.21,.18),3,.35)


def pressure_car(mats, intricate):
    """Rail running through the exposed drive bogies. Three pressure vessels share a dorsal keel."""
    title='Pelagic / edit carrier masters' if intricate else 'Ore and fluid transfer / carrier master'
    master=collection(title)
    bodies=Geometry(mats)
    gear=Geometry(mats)
    equip=Geometry(mats)
    rng=random.Random(2049)
    # Bogies sit on the cable axis, with split hexagonal armature to one side.
    for z in (-50,50):
        for side in (-1,1):
            cy=side*(9.08 if intricate else 12.4)
            gear.clipped_box((12,cy,z),(25,7.5,20),0,.36)
            gear.clipped_box((9,cy,z+1),(25,8.7,8.7),11,.45)
            for dz in (-5.2,5.2):
                gear.profile((-5.5,cy,z+dz),(6.3,cy,z+dz),
                             ((0,4.8),(.12,6),(.26,6),(.38,5.1),(.68,5.1),(.79,6),(.91,6),(1,4.8)),3,16)
                gear.rod((5.9,cy,z+dz),(8.0,cy,z+dz),1.9,6,10)
        gear.clipped_box((20,0,z),(8,29,18),3,.46)
        gear.clipped_box((21,0,z+10),(6,27,2.3),12,.22)
    # Outboard tanks span the full length; a smaller centreline vessel is staggered.
    tank_layout=((36,-11.8,-3,10.7,93),(36,11.8,-3,10.7,93),(52,0,10,8.8,76))
    for x,y,zc,r,l in tank_layout:
        lo=zc-l/2; hi=zc+l/2
        body_profile=((0,.24*r),(.018,.54*r),(.053,.84*r),(.09,.975*r),(.13,r),(.87,r),(.91,.975*r),(.947,.84*r),(.982,.54*r),(1,.24*r))
        bodies.profile((x,y,lo),(x,y,hi),body_profile,11,40 if intricate else 16)
        count=7 if intricate else 4
        for i in range(count):
            f0=.125+i*.75/count; f1=f0+.75/count-.010
            m=4 if i!=(2 if x>45 else 1) else 12
            bodies.profile((x,y,lo+l*f0),(x,y,lo+l*f1),((0,r*.992),(.05,r*1.018),(.95,r*1.018),(1,r*.992)),m,40 if intricate else 16)
            if intricate:
                jacket_panels(bodies,equip,x,y,lo+l*f0+.24,lo+l*f1-.25,r*1.018,m,rng)
            edgez=lo+l*f0+1.15
            bodies.rod((x,y,edgez),(x,y,edgez+.50),r*1.028,6,40 if intricate else 16)
        for z in (lo,hi):
            equip.rod((x,y,z-1.3),(x,y,z+1.3),r*.49,3,16)
            equip.rod((x,y,z-2.2),(x,y,z+2.2),r*.31,6,16)
            if intricate: domes_and_valves(bodies,equip,x,y,z,1 if z==hi else -1,r,l,rng)
    # The spine and triangular outer support frame are structural members, not decoration.
    gear.clipped_box((20,0,0),(7.1,13,104),0,.32)
    for y in (-19.5,19.5):
        gear.clipped_box((28,y,-3),(4.2,3.9,96),3,.24)
        for i in range(5):
            z=-46+i*18
            gear.rod((20,math.copysign(6,y),z),(28,y,z+14),1.45,3)
            gear.rod((28,y,z+14),(20,math.copysign(6,y),z+18),1.36,3)
            if intricate:
                gear.rod((28,y,z),(37,y,z+9),.78,6)
                gear.rod((37,y,z+9),(28,y,z+18),.78,6)
                equip.clipped_box((28,y,z+9),(5.0,4.7,1.1),6,.60)
    for z in (-36,-7,25):
        gear.clipped_box((50,0,z),(8.8,23,2),3,.40)
        gear.rod((50,-10,z),(36,-19,z),1.15,3)
        gear.rod((50,10,z),(36,19,z),1.15,3)
    # Flattened control cabin and service decks on the sunward face.
    gear.clipped_box((29,0,46),(16,27,12),0,.42)
    bodies.clipped_box((29,0,48),(16.6,26,5.7),4,.38)
    equip.clipped_box((29,0,51.4),(11,18,1.3),11,.13)
    if intricate:
        # Inspection spine above the outboard tank, with tubular guard posts and
        # alternating service desks. The deck stays clear of the thermal jackets.
        for y in (-4.4,4.4):
            gear.rod((62.5,y,-21),(62.5,y,42),.76,0,10)
            equip.rod((66.3,y,-21),(66.3,y,42),.29,6,8)
            for i in range(10):
                z=-20+i*6.8
                equip.rod((62.5,y,z),(66.3,y,z),.20,11,6)
                equip.rod((59,y,z),(62.5,y,z+2),.39,3,8)
                if i%3==0:
                    equip.clipped_box((63.3,y,z),(1.1,2.1,3.5),3)
                    equip.clipped_box((64.0,y,z+.62),(.24,.83,.82),9)
        for i in range(91):
            equip.clipped_box((62.4,0,-20+i*.67),(.44,8.4,.42),11,.04)
        # Service and loading gallery. Two narrow booms project beyond the heat
        # shielding; triangular webs keep the sky visible between its members.
        for side in (-1,1):
            y=side*22
            for j in range(2):
                z=-31+j*52
                shoulder=Vector((35,y,z))
                tip=Vector((40,y+side*10.6,z+6.1))
                for dz in (-1.35,1.35):
                    gear.rod(shoulder+Vector((0,0,dz)),tip+Vector((0,0,dz*.47)),.30,11,8)
                gear.rod(shoulder+Vector((3.6,0,0)),tip+Vector((.61,0,0)),.33,3,8)
                for k in range(5):
                    p=shoulder.lerp(tip,k/5);q=shoulder.lerp(tip,(k+1)/5)
                    equip.rod(p+Vector((0,0,.9)),q-Vector((0,0,.9)),.14,6,6)
                    equip.rod(p+Vector((2.0,0,0)),q+Vector((0,0,.9)),.14,6,6)
                gear.clipped_box(tip,(2.6,2.4,3.6),11,.42)
                equip.clipped_box(tip+Vector((0,side*1.3,0)),(.37,.27,1.23),9)
                equip.rod(tip,tip+Vector((-1,side*2.1,0)),.27,6,8)
            # Coolant loop exchanger fin stacks live in three short banks.
            for n in range(3):
                z=-25+n*18.0
                for j in range(2):
                    x=39+j*3.26
                    gear.clipped_box((x,y,z),(2.9,1.9,10.5),0,.30)
                    for k in range(28):
                        equip.clipped_box((x,y+side*.98,z-4.9+k*.355),(2.8,.88,.104),3,.15)
                    equip.rod((x-1.5,y+side*1.15,z-4.95),(x-1.5,y+side*1.15,z+4.95),.20,6,8)
            # Grouped lighting occurs only at the habitation node on the quay.
            gear.clipped_box((40,y+side*1.96,28),(6.5,3.5,6.9),3,.35)
            for row in range(2):
                for k in range(9):
                    if rng.random()<.17: continue
                    equip.clipped_box((37.8+k*.52,y+side*3.74,26.5+row*.75),(.32,.13,.28),10 if k%5 else 9)
        # Slender transfer ducts and hard-line harness feed the far tank dome.
        for i in range(5):
            theta=math.radians(-35+i*7)
            nx,ny=math.cos(theta),math.sin(theta)
            points=[(52+rr*nx,rr*ny,z) for z,rr in ((-22,9.5),(-17,10.15),(13,10.15),(14.4,10.8),(17,10.8),(18.6,10.15),(32,10.15),(37.8,9.65))]
            for a,b in zip(points,points[1:]):equip.rod(a,b,.25 if i==0 else .19,6 if i%2 else 5,8)
            for k in range(8):
                z=-12+k*5.0
                equip.rod((52+10.15*nx,10.15*ny,z),(52+10.15*nx,10.15*ny,z+.23),.31,3,9)
        for y in (-18.8,18.8):
            for i in range(3):
                z=-39+i*18.7
                # Asymmetric rows of accumulator bottles behind the exchanger racks.
                cy=y*1.17
                equip.profile((44,cy,z),(44,cy,z+13),((0,.53),(.08,1.8),(.19,2.05),(.84,2.05),(.94,1.72),(1,.60)),13,14)
                equip.rod((44,cy,z+3),(44,cy,z+3.7),2.17,6,14)
                equip.rod((44,cy,z+9.5),(44,cy,z+10.1),2.17,6,14)
                gear.rod((39,y*.95,z+5),(44,cy,z+5),1.05,3)
        # Sensor masts, fender rail and cabin panel glazing, all connected to the keel.
        for y in (-10,10):
            for k in range(12):
                z=-43+k*7.5
                equip.clipped_box((16.8,y*.67,z),(2.2,2.0,1.1),11,.55)
                if k%3==0: equip.clipped_box((15.6,y*.67,z),(.30,.62,.50),10)
            equip.rod((29,y,52.1),(30.7,y,61.9),.33,6,8)
            equip.rod((30.7,y,61.9),(31.1,y,66.7),.16,3,6)
        # Drive-head maintenance plates with standoff ducts, bolt heads and
        # recessed access lights. Each wing is supported by two diagonal rams.
        for z in (-50,50):
            for y in (-12.1,12.1):
                side=math.copysign(1,y)
                for dx in range(4):
                    for dz in range(3):
                        v=Vector((1.5+dx*4.3,y+side*.44,z-6+dz*4.6))
                        gear.clipped_box(v,(3.8,.36,3.9),rng.choice((11,11,3,13)),.12)
                        if (dx+dz)%3==1:
                            equip.clipped_box(v+Vector((0,side*.24,0)),(1.7,.16,.47),0)
                for j in (-1,1):
                    equip.rod((2.8,y+side*.73,z+j*7.7),(16,y+side*.73,z+j*7.7),.29,6,8)
                    equip.rod((16,y+side*.73,z+j*7.7),(18.7,y+side*.73,z+j*4.7),.28,6,8)
                    gear.rod((16,y*.75,z+j*7.6),(24,y*.54,z+j*12.6),.84,0,8)
                for j in range(9):
                    equip.clipped_box((21.5,-9+j*2.2,z+10.7),(5.1,1.62,.46),11)
        for k in range(6):
            y=-8+k*3
            equip.clipped_box((36,y,47.7),(.82,1.9,3.1),0,.42)
            equip.clipped_box((36.47,y,48.3),(.18,1.3,1.2),8,.32)
        for side in (-1,1):
            for col in range(3):
                for row in range(3):
                    y=side*(1.12+col*2.65)
                    x=25.6+row*3.30
                    equip.clipped_box((x,y,52.09),(3.01,2.42,.14),rng.choice((3,11,13)),.16)
                    if (row+col)%3==0:
                        for slit in range(6):
                            equip.clipped_box((x-1.0+slit*.37,y,52.18),(.16,1.6,.048),0)
                    elif row==1:
                        equip.clipped_box((x,y,52.19),(1.12,.76,.12),6,.4)
                    for bolt in (-1,1):
                        equip.rod((x+bolt*1.19,y+.9,52.15),(x+bolt*1.19,y+.9,52.24),.105,6,7)
            for k in range(17):
                equip.clipped_box((21.1,side*(.76+k*.67),49.56),(.49,.44,.22),3,.19)
        # Exposed equipment feed at the cable bogie's forward weather cover.
        for k in range(5):
            x=14.9+k*1.26
            y=-11.3+k*.49
            for a,b in (((x,y,55),(x,y,58.1)),((x,y,58.1),(x+.7,y+1.4,59.0)),((x+.7,y+1.4,59.0),(x+.7,y+9.5,59.0)),((x+.7,y+9.5,59.0),(x,y+11.2,58.3))):
                equip.rod(a,b,.19,5 if k==1 else 3,8)
            gear.clipped_box((x,y,54.4),(1.4,1.5,2.3),11)
        equip.profile((31,4,51),(31,4,54.7),((0,3.60),(.35,3.80),(.65,2.6),(1,1.1)),13,24)
        equip.profile((31,-3,51),(31,-3,53.3),((0,2.3),(.30,2.1),(1,.5)),11,18)
        for y in (-1,1):
            # External transfer risers with elbows and thermal expansion joints.
            for j in range(3):
                cy=y*(14.5+j*2.5)
                x=40+j*1.75
                points=((x,cy,-45),(x+2,cy,-40),(x+2,cy,-18),(x+3.2,cy,-14),(x+3.2,cy,26),(x,cy,31),(x,cy,38))
                for a,b in zip(points,points[1:]): equip.rod(a,b,.52,5 if j==1 else 6,8)
                for z in (-34,-24,-4,13,23): equip.rod((x+2,cy,z),(x+2,cy,z+.63),.86,3,8)
            # Heat-exchanger comb and inspection slit running below the cabin.
            equip.clipped_box((20,y*8.8,17),(4,1.2,40),0,.32)
            for j in range(23):
                equip.clipped_box((21.3,y*9.5,-2+j*1.66),(12,1.1,.59),11,.17)
            for j in range(12):
                equip.clipped_box((23.1+j*.98,y*13.08,48.5),(.63,.22,.52),10 if j%5 else 9)
            for j in range(6):
                equip.clipped_box((26+j*1.06,y*12.93,46.8),(.52,.23,.28),10)
            # Pull-out pod at the lower end, pipes leading to a cargo manifold.
            gear.clipped_box((30,y*10,-51.0),(10.9,8.2,5.5),11,.32)
            for j in range(4):
                equip.rod((26.8+1.8*j,y*10,-54),(26.8+1.8*j,y*10,-56.4),.73,6,8)
        for i in range(13):
            z=-37+i*5.0
            gear.clipped_box((18,0,z),(4.5,11.3,.64),6,.25)
        for i in range(7):
            x=24.2+i*1.35
            equip.clipped_box((x,-6,52.15),(0.60,5.0,.35),12)
        for y in (-17,17):
            equip.rod((23,y,48),(24,y,58),.48,3,8)
            equip.rod((24,y,58),(24,y,59),.5,9,8)
    obj_b=bodies.finish('Vessels | ceramic jackets and removable sections',master)
    obj_g=gear.finish('Chassis | cable bogies, keel and compression truss',master)
    obj_e=equip.finish('Fittings | manifolds, couplers and service lighting',master)
    if intricate:
        for obj,width in ((obj_b,.048),(obj_g,.19),(obj_e,.065)):
            mod=obj.modifiers.new('Machined edges','BEVEL')
            mod.width=width
            mod.segments=2
            mod.limit_method='ANGLE'
            mod.angle_limit=math.radians(38)
            mod.harden_normals=True
    return master


class Cable:
    """Low-gravity loaded cable. The cubic interpolant is almost a free span."""
    def __init__(self,p0,p3,bow):
        self.p0,self.p3=Vector(p0),Vector(p3)
        self.p1=self.p0.lerp(self.p3,.27)+bow*.82
        self.p2=self.p0.lerp(self.p3,.68)+bow

    def point(self,t):
        s=1-t
        return s*s*s*self.p0+3*t*s*s*self.p1+3*t*t*s*self.p2+t*t*t*self.p3

    def axis(self,t):
        s=1-t
        return (s*s*(self.p1-self.p0)+2*t*s*(self.p2-self.p1)+t*t*(self.p3-self.p2)).normalized()


def instance_car(master, coll, name, cable, t, scale):
    obj=bpy.data.objects.new(name,None)
    obj.instance_type='COLLECTION'
    obj.instance_collection=master
    obj.empty_display_type='PLAIN_AXES'
    obj.empty_display_size=8
    obj.location=cable.point(t)
    x,y,z=basis_from_z(cable.axis(t))
    obj.rotation_mode='QUATERNION'
    obj.rotation_quaternion=Matrix((x,y,z)).transposed().to_quaternion()
    obj.scale=(scale,)*3
    obj['path_start']=list(cable.p0)
    obj['path_handle_1']=list(cable.p1)
    obj['path_handle_2']=list(cable.p2)
    obj['path_end']=list(cable.p3)
    obj['path_factor']=t
    coll.objects.link(obj)
    return obj


def geography():
    texture=Path(__file__).resolve().parents[1]/'textures'/'Earth'/'ocean-mask.png'
    if not texture.is_file(): return None
    # Load once into a byte array in one bulk operation. bpy pixels[n] is slow.
    import numpy as np
    img=bpy.data.images.load(str(texture),check_existing=True)
    w,h=img.size
    buf=np.empty(w*h*4,dtype=np.float32)
    img.pixels.foreach_get(buf)
    mask=(buf.reshape(h,w,4)[:,:,0]>.5).astype('uint8')
    today=mask.copy()
    flooded=texture.with_name('tidal-lowlands.png')
    if flooded.is_file():
        water=bpy.data.images.load(str(flooded),check_existing=True)
        if tuple(water.size)==(w,h):
            water.pixels.foreach_get(buf)
            mask |= buf.reshape(h,w,4)[:,:,0]>.5
    return today,mask


def ocean_at(mask,angle,lat):
    if mask is None:
        ocean=math.sin(angle*9.3+lat*7)>.1
        return ocean,ocean
    lon=(math.degrees(angle)-EARTH_MERIDIAN+180)%360
    h,w=mask[0].shape
    y=int((math.degrees(lat)+90)*h/180)%h
    x=int(lon*w/360)%w
    return bool(mask[0][y,x]),bool(mask[1][y,x])


def headworks(g,center,wall_angle,factor):
    # Local Z points into the transfer gap; piles extend behind the pressure wall.
    inward=Vector((-math.cos(wall_angle),-math.sin(wall_angle),0))
    g.frame(center,basis_from_z(inward))
    def box(p,sz,m,bev=.18): g.clipped_box(tuple(i*factor for i in p),tuple(i*factor for i in sz),m,bev)
    box((0,0,0),(.40,.30,.39),0,.25)
    box((0,0,.16),(.32,.23,.12),3,.25)
    for side in (-1,1):
        box((.10*side,0,.229),(.07,.24,.12),11,.26)
        box((.10*side,0,.299),(.05,.18,.03),6,.24)
    for y in (-.064,.064):
        g.profile((-.074*factor,y*factor,.253*factor),(.074*factor,y*factor,.253*factor),
                  ((0,.045*factor),(.12,.048*factor),(.2,.037*factor),(.8,.037*factor),(.88,.048*factor),(1,.045*factor)),3,12)
    for i in (-1,0,1):
        box((i*.027,.107,.229),(.014,.024,.005),9)


def ground_works(g,position,is_ocean,depth,pit_heading):
    normal=position.normalized()
    g.frame(position,basis_from_z(normal))
    if is_ocean:
        # Pump pontoons, sluice intakes and the long open-legged loading quay.
        g.clipped_box((0,0,.009),(.19*depth,.092*depth,.021),8,.48)
        for k in (-1,1):
            g.clipped_box((0,k*.051*depth,.005),(.23*depth,.013*depth,.016),3,.33)
        for k in range(4):
            g.clipped_box((-.055*depth+k*.032*depth,0,.022),(.019*depth,.060*depth,.016),3,.33)
    else:
        # Stepped asymmetric open cuts, with one haul ramp opening the crescent.
        start=pit_heading
        for j in range(3):
            radius=(.080+j*.016)*depth
            g.arc_wall(radius,radius+.012*depth,.001,.005+(2-j)*.0015,start+j*.08,start+4.13+j*.13,7,18)
        g.clipped_box((0,0,.011),(.12*depth,.094*depth,.025),0,.18)
        g.clipped_box((-.033,0,.031),(.042,.061,.024),3,.36)
    g.profile((0,0,.008),(0,0,.083*depth),((0,.033*depth),(.17,.036*depth),(.30,.028*depth),(.40,.015*depth),(.82,.012*depth),(.9,.018*depth),(1,.013*depth)),3,9)
    for j in range(3):
        a=j*TAU/3
        g.rod((.065*depth*math.cos(a),.065*depth*math.sin(a),.012),(0,0,.059*depth),.0058,3)
        g.clipped_box((.057*depth*math.cos(a),.057*depth*math.sin(a),.019),(.009,.01,.004),9)


def build():
    rng=random.Random(SEED)
    coll=collection('03 | Harvest · the suspended ocean',bpy.context.scene.collection)
    routes=collection('03.1 | Loaded cable spans',coll)
    termini=collection('03.2 | Ground concessions and ring winches',coll)
    traffic=collection('03.3 | Freight carriers',coll)
    mats=palette()
    earth=geography()
    cargo_master=pressure_car(mats,False)
    hero_master=pressure_car(mats,True)
    ground,ring=Geometry(mats),Geometry(mats)
    path_batches=[[] for i in range(4)]
    fine=[]
    contract_count=43
    wire_count=0
    transit_count=0
    for h in range(contract_count+1):
        hero=h==contract_count
        a=math.radians(-79) if hero else TAU*(h+rng.uniform(-.36,.36))/contract_count
        drift=math.radians(30)*math.sin(3*a+.42)+math.radians(15)*math.cos(7*a)+rng.uniform(-.19,.19)
        ground_a=math.radians(-117) if hero else a+drift
        lat=math.radians(-6) if hero else rng.uniform(-.88,.88)
        dock_z=1.36 if hero else rng.uniform(-1.53,1.53)
        count=1 if hero else rng.choices([2,3,4,5,6,7],[10,15,24,26,15,10])[0]
        group_spread=rng.uniform(.013,.036)
        side_swing=rng.uniform(-.18,.18)
        if not hero and h%4==1: side_swing+=.18
        normal=Vector((math.cos(lat)*math.cos(ground_a),math.cos(lat)*math.sin(ground_a),math.sin(lat)))
        position=normal*EARTH_RADIUS
        deposit_scale=rng.uniform(.66,1.40)
        old_sea,is_sea=ocean_at(earth,ground_a,lat)
        pit_heading=0 if old_sea else rng.uniform(-2,2)
        ground_works(ground,position,is_sea,deposit_scale,pit_heading)
        for k in range(count):
            spread=k-(count-1)*.5
            angle=a+spread*group_spread
            if not hero and k==count-1 and h%2==1: angle+=side_swing
            z=dock_z+spread*.120+rng.uniform(-.13,.13) if not hero else dock_z
            z=min(1.91,max(-1.91,z))
            v=Vector((math.cos(angle),math.sin(angle),0))
            # Foundation sits within the r=15.05 inner hull; guide lips project inward.
            wall_center=v*15.045+z*UP
            factor=1.0 if hero else rng.uniform(.47,1.14)
            headworks(ring,wall_center,angle,factor)
            ring_tip=wall_center-v*.281*factor
            side,top,_=basis_from_z(normal)
            # Different sockets are placed around the terrestrial tower cap.
            land_tip=position+normal*.067*deposit_scale+side*(spread*.0055*deposit_scale)+top*rng.uniform(-.008,.008)*deposit_scale
            bow=Vector((-v.y,v.x,0))*(.028*spread+(.10 if hero else rng.uniform(-.18,.18)))+UP*(.05 if hero else rng.uniform(-.13,.32))
            span=Cable(land_tip,ring_tip,bow)
            category=0 if k==0 else (1 if k==1 else rng.choices([1,2,3],[1,3,4])[0])
            width=(.0124,.0092,.0062,.0042)[category]*rng.uniform(.83,1.19)
            if hero: width=.00285
            path_batches[category].append(([span.point(step/16) for step in range(17)],width))
            wire_count+=1
            if hero:
                # The close shot resolves individual armouring strands on this main rope.
                # Confine the visibly helical section to the freight car's neighbourhood;
                # continue the six straight strands through the full run.
                for strand in range(6):
                    samples=[i/60 for i in range(61) if i/60<.637 or i/60>.725]
                    samples+= [.632+k*.097/245 for k in range(246)]
                    samples=sorted(set(samples))
                    line=[]
                    for t in samples:
                        pos=span.point(t); ax,ay,_=basis_from_z(span.axis(t))
                        phase=TAU*strand/6 + TAU*min(.097,max(0,t-.632))*250
                        line.append(pos+.00272*(ax*math.cos(phase)+ay*math.sin(phase)))
                    fine.append((line,1.))
                obj=instance_car(hero_master,traffic,'H01 | Pelagic freight carrier',span,.685,.001)
                obj.rotation_quaternion=obj.rotation_quaternion@Quaternion((0,0,1),math.radians(128))
                obj['roll_about_cable_degrees']=128.0
                obj['Function']='Atlantic water / volatiles carrier. Local +Z runs to the winch, local +X carries the vessels.'
                obj['Centre of vessels (local km)']=[35.0,0.0,0.0]
                obj['Radius of main cable (BU)']=.0038
                obj['Atlantic intake world']=list(land_tip)
                obj['Ring terminal world']=list(ring_tip)
                transit_count+=1
            elif k<2 and rng.random()<.83:
                t=rng.uniform(.12,.88)
                for car in range(1+(rng.random()<.17)):
                    tc=min(.92,t+car*rng.uniform(.035,.075))
                    transit_count+=1
                    obj=instance_car(cargo_master,traffic,f'F{h+1:02d}.{k+1} / pressure train {car+1}',span,tc,rng.uniform(.00055,.00120))
                    obj['Line']=f'{h+1:02d}.{k+1}'
    names=('Load-bearing cable trunks','Main freight and return ropes','Secondary strands','Service and pilot cables')
    for i,paths in enumerate(path_batches):
        add_curve(routes,names[i],mats[1 if i in (0,2) else 2],paths,1,1 if i<2 else 0)
    add_curve(routes,'H01 / spiral-wound steel armour',mats[2],fine,.00109,1)
    ring.finish('Ring-wall machinery | foundations, capstans and guide mouths',termini)
    ground.finish('Terrestrial concessions | intake ports, open cuts and draw towers',termini)
    coll['Contract districts']=contract_count+1
    coll['Ground-to-wall cable spans']=wire_count
    coll['Freight carrier instances']=transit_count
    return coll
