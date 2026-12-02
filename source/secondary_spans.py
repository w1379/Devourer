"""Long secondary hoists and satellite concessions in the space below the wall."""
import math
import random
import bpy
from mathutils import Vector
import harvest


def install(scene):
    parent=next(c for c in bpy.data.collections if c.name.startswith('03 | Harvest'))
    group=harvest.collection('03.4 | Outlying water and ore concessions',parent)
    mats=[bpy.data.materials['HW / '+name] for name in (
        'Graphite | structural carbon','Cable | galvanized steel','Cable | dark tempered strand',
        'Winches | weathered refractory metal','Freight | weathered bone ceramic','Feed pipes | oxide coating',
        'Aluminium | bright machined edges','Dredges | sediment berm','Harbour | dark water works',
        'Signal | warm work lamps','Signal | pearl white','Freight | soot-streaked panels')]
    rng=random.Random(18246)
    earth=harvest.geography()
    stations=harvest.Geometry(mats)
    terminals=harvest.Geometry(mats)
    light,dark=[],[]
    sectors=[(.26,.23),(.93,.17),(1.76,.29),(2.39,.19),(3.29,.31),
             (3.89,.19),(4.53,.22),(5.13,.26),(5.82,.17)]
    for number in range(81):
        angle,spread=sectors[number%len(sectors)]
        angle+=rng.gauss(0,spread)
        ground_a=angle+.54*math.sin(angle*2.48+.3)+rng.uniform(-.41,.41)
        lat=rng.uniform(-.97,.91)
        normal=Vector((math.cos(lat)*math.cos(ground_a),math.cos(lat)*math.sin(ground_a),math.sin(lat)))
        ground=normal*harvest.EARTH_RADIUS
        size=rng.uniform(.22,.49)
        harvest.ground_works(stations,ground,harvest.ocean_at(earth,ground_a,lat),size,rng)
        land_tip=ground+normal*.065*size
        bank_centre=rng.uniform(-1.75,1.75)
        for route in range(rng.randrange(2,7)):
            a=angle+rng.gauss(0,.064)
            radial=Vector((math.cos(a),math.sin(a),0))
            foundation=radial*15.045+harvest.UP*(bank_centre+rng.uniform(-.17,.17))
            strength=rng.uniform(.17,.42)
            harvest.headworks(terminals,foundation,a,strength)
            wall_tip=foundation-radial*.281*strength
            bow=Vector((-radial.y,radial.x,0))*rng.uniform(-.19,.22)+harvest.UP*rng.uniform(.04,.36)
            cable=harvest.Cable(land_tip,wall_tip,bow)
            radius=rng.uniform(.00082,.00235)
            batch=light if (route==0 or rng.random()<.19) else dark
            batch.append(([cable.point(step/10) for step in range(11)],radius))
    harvest.add_curve(group,'Distant loaded ropes | diffuse silver',mats[1],light,1,0)
    harvest.add_curve(group,'Distant return ropes | mill steel',mats[2],dark,1,0)
    stations.finish('Satellite coastal intakes and mineheads',group)
    terminals.finish('Outer concession cable houses',group)
    group['Secondary routes']=len(dark)+len(light)
    group['Secondary ground districts']=81
    return group
