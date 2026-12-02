"""Build detailed Nile–Sinai sediment facies from open elevation and observed land colour."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from math import asinh, atan, floor, pi, radians, sinh, tan
from pathlib import Path
import json
import tempfile
import time
import urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT=Path(__file__).resolve().parents[1]
CACHE=Path(tempfile.gettempdir())/'devourer_earth_assets'/'terrain-z9'
ASSET=ROOT/'textures'/'Decline'
WEST,EAST,SOUTH,NORTH=26.0,39.0,22.0,35.0
SIDE=3584
Z=9
N=2**Z


def merc(lon,lat):
    return (lon+180)/360*N,(1-asinh(tan(radians(lat)))/pi)/2*N


def get_tile(it):
    x,y=it;p=CACHE/f'{x}-{y}.png'
    if not p.exists():
        for attempt in range(3):
            try:
                req=urllib.request.Request(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png',
                                           headers={'User-Agent':'Devourer Blender art geographic survey'})
                with urllib.request.urlopen(req,timeout=24) as response:
                    data=response.read()
                with Image.open(BytesIO(data)) as check:check.verify()
                p.write_bytes(data)
                break
            except OSError:
                if attempt==2:raise
                time.sleep(.6)
    return x,y,np.array(Image.open(p).convert('RGB'),dtype='float32')


def terrain():
    CACHE.mkdir(parents=True,exist_ok=True)
    x0,y0=map(floor,merc(WEST,NORTH));x1,y1=map(floor,merc(EAST,SOUTH))
    jobs=[(x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)]
    atlas=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256),'float32')
    count=0
    with ThreadPoolExecutor(max_workers=16) as pool:
        for x,y,d in pool.map(get_tile,jobs):
            h=d[:,:,0]*256+d[:,:,1]+d[:,:,2]/256-32768
            atlas[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=h
            count+=1
            if count%100==0:print('DEM tiles',count,'/',len(jobs),flush=True)
    lon=np.linspace(WEST,EAST,SIDE,endpoint=False,dtype='float32')+(EAST-WEST)/(SIDE*2)
    lat=np.linspace(NORTH,SOUTH,SIDE,endpoint=False,dtype='float32')-(NORTH-SOUTH)/(SIDE*2)
    x=((lon+180)/360*N-x0)*256-.5
    y=((1-np.arcsinh(np.tan(np.deg2rad(lat)))/pi)/2*N-y0)*256-.5
    x0=np.floor(x).astype(int);y0=np.floor(y).astype(int);dx=x-x0;dy=(y-y0)[:,None]
    top=atlas[y0[:,None],x0]*(1-dx)+atlas[y0[:,None],x0+1]*dx
    bottom=atlas[y0[:,None]+1,x0]*(1-dx)+atlas[y0[:,None]+1,x0+1]*dx
    return ((1-dy)*top+dy*bottom).astype('float32')


def clip(v):return np.clip(v,0,1)
def ease(a,b,v):
    q=clip((v-a)/(b-a));return q*q*(3-2*q)
def blur(value,r):
    # A floating-point separable Gaussian at a resolution matched to its footprint.
    factor=max(1,round(r/4))
    small=Image.fromarray(value.astype('float32')).resize((SIDE//factor,SIDE//factor),Image.Resampling.BILINEAR)
    low=np.array(small,dtype='float32');sigma=max(.8,r/factor)
    offsets=np.arange(-round(2.5*sigma),round(2.5*sigma)+1)
    a=np.exp(-.5*(offsets/sigma)**2);a/=a.sum()
    for axis in (0,1):
        pad=[(0,0),(0,0)];pad[axis]=(len(offsets)//2,len(offsets)//2)
        padded=np.pad(low,pad,mode='edge');summed=np.zeros_like(low)
        for j,weight in enumerate(a):
            s=[slice(None),slice(None)];s[axis]=slice(j,j+low.shape[axis]);summed+=weight*padded[tuple(s)]
        low=summed
    return np.array(Image.fromarray(low).resize((SIDE,SIDE),Image.Resampling.BILINEAR),dtype='float32')


def riverlines():
    from urllib.request import urlretrieve
    path=CACHE/'rivers.geojson'
    if not path.exists():
        urlretrieve('https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_rivers_lake_centerlines.geojson',path)
    canvas=Image.new('L',(SIDE,SIDE));draw=ImageDraw.Draw(canvas)
    for f in json.loads(path.read_text(encoding='utf8'))['features']:
        gg=f['geometry'];lines=gg['coordinates'] if gg['type']=='MultiLineString' else [gg['coordinates']]
        for line in lines:
            if not any(WEST-.5<=x<=EAST+.5 and SOUTH-.5<=y<=NORTH+.5 for x,y,*_ in line):continue
            xy=[((x-WEST)/(EAST-WEST)*SIDE,(NORTH-y)/(NORTH-SOUTH)*SIDE) for x,y,*_ in line]
            draw.line(xy,fill=235,width=4,joint='curve')
    return np.array(canvas.filter(ImageFilter.GaussianBlur(1.6)),dtype='float32')/255


def noise(cells,rng):
    a=Image.fromarray(np.uint8(rng.uniform(0,255,(cells,cells))))
    return np.asarray(a.resize((SIDE,SIDE),Image.Resampling.BICUBIC),dtype='float32')/255


def survey():
    elev=terrain()
    Image.fromarray(elev).save(CACHE/'east-med-rectified.tif')
    day=Image.open(ROOT/'textures'/'Earth'/'west-asia-500m.jpg')
    w,h=day.size
    b=((WEST-25)/44*w,(55-NORTH)/39*h,(EAST-25)/44*w,(55-SOUTH)/39*h)
    day=np.asarray(day.crop(tuple(round(q) for q in b)).resize((SIDE,SIDE),Image.Resampling.LANCZOS),dtype='float32')/255
    red,green,blue=day[:,:,0],day[:,:,1],day[:,:,2]
    luma=.40*red+.45*green+.15*blue
    detail=np.clip((luma-blur(luma,25))*3,-.4,.4)
    # Remnant cultivated distributaries and dark alluvial silts appear in MODIS.
    agricultural=clip((green-red+.075)*6)*clip((.63-luma)*2.2)
    rng=np.random.default_rng(1672)
    broad=noise(32,rng);meso=noise(136,rng);small=noise(660,rng)
    river=riverlines()
    floor=ease(35,-5,elev)
    # Distinguish old levees from incised valleys and subaqueous fan channels.
    long_rel=blur(np.clip(elev,-1000,520),68)-elev
    short_rel=blur(np.clip(elev,-950,680),7)-elev
    hollow=ease(0,21,short_rel)*.42+ease(0,67,long_rel)*.58
    gradient=np.gradient(elev)
    slopes=clip(np.hypot(*gradient)/16)
    lat=np.linspace(NORTH,SOUTH,SIDE,dtype='float32')[:,None]
    lon=np.linspace(WEST,EAST,SIDE,dtype='float32')[None,:]
    # The drowned Nile fan retains a broad radial sediment plume and many old channels.
    down=lat-30.05;ext=np.maximum(.03,down)
    xo=lon-31.22-0.03*down
    angle=np.arctan2(xo*.87,ext)
    fan=ease(-.13,.3,down)*(1-ease(2.0,3.35,down))*(1-ease(.55,1.15,np.abs(angle)))
    lobes=np.sin(angle*19+meso*1.15+down*.55)+.42*np.sin(angle*41-broad*2.5)
    channels=fan*(.3+.7*ease(.36,1.06,lobes))*clip(.4+.78*agricultural+.3*hollow)
    # Shore-parallel evaporite terraces follow the actual DEM with changing water levels.
    zband=np.where(elev>0,elev/8.6,elev/42)
    phase=(zband+meso*.74+broad*1.9)*2*pi
    saltband=(.5+.5*np.cos(phase))**6
    salt=clip((.18+.32*saltband+.24*meso+.15*small+.27*slopes-.35*hollow)
              *(.52+.42*floor+.22*fan))
    dark=clip(.17+agricultural*.44+hollow*.43+channels*.43+river*.82)
    silt=clip(.28+.43*broad+.19*meso+.13*small)
    dry=np.stack((.40+.28*silt,.28+.25*silt,.19+.19*silt),axis=2)
    bed= dry*(1-dark[:,:,None]*.71)+np.array([.17,.20,.19])*dark[:,:,None]*.71
    brine=clip(ease(.57,.95,dark)+.53*river)*(.55+.45*floor)
    bed=bed*(1-brine[:,:,None]*.72)+np.array([.11,.155,.16])*brine[:,:,None]*.72
    bed=bed*(1-salt[:,:,None]*.81)+np.array([.85,.80,.64])*salt[:,:,None]*.81
    # Preserve true desert field and ridge detail; avoid imprinting historical ocean blue.
    land=np.clip(.20+elev/25,0,1)
    bed*=1+np.clip(short_rel/100,-.16,.12)[:,:,None]+(detail*land*.62)[:,:,None]
    rough=clip(.84-.53*brine-.16*dark+.065*(meso-.5))
    bump=clip(.47+.2*(small-.5)-.22*channels+.20*salt-.17*river+.22*np.tanh(short_rel/12))
    ry,rx=np.ogrid[:SIDE,:SIDE];border=np.minimum(np.minimum(ry,SIDE-1-ry),np.minimum(rx,SIDE-1-rx))
    feather=ease(0,140,border)
    out=ASSET
    Image.fromarray(np.uint8(clip(bed)*255)).save(out/'levant-sediment.jpg',quality=97,subsampling=0,optimize=True)
    Image.fromarray(np.uint8(np.stack((rough,bump,feather),axis=2)*255)).save(out/'levant-surface.png',optimize=True)
    print('Complete Nile–Sinai survey',flush=True)


if __name__=='__main__':survey()
