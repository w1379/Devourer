"""The featured tidal intake. Local fabrication dimensions are in kilometres.

The Gulf pressure terminal is a removable detail layer over a single concession.
All four original freight splines and their exact sockets remain untouched.
"""
from math import atan2, cos, pi, sin, tau
from pathlib import Path
from random import Random

import bpy
from mathutils import Matrix, Vector

from harvest import Geometry, basis_from_z


GULF = Vector((2.629826546, -4.672334194, 3.441357851))
UP = Vector((0, 0, 1))
ROOT_NAME = '03.2b | Gulf concession • tidal caissons and draw frames'


def paint():
    result = []
    specs = [
        ('Fouled ballast and blast scale', (.047,.054,.055),.42,.68),
        ('Gunmetal • hydraulic iron', (.123,.151,.153),.62,.48),
        ('Zinc and naval grey', (.242,.286,.272),.58,.50),
        ('Chalked oxide primer', (.265,.142,.074),.48,.60),
        ('Worn ceramic armor', (.376,.357,.281),.37,.57),
        ('Machined chafe edges', (.365,.390,.375),.78,.33),
        ('Silted concrete', (.133,.142,.125),.1,.83),
        ('Pressure-jacket teal', (.078,.161,.173),.54,.47),
        ('Blackened grate wells', (.023,.032,.035),.40,.75),
        ('Tide-wet stone fill', (.071,.088,.080),.12,.86),
    ]
    plate=bpy.data.images.get('Empire_cast_steel.jpg')
    if plate is None:
        plate=bpy.data.images.load(str(Path(__file__).resolve().parents[1]/'textures/ironwork/Empire_cast_steel.jpg'))
    for title,rgb,metal,rough in specs:
        m=bpy.data.materials.new('Gulf | '+title);m.diffuse_color=(*rgb,1);m.use_nodes=True
        n=m.node_tree.nodes;link=m.node_tree.links.new
        b=next(nd for nd in n if nd.type=='BSDF_PRINCIPLED')
        b.location=(430,120);b.inputs['Metallic'].default_value=metal
        b.inputs['Roughness'].default_value=rough
        coord=n.new('ShaderNodeTexCoord');coord.location=(-1050,20)
        scale=n.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.location=(-825,190)
        scale.inputs[1].default_value=(.065,.065,.026)
        link(coord.outputs['Object'],scale.inputs[0])
        noise=n.new('ShaderNodeTexNoise');noise.location=(-620,220)
        noise.inputs['Scale'].default_value=3.1;noise.inputs['Detail'].default_value=4.8
        link(scale.outputs[0],noise.inputs['Vector'])
        palette=n.new('ShaderNodeValToRGB');palette.location=(-340,280)
        palette.color_ramp.elements[0].position=.26
        palette.color_ramp.elements[0].color=(*(k*.38 for k in rgb),1)
        e=palette.color_ramp.elements.new(.46);e.color=(*(k*.74 for k in rgb),1)
        palette.color_ramp.elements[-1].position=.72
        palette.color_ramp.elements[-1].color=(*(min(1,k*1.35) for k in rgb),1)
        link(noise.outputs['Fac'],palette.inputs[0])
        uv=n.new('ShaderNodeVectorMath');uv.operation='SCALE';uv.location=(-825,-150)
        uv.inputs['Scale'].default_value=.037;link(coord.outputs['Object'],uv.inputs[0])
        atlas=n.new('ShaderNodeTexImage');atlas.image=plate;atlas.projection='BOX';atlas.projection_blend=.11
        atlas.location=(-605,-170);link(uv.outputs[0],atlas.inputs['Vector'])
        tint=n.new('ShaderNodeMixRGB');tint.location=(-45,210);tint.blend_type='MULTIPLY'
        tint.inputs[0].default_value=.34
        link(palette.outputs[0],tint.inputs[1]);link(atlas.outputs[0],tint.inputs[2])
        link(tint.outputs[0],b.inputs['Base Color'])
        scale_noise=n.new('ShaderNodeTexNoise');scale_noise.location=(-330,-170)
        scale_noise.inputs['Scale'].default_value=3.1;scale_noise.inputs['Detail'].default_value=3.1
        link(coord.outputs['Object'],scale_noise.inputs[0])
        bump=n.new('ShaderNodeBump');bump.location=(0,-80);bump.inputs['Strength'].default_value=.19
        bump.inputs['Distance'].default_value=.00013
        link(scale_noise.outputs['Fac'],bump.inputs['Height']);link(bump.outputs[0],b.inputs['Normal'])
        result.append(m)
    for name,rgb,power in [('Sodium task lamps',(1,.40,.115),2.8),('White gantry beacons',(.71,.87,1),2.15),
                           ('Hazard red',(.84,.058,.018),1.9)]:
        m=bpy.data.materials.new('Gulf | '+name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
        bs=next(nd for nd in m.node_tree.nodes if nd.type=='BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Emission Color'].default_value=(*rgb,1)
        bs.inputs['Emission Strength'].default_value=power;result.append(m)
    return result


class Works(Geometry):
    def deck(self,x,y,z,ln,w,h,mat,cut=.22):
        """Quay armor and cast covers, beveled on both their plan and section."""
        zx=min(h*.21,.38);a,b=ln*.5,w*.5
        cut=min(a,b)*cut
        shape=[(-a+cut,-b),(a-cut,-b),(a,-b+cut),(a,b-cut),(a-cut,b),
               (-a+cut,b),(-a,b-cut),(-a,-b+cut)]
        s=self.vertices((x+u*k,y+v*k,z+t) for k,t in [(.985,0),(1,zx),(1,h-zx),(.983,h)]
                        for u,v in shape)
        self.face([s+j for j in reversed(range(8))],mat)
        for layer in range(3):
            for i in range(8):
                j=(i+1)%8;k=s+layer*8
                self.face((k+i,k+j,k+j+8,k+i+8),mat)
        self.face([s+24+i for i in range(8)],mat)

    def path(self,points,r,mat,sides=8):
        for p,q in zip(points,points[1:]):
            if (Vector(q)-Vector(p)).length>.01:self.rod(p,q,r,mat,sides)

    def girder(self,a,b,w,h,mat):
        p,q=Vector(a),Vector(b);ex,ey,along=basis_from_z(q-p)
        shape=[-ex*w/2-ey*h/2,ex*w/2-ey*h/2,ex*w/2+ey*h/2,-ex*w/2+ey*h/2]
        i=self.vertices(pt+v for pt in (p,q) for v in shape)
        self.face((i+3,i+2,i+1,i),mat);self.face(tuple(i+k for k in range(4,8)),mat)
        for k in range(4):
            j=(k+1)%4;self.face((i+k,i+j,i+4+j,i+4+k),mat)

    def frame_truss(self,a,b,w0,w1,depth,bays,chord,mat=2,service=True):
        p,q=Vector(a),Vector(b);ex,ey,axis=basis_from_z(q-p)
        rings=[]
        for j in range(bays+1):
            f=j/bays;cw=(1-f)*w0+f*w1
            center=p.lerp(q,f)
            ring=[center+ex*x*cw*.5+ey*y*depth*.5 for x,y in
                  [(-1,-1),(1,-1),(1,1),(-1,1)]]
            rings.append(ring)
            for k in range(4):
                self.girder(ring[k],ring[(k+1)%4],chord,chord*.75,1)
            if j in (0,bays//2,bays):
                for corner in ring:
                    self.profile(corner-axis*chord,corner+axis*chord,
                                 [(0,chord*.89),(.18,chord*1.06),(.84,chord*1.06),(1,chord*.89)],5,8)
        for j in range(bays):
            for k in range(4):
                m=(k+1)%4
                self.rod(rings[j][k],rings[j+1][k],chord*.79,mat,8)
                low,hi=(k,m) if (j+k)%2 else (m,k)
                self.girder(rings[j][low],rings[j+1][hi],chord*.68,chord*.42,mat)
                if service and j%3==1 and k<2:
                    self.girder(rings[j][hi],rings[j+1][low],chord*.42,chord*.29,1)
        if service:
            for n in [-1,1]:
                self.rod(p+ey*depth*.38+ex*n*.44,q+ey*depth*.38+ex*n*.44,chord*.6,3,8)

    def hoop(self,center,axis,rad,minor,mat,n=32):
        center,axis=Vector(center),Vector(axis).normalized()
        ux,uy,_=basis_from_z(axis)
        s=self.vertices(center+(ux*cos(tau*i/n)+uy*sin(tau*i/n))*(rad+minor*cos(tau*j/6))
                        +axis*minor*sin(tau*j/6) for i in range(n) for j in range(6))
        for i in range(n):
            k=(i+1)%n
            for j in range(6):
                l=(j+1)%6;self.face((s+i*6+j,s+k*6+j,s+k*6+l,s+i*6+l),mat,True)


def district_geometry(mats):
    return {key:Works(mats) for key in ('foundations','steel','machines','pipeline','district','cables','lights')}


def ground_mask(obj):
    """Retain the original distant mesh and mask only this proxy by its local bounds."""
    mod=obj.modifiers.new('Gulf concession | use detailed terminal','NODES')
    tree=bpy.data.node_groups.new('Gulf concession | localized proxy replacement','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    mod.node_group=tree;n=tree.nodes;link=tree.links.new
    inp=n.new('NodeGroupInput');inp.location=(-530,180)
    pos=n.new('GeometryNodeInputPosition');pos.location=(-520,-70)
    dist=n.new('ShaderNodeVectorMath');dist.operation='DISTANCE';dist.inputs[1].default_value=GULF
    dist.location=(-310,-70);link(pos.outputs[0],dist.inputs[0])
    inside=n.new('ShaderNodeMath');inside.operation='LESS_THAN';inside.inputs[1].default_value=.23
    inside.location=(-100,-80);link(dist.outputs['Value'],inside.inputs[0])
    delete=n.new('GeometryNodeDeleteGeometry');delete.domain='POINT';delete.location=(120,180)
    link(inp.outputs[0],delete.inputs['Geometry']);link(inside.outputs[0],delete.inputs['Selection'])
    out=n.new('NodeGroupOutput');out.location=(330,180);link(delete.outputs[0],out.inputs[0])


def secure_cables(g,entries,rng):
    steel,mch,lines,lamps=g['steel'],g['machines'],g['cables'],g['lights']
    for idx,(p,axis,radius) in enumerate(entries):
        u,v,_=basis_from_z(axis)
        # The cable throats stagger longitudinally, distributing the four loads
        # over the crown and allowing access to the outer gland faces.
        stagger=(4,18,32,46)[idx]
        r=radius; start=p+axis*(stagger-8); end=p+axis*(stagger+15)
        mch.profile(start,end,[(0,r*1.48),(.13,r*1.57),(.38,r*1.53),(.53,r*1.28),
                              (.68,r*1.21),(.77,r*1.23),(.95,r*1.08),(1,r*1.01)],1,36)
        for t,rf,minor,mat in [(.10,1.56,.06,5),(.38,1.49,.059,3),(.65,1.245,.039,5),
                               (.76,1.25,.045,2),(.92,1.124,.032,5)]:
            mch.hoop(start.lerp(end,t),axis,r*rf,r*minor,mat)
        # Square lugs and clamping studs shine around the casting, each on its
        # own radial boss; fluted external gussets feed the pressure gland.
        for j in range(16):
            ang=tau*j/16; out=cos(ang)*u+sin(ang)*v
            a=start.lerp(end,.22)+out*r*1.51; b=start.lerp(end,.66)+out*r*1.22
            steel.rod(a,b,r*.052,2 if j%4 else 3,5)
            base=start.lerp(end,.13)+out*r*1.49
            mch.profile(base-axis*r*.12,base+axis*r*.12,[(0,r*.075),(.72,r*.075),
                         (.76,r*.124),(1,r*.124)],5,6,False)
        # Removable hemigland armor panels have a split seam for the live rope.
        for j in range(24):
            a0=tau*j/24+.012;a1=tau*(j+1)/24-.012
            t0,t1=.15,.35
            s=steel.vertices(start.lerp(end,t)+r*rr*(cos(a0+(a1-a0)*k/3)*u+
                             sin(a0+(a1-a0)*k/3)*v)
                             for t,rr in [(t0,1.553),(t0+.018,1.589),(t1-.018,1.572),(t1,1.548)]
                             for k in range(4))
            for row in range(3):
                for k in range(3):
                    k0=s+row*4+k
                    steel.face((k0,k0+1,k0+5,k0+4),rng.choice([1,2,2,2,5]) if j%7==0 else 2,False)
        if idx<2:
            # Two visible yoke cheeks joined by a transverse through-pin.
            for sign in [-1,1]:
                bot=p-axis*6+u*sign*r*1.32-UP*13
                top=p+axis*4+u*sign*r*1.32
                steel.girder(bot,top,r*.56,r*.84,2)
                mch.profile(top-u*r*.31,top+u*r*.31,[(0,r*.55),(.14,r*.55),
                           (.17,r*.47),(.82,r*.47),(.89,r*.58),(1,r*.58)],1,22)
                mch.hoop(top+u*sign*r*.325,u,r*.39,r*.054,5,20)
                face=top+u*sign*r*.34
                mch.profile(face,face+u*sign*r*.13,[(0,r*.29),(.27,r*.27),(1,r*.22)],2,12,False)
                for bolt in range(10):
                    angle=tau*bolt/10
                    stud=face+r*.43*(v*cos(angle)+axis*sin(angle))
                    mch.rod(stud,stud+u*sign*.64,.57,5,6)
                face_axis=(top-bot).normalized()
                for sidepoint in [-1,1]:
                    e=bot.lerp(top,.13)+u*sign*r*.32+axis*sidepoint*.95
                    f=e+face_axis*9.8
                    steel.girder(e,f,.44,.65,2)
                    for j in range(4):
                        point=e.lerp(f,(j+.5)/4)
                        mch.rod(point,point+u*sign*.60,.40,5,6)
                # Protected return-oil hose descends from the bearing onto the frame.
                mch.path([(top-axis*3.4+u*sign*3.25),(bot-axis*4.2+u*sign*3.25),
                          (bot-axis*4.8+u*sign*2.6-UP*2)],.30,3,7)
                lamps.rod(top+v*r*.41,top+v*r*.52,r*.078,10,6)
        # Large armored strands on the first visible 300 km. Their shallow lay
        # follows the *existing* poly-straight first cable span exactly.
        lay=28 if idx<2 else 16
        length=340. if idx<2 else 237.
        pitch=rng.uniform(104,136) if idx<2 else rng.uniform(65,99)
        head=stagger+13
        for j in range(lay):
            mark=[]
            for k in range(101):
                t=k/100;d=head+length*t;ang=tau*(j/lay+d/pitch)
                depth=r*(.972-.032*max(0.,(t-.88)/.12))
                out=u*cos(ang)+v*sin(ang)
                mark.append(p+axis*d+out*depth)
            # Swept, continuous profiles prevent the rope surface reading as a
            # series of joined cylinders in the foreground.
            rr=r*(.053 if idx<2 else .066)
            tubes=[]
            for k,point in enumerate(mark):
                tan=(mark[min(len(mark)-1,k+1)]-mark[max(0,k-1)]).normalized()
                ax,ay,_=basis_from_z(tan)
                taper=min(1.,(len(mark)-k)/12.)
                tube=[point+rr*taper*(cos(tau*n/5)*ax+sin(tau*n/5)*ay) for n in range(5)]
                tubes.append(lines.vertices(tube))
            mtl=(2,5,2,1,5,2,1,2,5)[j%9]
            for ip,iq in zip(tubes,tubes[1:]):
                for k in range(5):
                    l=(k+1)%5;lines.face((ip+k,ip+l,iq+l,iq+k),mtl,True)
        if idx<2:
            for dist in ([59.2,142.9] if idx==0 else [80.4,171.2]):
                collar=p+axis*dist
                mch.profile(collar-axis*.67,collar+axis*.67,
                            [(0,r*.98),(.15,r*1.024),(.83,r*1.024),(1,r*.98)],1,38)
                for j in range(8):
                    a=tau*(j+.27)/8;out=cos(a)*u+sin(a)*v
                    cc=collar+out*(r*1.027)
                    mch.rod(cc-axis*.58,cc+axis*.68,.24,2 if j%4 else 3,6)


def hall(g,x,y,z,ln,w,h,rng,axis_x=True):
    b,p,l=g['district'],g['pipeline'],g['lights']
    def pt(a,c,d):
        return (x+a if axis_x else x+c,y+c if axis_x else y+a,z+d)
    b.deck(x,y,z,ln if axis_x else w,w if axis_x else ln,h*.60,2 if rng.random()<.5 else 1)
    # A barrel-vaulted refinery roof with discrete structural seams.
    sections=14
    start=b.vertices(pt(a,cos(pi*j/sections)*w*.5,h*.60+sin(pi*j/sections)*h*.41)
                     for a in (-ln*.48,ln*.48) for j in range(sections+1))
    roof=rng.choice([2,2,3,4,7])
    for j in range(sections):
        b.face((start+j,start+j+1,start+sections+2+j,start+sections+1+j),roof)
    for k in range(max(3,int(ln/3.5))):
        a=-ln*.44+ln*.88*k/(max(3,int(ln/3.5))-1)
        roofline=[pt(a,cos(pi*j/8)*w*.51,h*.60+sin(pi*j/8)*h*.419) for j in range(9)]
        p.path(roofline,max(.075,w*.011),1,5)
    for k in range(max(2,int(ln/3.1))):
        a=-ln*.39+ln*.78*k/(max(2,int(ln/3.1))-1)
        for side in [-1,1]:
            q=pt(a,side*w*.503,h*.48)
            b.deck(*q,1.04 if axis_x else .11,.11 if axis_x else 1.04,h*.12,8)
            if rng.random()<.37:
                l.deck(q[0],q[1],q[2]+h*.10,.76 if axis_x else .15,.15 if axis_x else .76,.14,10)


def foundation(g,rng):
    f,steel,p,light=g['foundations'],g['steel'],g['pipeline'],g['lights']
    # Separate reclaimed spoil islands share a curved waterline. Local tangent
    # plane falls away from sea level by r²/2R at large radii.
    def sea(x,y):return -(x*x+y*y)/(2*6371.)
    areas=[(-4,0,118,118),(0,-90,87,85),(-57,41,68,89),(54,37,64,76),
           (23,107,69,84),(-46,-75,33,59),(64,-55,43,76)]
    for x,y,w,l in areas:
        bed=sea(x,y)
        f.deck(x,y,bed-4.2,w*1.04,l*1.04,5.1,9,.34)
        f.deck(x,y,bed-1.4,w,l,4.2,6,.32)
        f.deck(x,y,bed+2.68,w*.983,l*.983,.70,1,.32)
        # Expansion joints, cap stones, battered edge caissons, dock ladders.
        for side in (-1,1):
            ex=x+side*w*.482
            for j in range(max(5,int(l/6))):
                yy=y-l*.35+j*(l*.70)/(max(5,int(l/6))-1)
                f.deck(ex,yy,bed-1.,3.25,4.63,4.99,6,.20)
                f.deck(ex+side*1.39,yy,bed+.15,1.0,1.90,2.47,0)
                if j%4==0:
                    p.rod((ex,yy,bed+3.96),(ex,yy,bed+5.1),.14,3)
                    light.rod((ex,yy,bed+5.05),(ex,yy,bed+5.38),.21,10)
    # Long open breakwater arms with non-repeating concrete armor and seaward piles.
    for side in [-1,1]:
        prev=None
        for j in range(42):
            y=-144+j*6.85
            x=side*(82+.19*abs(y)+8*sin(y*.043+side))
            z=sea(x,y)
            f.deck(x,y,z-2.2,5.5,8.5,4.10,6,.45)
            if prev and j%9!=0:
                steel.girder(prev,(x,y,z+1.67),1.35,.68,1)
            for k in range(rng.randint(3,7)):
                xx=x+side*rng.uniform(1,4);yy=y+rng.uniform(-3.6,3.6)
                ang=rng.uniform(0,tau);lev=rng.uniform(.18,1.7);d=rng.uniform(1.18,2.49)
                for turn in (ang,ang+1.91):
                    steel.rod((xx,yy,z+lev),(xx+cos(turn)*d,yy+sin(turn)*d,z+lev-rng.uniform(.5,2.1)),
                              rng.uniform(.32,.58),6,5)
            prev=(x,y,z+1.67)


def main_frame(g,rng):
    s,m,p,l=g['steel'],g['machines'],g['pipeline'],g['lights']
    # Concrete pile caps and open-sided A-frame. The crossing load path stays
    # legible at long distance; each node resolves into plates and steelwork.
    foots=[(-48,-31),(-48,30),(32,-37),(31,36)]
    caps=[(-11,-12,72),(-11,11,72),(7,-11,74),(8,13,75)]
    for i,((x,y),cap) in enumerate(zip(foots,caps)):
        s.deck(x,y,2.7,24,19,6.3,6,.32)
        s.deck(x,y,8.8,17,13.2,3.3,1)
        for xx in [-5.8,5.8]:
            for yy in [-4.6,4.6]:
                m.profile((x+xx,y+yy,11.4),(x+xx,y+yy,13.6),[(0,1.0),(.5,1.0),
                          (.54,.68),(1,.68)],5,8)
        s.frame_truss((x,y,11.7),cap,11.3,7.2,8.0,8,1.05,2,True)
        toe=Vector((x,y,10.6))
        top=Vector(cap);direction=(top-toe).normalized()
        for offset in [-1.3,1.3]:
            bot=toe+Vector((offset,5.1,0)); end=top+Vector((offset,4.1,0))
            m.profile(bot,end,[(0,1.45),(.06,1.69),(.12,1.52),(.46,1.53),
                      (.48,1.1),(.76,1.12),(.80,.78),(1,.78)],1,12)
            for f in [.12,.27,.44,.73]:
                m.hoop(bot.lerp(end,f),direction,1.53 if f<.45 else 1.12,.17,5,16)
        # The approach stairways and landing platforms follow each battered leg.
        for j in range(1,8):
            q=toe.lerp(top,j/8);sx,sy,sz=q
            s.deck(sx,sy,sz,8.8,8.9,.56,1)
            for t in [-3.7,3.7]:
                p.rod((sx+t,sy-3.8,sz+.55),(sx+t,sy-3.8,sz+1.8),.123,2)
            p.rod((sx-3.7,sy-3.8,sz+1.8),(sx+3.7,sy-3.8,sz+1.8),.14,3)
            if j%3==0:l.deck(sx+3.58,sy-3.92,sz+1.35,.73,.51,.47,10)
    for height,width in [(24,58),(45,41),(65,29)]:
        for side in [-1,1]:
            y=width*.41*side;x0=-width*.62;x1=width*.34
            s.frame_truss((x0,y,height),(x1,y,height),3.1,3.1,2.7,6,.48,1,False)
    # Principal suspension yoke, grooved draw drums and a pair of bronze cheek plates.
    for side in [-1,1]:
        s.deck(-2,side*14,65,49,8.2,9.6,1,.36)
        s.deck(-2,side*14,72.9,46,8.45,2.3,2,.40)
        s.deck(-4,side*14,75.1,40,7.45,3.0,2,.48)
        for j in range(9):
            x=-20+j*4.32
            s.girder((x,side*17.7,65.8),(x+1.0,side*18.1,74.6),.79,.65,3 if j%4==0 else 5)
        for x in [-16,9]:
            a=(x,side*13,72.2);b=(x,side*19.1,72.2)
            m.profile(a,b,[(0,4.2),(.72,4.2),(.74,4.64),(.89,4.64),(.92,3.76),(1,3.76)],1,32)
            m.hoop(b,(0,1,0),3.05,.33,5,24)
    for x in [-15,7]:
        m.profile((x,-12.5,69.7),(x,12.5,69.7),
                  [(0,6.5),(.075,6.7),(.12,4.8),(.84,4.8),(.91,6.8),(1,6.7)],1,28)
        for k in range(12):
            m.hoop((x,-9.6+k*1.69,69.7),(0,1,0),4.84,.24,3 if k%5==0 else 5,28)
    # The massive slewing bearing supports the cheeks and drum cradle. Three
    # separate galleries and a forest of accumulator vessels hang below it.
    m.profile((-4,0,55),(-4,0,68.6),
              [(0,10),(.10,11.5),(.21,11.5),(.29,13.1),(.39,14.6),(.50,14.6),
               (.59,13.2),(.70,13.2),(.76,14.4),(.86,14.4),(1,13.8)],1,48)
    for j in range(36):
        a=tau*j/36;xx=-4+13.43*cos(a);yy=13.43*sin(a)
        m.rod((xx,yy,62.9),(xx,yy,65.0),.34,5,7)
    for side in [-1,1]:
        y=side*19.0
        s.deck(-3,y,61.3,46,4.1,1.25,2)
        for i in range(11):
            x=-24+i*4.20
            s.girder((x,y-side*1.7,59.7),(x,y+side*1.65,61.1),.44,.54,1)
            p.rod((x,y+side*1.5,62.5),(x,y+side*1.5,64.06),.12,2,6)
            if i%4==0:l.deck(x,y+side*1.5,63.4,.68,.44,.34,10)
        p.rod((-24,y+side*1.5,64.06),(18.4,y+side*1.5,64.06),.16,3)
        for j in range(6):
            x=-19+j*6.05
            m.profile((x,side*12.7,50),(x,side*12.7,61.5),
                      [(0,.77),(.07,1.29),(.17,1.63),(.83,1.63),(.94,1.26),(1,.76)],
                      (2,7,1,7,3,2)[j],16)
            m.hoop((x,side*12.7,53.8),UP,1.62,.14,5,16)
            p.path([(x,side*12.7,50.2),(x,side*12.7,48.9),
                    (x,side*11.7,47.9),(x,side*8.6,47.9)],.34,3,8)
    # Manifold bridges, inspector galleries and a twin feed house at intermediate level.
    for side in [-1,1]:
        hall(g,-12,side*11,20,34,12,8,rng,True)
        s.frame_truss((-29,side*17,27),(10,side*17,29),2.7,2.7,2.0,11,.34,2)
        for j in range(5):
            qy=side*(7+j*1.65)
            p.path([(-35,qy,8),(-35,qy,17),(-30,qy,22),(-12,qy,22),
                    (-9,qy,25),(-9,qy,45),(-13,qy,49),(-13,qy,66)],.53,3 if j%3==0 else 2,8)
    for i in range(4):
        x=-23+i*4.3;y=3.8
        p.profile((x,y,25),(x,y,41+i*1.4),[(0,1.18),(.1,1.44),(.22,1.04),
                  (.87,.83),(.94,1.10),(1,.98)],3,12)


def port_industry(g,rng):
    s,m,p,l=g['district'],g['machines'],g['pipeline'],g['lights']
    # Settling tanks, desalinators and pumping halls. Tank crowns carry galleries,
    # reinforcing ribs and a connected downcomer into the common manifold.
    for ix in range(4):
        for iy in range(4):
            x=-33+ix*13.4;y=-62-iy*13.8
            if ix==3 and iy>1:continue
            r=rng.uniform(3.65,5.43);h=rng.uniform(5.9,11.3)
            z=2.5
            m.profile((x,y,z),(x,y,z+h),[(0,r*1.04),(.12,r*1.04),(.16,r),(.80,r),
                      (.86,r*1.025),(.90,r),(.98,r*.78),(1,r*.22)],rng.choice([2,2,4,7]),28)
            for level in [.22,.42,.61,.81]:
                m.hoop((x,y,z+h*level),UP,r+.03,.13,1,24)
            m.profile((x,y,z+h),(x,y,z+h+1),[(0,r*.25),(.62,r*.25),(.76,r*.19),(1,r*.19)],2,16)
            p.path([(x+r*.39,y,z+h*.98),(x+r*.71,y,z+h*.96),
                    (x+r*1.03,y,z+h*.77),(x+r*1.03,y,z+1.35),
                    (x+r*1.30,y,z+.71),(x+r*1.65,y,z+.71)],.36,3,8)
            for j in range(9):
                a=tau*j/9
                m.rod((x+r*cos(a),y+r*sin(a),z+.72),
                      (x+r*cos(a),y+r*sin(a),z+h*.82),.11,2,5)
            for j in range(7):
                p.rod((x-r*.8-.32,y-r*.58,z+.58+j*h*.10),
                      (x-r*.8+.32,y-r*.58,z+.58+j*h*.10),.085,5,5)
    # Three fan-houses feed horizontal pipe racks into a field of sea grilles.
    for i in range(3):
        yy=43+16*i
        hall(g,-37,yy,2.65,35.5,11.2,6.45,rng)
        for j in range(4):
            x=-49+j*7.6
            base=2.65+6.10
            m.profile((x,yy,base),(x,yy,base+1.47),[(0,2.25),(.54,2.25),
                      (.59,2.06),(1,2.02)],1,20)
            for q in range(5):
                v=(q-2)*.59
                limit=max(.36,(2.0**2-v*v)**.5)
                p.rod((x-limit,yy+v,base+1.49),(x+limit,yy+v,base+1.49),.135,2,5)
    for j in range(6):
        y=45+j*12.0;x=25.0
        s.deck(x,y,2.6,56.5,9.55,2.44,1,.16)
        s.deck(x,y,5.0,52,7.32,.31,8,.12)
        for k in range(41):
            xx=x-25+k*1.25
            p.girder((xx,y-3.32,5.49),(xx+.51,y+3.32,5.49),.34,.34,5 if k%6==0 else 2)
        if j%2==0:
            p.frame_truss((x-22,y,8.12),(x+22,y,8.12),1.31,1.31,.89,14,.18,1,False)
            for q in [-21,21]:
                p.girder((x+q,y,5.37),(x+q,y,8.45),.44,.44,1)
    # Dense longitudinal conduits, isolation valves, staggered bridge-rack feet.
    for j in range(8):
        x=-4.7+j*1.31
        rack=[(x,-114,4.9),(x,-52,4.9),(x+1.67,-48,5.9),
              (x+1.67,-29,5.9),(x+4.4,-24,9.2),(x+4.4,9,9.2),
              (x+1.8,13,7.3),(x+1.8,51.5,7.3)]
        p.path(rack,.39 if j%3 else .57,3 if j%3==0 else 2,10)
        for yy in [-94,-72,-58,20,32,45]:
            xx=x if yy<0 else x+1.8;zz=4.9 if yy<0 else 7.3
            p.hoop((xx,yy,zz),(0,1,0),.60 if j%3==0 else .44,.12,5,12)
        if j%2==0:
            m.profile((x,-55,4.9),(x,-55,7.2),[(0,.75),(.33,.85),(.67,.46),(.90,.40),(1,.86)],3,12)
    for yy in range(-107,52,8):
        zz=4.47 if yy<0 else 6.82
        p.girder((-5.9,yy,zz),(8.3,yy,zz),.65,.53,1)
        for xx in [-5.5,8.0]:
            p.girder((xx,yy,2.92),(xx,yy,zz),.48,.48,2)
    # Cargo sheds outside the draw frames. Fine roof purlins, process stacks,
    # a few watch lamps and adit entrances distinguish different production yards.
    yards=[(-64,-52,3,5),(57,-41,3,6),(57,13,3,4),(-45,100,4,3),(24,119,5,3),
           (-43,-120,4,2),(8,-125,4,2)]
    for ox,oy,nx,ny in yards:
        for ix in range(nx):
            for iy in range(ny):
                if rng.random()<.15:continue
                x=ox+ix*4.33;y=oy+iy*5.17;z=3.13-(x*x+y*y)/(2*6371)
                ln=rng.uniform(2.4,4.65);w=rng.uniform(1.60,3.52);h=rng.uniform(.83,2.19)
                s.deck(x,y,z,w,ln,h,rng.choice([1,2,2,4,7]),.2)
                s.deck(x,y,z+h-.04,w*1.04,ln*1.04,.28,rng.choice([2,4,7]))
                for k in range(rng.choice([1,2,3])):
                    s.deck(x+w*.18,y+ln*(.24-k*.20),z+h+.19,w*.37,ln*.13,.36,1)
                if rng.random()<.22:l.deck(x-w*.48,y-.18,z+h*.72,.18,.51,.22,10)
    for i in range(3):
        y=-37-i*11;hall(g,39,y,3.0,24,7.8,rng.uniform(3.2,4.5),rng)
    # Mooring trestles with local orange working lights. Lights retain dark
    # intervals; they read as service galleries without marking every edge.
    for side in [-1,1]:
        for i in range(5):
            x=side*(51+i*.95);y=94+i*7.4;z=1.36
            s.deck(x+side*6,y,z,16.7,2.54,.95,2)
            for dx in [-5,0,6]:
                p.profile((x+side*(dx+6),y,z-5),(x+side*(dx+6),y,z+.12),
                          [(0,.65),(.92,.65),(1,.90)],1,8)
            if i%2==0:l.deck(x+side*13.1,y,z+.87,.41,.41,.39,10)
    for side in [-1,1]:
        a=(side*52,-29,3.35);b=(side*52,-29,22)
        p.frame_truss(a,b,3.2,1.45,2.34,5,.31,1)
        p.frame_truss(b,(side*69,-30,30),1.25,.65,1.12,8,.20,2)
        p.rod((side*68,-30,29.5),(side*68,-30,10.4),.13,5)
        l.deck(side*51.9,-29,22.33,.56,.55,.43,12)
    # Fine-scale occupation of the bare aprons: freight marshalling yards,
    # heavy bypass pipes, low pump sheds and long narrow inspection walkways.
    for side in [-1,1]:
        x=side*39.
        y0,y1=(-62,38) if side<0 else (-62,61)
        for lane in range(3):
            xx=x+side*lane*1.28
            p.path([(xx,y0,3.6),(xx,y1,3.6)],.17 if lane!=1 else .25,5 if lane==0 else 1,6)
        for yy in range(y0,y1,2):
            s.deck(x+side*1.2,yy,3.11,3.51,.26,.35,1)
        for j in range(24):
            yy=rng.uniform(y0,y1)
            xx=x+side*rng.uniform(3.2,8.5)
            s.deck(xx,yy,3.1,rng.uniform(.72,1.90),rng.uniform(1.90,4.72),rng.uniform(.64,1.69),
                   rng.choice([2,2,3,4,7]))
    for j in range(3):
        x=12.2+j*1.92
        p.path([(x,-66,3.82),(x,-34,3.82),(x+2,-31.4,3.82),
                (x+20.5,-31.4,3.82),(x+22.1,-33.1,3.82),(x+22.1,-43.3,3.82)],
               .53,7 if j==2 else 2,9)
        for k in range(7):
            p.hoop((x,-63+4.13*k,3.82),(0,1,0),.60,.12,5,12)
    for k in range(9):
        x=-32+k*6.3
        s.deck(x,-44.3,3.25,5.21,3.5,2.91,2 if k%5 else 4)
        for j in range(5):
            s.deck(x+(j-2)*.72,-44.3,6.12,.23,2.91,.35,1)
        if k%3==0:
            l.deck(x-1.63,-45.94,5.02,.71,.17,.21,10)


def install(photo_scene):
    existing=bpy.data.collections.get(ROOT_NAME)
    if existing:return existing
    termini=next(c for c in bpy.data.collections if c.name.startswith('03.2 | Ground concessions'))
    grounds=next(o for o in termini.objects if o.name.startswith('Terrestrial concessions'))
    routes=next(c for c in bpy.data.collections if c.name.startswith('03.1 | Loaded cable'))
    # Gather endpoints straight from the authored curves, including per-spline radius.
    sources=[]
    for obj in routes.objects:
        if obj.type!='CURVE' or obj.name.startswith('H01'):continue
        for spline in obj.data.splines:
            p1=spline.points[0];p2=spline.points[1]
            point=obj.matrix_world@p1.co.xyz
            if (point-GULF).length<.145:
                tip=obj.matrix_world@p2.co.xyz
                sources.append((point,(tip-point).normalized(),p1.radius*obj.data.bevel_depth,obj.name))
    if len(sources)!=4:raise ValueError(f'Expected the four original Gulf cables, found {len(sources)}')
    sources.sort(key=lambda e:(0 if e[3].startswith('Load') else 1 if e[3].startswith('Main') else 2,-e[2]))
    normal=GULF.normalized();d=sources[0][1];long=(d-normal*d.dot(normal)).normalized()
    wide=normal.cross(long).normalized();axes=Matrix((long,wide,normal)).transposed()
    inv=axes.transposed()
    entries=[(inv@(point-GULF)*1000,(inv@axis).normalized(),radius*1000) for point,axis,radius,_ in sources]
    detailed=bpy.data.collections.new(ROOT_NAME);termini.children.link(detailed)
    rig=bpy.data.objects.new('Gulf | site datum, 1 local unit = 1 km',None);detailed.objects.link(rig)
    rig.empty_display_type='PLAIN_AXES';rig.empty_display_size=12
    rig.matrix_world=Matrix.Translation(GULF)@axes.to_4x4()@Matrix.Scale(.001,4)
    ground_mask(grounds)
    m=paint();g=district_geometry(m);rng=Random(110314)
    foundation(g,rng);main_frame(g,rng);port_industry(g,rng);secure_cables(g,entries,rng)
    labels={'foundations':'01 | Sea defenses and armored reclamation quays',
            'steel':'02 | Four-legged triangulated draw frame and pin joints',
            'machines':'03 | Compression sockets, hydraulic jacks and storage vessels',
            'pipeline':'04 | Pipe galleries, sluice screens, and transfer cranes',
            'district':'05 | Barrel-roof pump houses, industrial docks and service settlement',
            'cables':'06 | Four working armored cable jackets',
            'lights':'07 | Service lamps and navigation beacons'}
    for key,geo in g.items():
        obj=geo.finish(labels[key],detailed);obj.parent=rig
    detailed['Location']='Gulf tidal lowland, integrated into one original marine concession'
    detailed['Original spans retained']=4
    return detailed
