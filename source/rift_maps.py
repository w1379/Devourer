"""Geographic art for fault-block displacement and flooded grabens in the harvest.

Knots below are longitude / latitude. Width is local rift-floor HALF width in
degrees, before the valley narrows and opens into pull-apart basins. The basin
layout is speculative; extant rift systems give it a recognisable geography.
"""
from pathlib import Path
from math import sin,cos,pi
from random import Random
import numpy as np
from PIL import Image,ImageDraw,ImageFilter

BOUNDS=(3,-24,69,44)
SIZE=(5632,5632)
OUT=Path(__file__).resolve().parents[1]/'textures'/'Earth'

FAULTS=[
    # Main Ethiopian–Kenyan rift and Afar's two tidal outlets
    ([(40.08,15.92),(39.90,15.04),(40.49,13.94),(40.20,13.30),(41.06,12.27),(41.03,11.45),(40.68,10.90),(40.16,9.74),(39.87,9.3),(39.25,8.35),(38.91,7.91),(38.55,7.40),(38.65,6.88),(37.84,5.73),(37.30,5.08),(36.27,4.32),(36.07,3.42),(35.94,2.42),(36.16,1.65),(36.04,.82),(36.28,-.03),(36.36,-.71),(36.15,-1.59),(35.94,-2.52),(35.82,-3.27),(35.44,-4.25)],.40,.84),
    ([(41.03,11.45),(41.57,11.21),(42.00,11.22),(42.46,11.61),(43.31,11.65),(43.80,12.05)],.32,1),
    ([(40.49,13.94),(41.13,13.57),(41.63,13.06),(42.04,12.94),(42.39,12.65)],.19,.89),
    ([(39.87,9.3),(39.28,9.41),(38.98,8.71),(38.83,8.54),(38.55,7.40)],.105,.34),
    # Western arm: independent lake basins and basalt necks
    ([(31.82,2.60),(31.26,1.75),(30.57,1.1),(30.23,.28),(29.73,-.69),(29.45,-1.53),(29.10,-2.18),(29.23,-3.34),(29.50,-4.38),(29.58,-5.39),(29.89,-6.16),(30.43,-7.05),(30.77,-8.16),(31.59,-8.44),(32.46,-8.49),(33.29,-9.28),(33.95,-9.7),(34.06,-11.01),(34.67,-12.29),(34.77,-13.53),(34.93,-14.52),(35.25,-15.33),(35.02,-16.80),(34.49,-17.76),(34.74,-19.18),(34.91,-19.88)],.28,.82),
    # Eastern Mediterranean transforms, split Sinai & Aegean fault blocks
    ([(34.63,27.69),(34.75,28.72),(35.01,29.45),(35.16,30.19),(35.39,31.20),(35.54,31.70),(35.54,32.18),(35.59,32.82),(35.53,33.24),(35.91,33.67),(36.23,34.20),(36.35,34.69),(36.31,35.28),(36.39,35.99),(36.58,36.51)],.190,.73),
    ([(32.34,31.28),(32.38,30.80),(32.68,30.19),(32.56,29.93),(32.97,29.35),(33.27,28.80),(33.57,28.29),(34.04,27.73)],.19,.82),
    ([(32.70,30.18),(33.36,30.28),(33.78,30.59),(34.31,30.64),(34.95,31.24),(35.39,31.20)],.105,.38),
    ([(36.08,36.10),(36.62,36.57),(37.18,37.18),(37.59,37.39),(38.14,37.92),(38.72,38.31),(39.24,38.54),(39.73,38.76),(40.25,39.29)],.20,.25),
    ([(26.10,38.35),(27.08,38.56),(27.30,38.75),(28.14,38.67),(28.60,38.84),(29.39,39.03),(29.85,39.31)],.26,.76),
    ([(26.29,37.53),(27.40,37.55),(27.64,37.78),(28.45,37.80),(28.94,37.94),(29.30,38.36),(29.39,39.03)],.17,.70),
    # Foreland tearing and tidal spillways where the Gulf meets Mesopotamia
    ([(47.36,33.56),(47.08,32.94),(47.56,32.25),(47.50,31.87),(48.11,31.19),(48.50,30.51),(48.99,30.14),(49.37,29.92)],.31,.72),
    ([(48.11,31.19),(48.95,31.39),(49.40,31.07),(50.13,30.78),(50.72,30.45),(51.19,29.97),(51.38,29.37),(52.13,28.81),(52.71,28.33),(53.31,27.93),(54.21,27.68),(54.71,27.33),(55.82,27.20),(56.41,26.94)],.22,.62),
    ([(50.22,25.7),(50.42,25.20),(50.45,24.74),(51.20,24.24),(51.59,24.29),(52.20,24.33),(52.72,24.00),(53.47,24.09),(54.06,24.44)],.16,.82),
    # Tunisian / Algerian chotts, a lower continental interior flooded in places
    ([(10.22,34.14),(9.60,33.93),(9.29,33.76),(8.53,33.70),(8.03,33.91),(7.48,34.16),(6.84,34.08),(6.37,33.94),(5.90,33.93),(5.56,34.21)],.38,.86),
    # Relay faults define the opposite faces of tilted blocks in the Sinai peninsula.
    ([(33.11,29.43),(33.45,29.58),(33.57,29.81),(33.98,30.07),(34.24,30.12),(34.59,30.47),(34.75,30.65)],.055,.12),
    ([(34.17,27.97),(34.21,28.33),(34.10,28.61),(34.24,28.94),(34.22,29.35),(34.41,29.67),(34.61,29.99),(34.94,30.18)],.084,.29),
    ([(35.02,29.45),(35.34,29.64),(35.5,29.98),(35.53,30.40),(35.36,30.71),(35.39,31.19)],.061,.35),
]


def pixels(points):
    a,b,c,d=BOUNDS
    points=np.asarray(points)
    return list(zip(((points[:,0]-a)*SIZE[0]/(c-a)).astype(int),
                    ((d-points[:,1])*SIZE[1]/(d-b)).astype(int)))


def corridor(knots,width,wetness,index,channels):
    rng=np.random.default_rng(971+index)
    geology,rock,apron,relief,depth=channels
    points=np.array(knots)
    line=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
    stations=np.linspace(0,line[-1],max(40,int(line[-1]*70)))
    center=np.array([np.interp(stations,line,points[:,d]) for d in (0,1)]).T
    tangent=np.gradient(center,axis=0)
    normal=np.column_stack((-tangent[:,1],tangent[:,0]))
    normal/=np.maximum(.00001,np.linalg.norm(normal,axis=1,keepdims=True))
    def noise(step):
        dist=np.arange(0,stations[-1]+step,step)
        return np.interp(stations,dist,rng.uniform(-1,1,len(dist)))
    center+=normal*(width*(.15*noise(.39)+.038*noise(.086)))[:,None]
    frac=stations/line[-1]
    taper=np.clip(np.minimum(frac,1-frac)*11+.017,0,1)**.75
    basin=(.38+.96*(.5+.5*np.sin(stations*2.37+index*5+.68*noise(1.83)))**1.8)
    span=width*taper*basin
    edge_l=(1+.18*noise(.33)+.12*noise(.089)+.05*noise(.039))
    edge_r=(1+.22*noise(.44)+.12*noise(.112)+.05*noise(.032))
    def strip(image,left,right,value):
        path=np.concatenate((center+normal*left[:,None],(center+normal*right[:,None])[::-1]))
        ImageDraw.Draw(image).polygon(pixels(path),fill=value)
    # Asymmetric footwalls rise gently on the outside and break abruptly into
    # the basin. The smooth succession of fans shortens and offsets each scarp.
    left=span*edge_l
    right=span*edge_r
    flank=1.48+.42*noise(.34)+.26*noise(.091)
    for fraction in np.linspace(1,0,28):
        intensity=int(128+95*(1-fraction)**.85)
        strip(relief,left*(1.05+fraction*flank),left*1.02,intensity)
    for fraction in np.linspace(1,0,24):
        strip(relief,left*1.07,left*(1.01-.36*fraction),int(34+181*(1-fraction)))
    for fraction in np.linspace(1,0,16):
        strip(relief,-right*(1.02+fraction*.78),-right*.99,int(128+41*(1-fraction)))
    strip(relief,left*.69,-right*.89,41)
    strip(apron,span*(1.52+.35*noise(.33))*edge_l,-span*(1.54+.3*noise(.39))*edge_r,172)
    strip(rock,span*edge_l,-span*edge_r,234)
    water=np.clip(wetness*.72+.46*noise(.83)+.16*noise(.19),0,.98)
    west=span*edge_l*water
    east=span*edge_r*np.clip(water+.15*noise(.45),0,1)
    strip(geology,west,-east,232)
    # Shallow mineral shoals follow the asymmetric banks. The deeper channel
    # shifts towards the outside of bends, leaving muddy fans on the inside.
    centerline=(west-east)*.5+span*.18*noise(.61)
    for f in np.linspace(0,1,22):
        strip(depth,west*(1-f)+centerline*f,-east*(1-f)+centerline*f,int(255*f**.72))
    # Surviving central horsts separate individual embayments and keep the coasts
    # asymmetric. Small volcanic flows on the shoulders darken the fresh fracture.
    wet=ImageDraw.Draw(geology)
    raw=ImageDraw.Draw(rock)
    for k in range(4,len(stations)-4,5):
        theta=rng.uniform(0,2*pi)
        if rng.random()<.12 and water[k]>.28:
            p=center[k]+normal[k]*span[k]*rng.uniform(-.75,.75)
            size=span[k]*rng.uniform(.04,.18)
            poly=[p+size*np.array([cos(t),sin(t)])*rng.uniform(.62,1.4) for t in np.linspace(0,2*pi,9)[:-1]+theta]
            wet.polygon(pixels(poly),fill=12)
        if rng.random()<.16:
            p=center[k]+normal[k]*span[k]*rng.uniform(.66,1.83)*rng.choice([-1,1])
            radius=rng.uniform(.014,.063)  # km-scale overlapping eruptive centres
            poly=[p+radius*np.array([cos(t),sin(t)])*rng.uniform(.6,1.35) for t in np.linspace(0,2*pi,8)[:-1]+theta]
            raw.polygon(pixels(poly),fill=rng.integers(118,238).item())


def make():
    channels=[Image.new('L',SIZE,0) for _ in range(3)]+[Image.new('L',SIZE,128),Image.new('L',SIZE,0)]
    for i,(knots,width,wetness) in enumerate(FAULTS):
        corridor(knots,width,wetness,i,channels)
    water,rock,apron,relief,depth=channels
    Image.merge('RGB',(relief.filter(ImageFilter.GaussianBlur(.94)),
                       depth.filter(ImageFilter.GaussianBlur(1.35)),apron)).save(OUT/'fault_relief_and_depth.png',optimize=True)
    stack=Image.merge('RGB',(water.filter(ImageFilter.GaussianBlur(.60)),
                            rock.filter(ImageFilter.GaussianBlur(.70)),
                            apron.filter(ImageFilter.GaussianBlur(2.4))))
    stack.save(OUT/'fragmented_basins.png',optimize=True)
    dims=(2816,2816)
    offsets=Image.new('RGB',SIZE,(128,128,128))
    draw=ImageDraw.Draw(offsets)
    polygons=[
        ([(40.1,15.75),(40.48,13.94),(41.0,11.45),(39.88,9.3),(38.55,7.4),
          (36.07,3.42),(36.28,-.03),(35.44,-4.25),(34.5,-8),(34.9,-19),
          (46,-23),(59,9),(48,13.3),(42.7,11.62)],(-.41,.15)),
        ([(30.57,1.1),(29.73,-.69),(29.1,-2.18),(30.43,-7.05),
          (33.29,-9.28),(35.44,-4.25),(36.07,3.42),(36.9,5.0),(34.08,3)],(.19,-.23)),
        ([(32.56,29.93),(34.04,27.73),(34.75,28.72),(35.4,31.20),
          (34.95,31.24),(34.31,30.64),(33.36,30.28)],(.18,-.14)),
        ([(26.1,38.35),(27.3,38.75),(28.6,38.84),(29.39,39.03),(28.94,37.94),
          (27.64,37.78),(26.29,37.53),(25.46,37.18)],(.19,.12)),
        ([(48.5,30.51),(48.11,31.19),(49.4,31.07),(50.72,30.45),(51.38,29.37),
          (53.31,27.93),(55.82,27.2),(56.41,26.94),(53.15,26.74),(50.1,28.46)],(-.16,.09)),
    ]
    for poly,(dx,dy) in polygons:
        draw.polygon(pixels(poly),fill=(int(128+dx*108),int(128+dy*108),128))
    offsets.resize(dims,Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(4.2)).save(OUT/'dislocated_crust.png',optimize=True)


if __name__=='__main__':
    make()
