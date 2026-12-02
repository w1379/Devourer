"""Build spatially registered, optically separate basalt, ash-fall and plume fields."""
from math import cos, radians, sin
from pathlib import Path
import tempfile
import urllib.request
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
ASSET=ROOT/'textures'/'Tectonics'
CACHE=Path(tempfile.gettempdir())/'devourer_earth_assets'
HARUJ='https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/87000/87939/haruj_oli_2013205-2016103_lrg.jpg'
REGIONS={'africa':(-10,57,-20,45,5120,4864),'andes':(-83,-47,-37,9,2304,2944)}


def ease(lo,hi,x):
    q=np.clip((x-lo)/(hi-lo),0,1)
    return q*q*(3-2*q)


def noise(shape,cells,rng):
    h,w=shape
    a=rng.integers(0,256,(max(3,round(cells*h/w)),cells),dtype='uint8')
    return np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.BICUBIC),dtype='float32')/255


def basalt_observation():
    path=CACHE/'haruj-landsat.jpg'
    if not path.exists():
        urllib.request.urlretrieve(HARUJ,path)
    a=np.array(Image.open(path).convert('RGB').resize((3072,2048),Image.Resampling.LANCZOS),dtype='float32')/255
    red,green,blue=a.transpose(2,0,1)
    light=.5*red+.36*green+.14*blue
    # The fresh field is much darker and cooler than the underlying desert. Old fields
    # retain intermediate cover and the protected islands of sand remain as windows.
    extent=ease(.61,.21,light)*(.36+.64*ease(.15,.005,red-blue))
    shade=np.clip((light-.07)/.38,0,1)
    return np.stack((extent,shade),axis=-1)


def sample(img,u,v):
    h,w=img.shape[:2]
    u=np.clip(u*(w-1),0,w-1.01)
    v=np.clip(v*(h-1),0,h-1.01)
    x=u.astype('int32');y=v.astype('int32')
    a=(u-x).astype('float32');b=(v-y).astype('float32')
    if img.ndim==3:
        a=a[:,:,None];b=b[:,:,None]
    return (img[y,x]*(1-a)+img[y,x+1]*a)*(1-b)+(img[y+1,x]*(1-a)+img[y+1,x+1]*a)*b


def sites(line,spacing,rng):
    path=np.array(line,dtype='float32')
    lat_scale=np.cos(np.radians((path[1:,1]+path[:-1,1])/2))
    delta=np.diff(path,axis=0);delta[:,0]*=lat_scale
    distances=np.concatenate(([0],np.cumsum(np.linalg.norm(delta,axis=1)*111.2)))
    next_site=rng.uniform(0,min(spacing,distances[-1]/2))
    while next_site<distances[-1]-2:
        j=np.clip(np.searchsorted(distances,next_site)-1,0,len(delta)-1)
        t=(next_site-distances[j])/max(.001,distances[j+1]-distances[j])
        p=path[j]*(1-t)+path[j+1]*t
        yield float(p[0]),float(p[1]),float(np.arctan2(delta[j,1],delta[j,0]))
        next_site+=spacing*rng.uniform(.67,1.31)


def spatial_window(lon,lat,x,y,extent):
    xrad=extent/max(.35,cos(radians(y)))/111.2
    yrad=extent/111.2
    ii=np.flatnonzero(np.abs(lon-x)<xrad)
    jj=np.flatnonzero(np.abs(lat-y)<yrad)
    if not len(ii) or not len(jj):
        return None
    idx=(slice(jj[0],jj[-1]+1),slice(ii[0],ii[-1]+1))
    dx=(lon[ii]-x)[None,:]*cos(radians(y))*111.2
    dy=(lat[jj]-y)[:,None]*111.2
    return idx,dx,dy


def texture_atlas(region,rows,src):
    west,east,south,north,w,h=REGIONS[region]
    lon=np.linspace(west,east,w,endpoint=False,dtype='float32')+(east-west)/(2*w)
    lat=np.linspace(north,south,h,endpoint=False,dtype='float32')-(north-south)/(2*h)
    shape=(h,w)
    rng=np.random.default_rng(4201 if region=='africa' else 6987)
    n1=noise(shape,round((east-west)*2.7),rng)-.5
    n2=noise(shape,round((east-west)*9),rng)-.5
    n3=noise(shape,round((east-west)*33),rng)-.5
    rock=np.zeros(shape,'float32');tone=np.zeros_like(rock);fall=np.zeros_like(rock)
    lower=np.zeros_like(rock);upper=np.zeros_like(rock);firelight=np.zeros_like(rock)
    for name,line,intensity in rows:
        if not any(west-2<x<east+2 and south-2<y<north+2 for x,y in line):
            continue
        for j,(x,y,strike) in enumerate(sites(line,86+32*(1-intensity),rng)):
            side=rng.choice((-1,1))
            # Flow fields along one fissure feed several overlapping lobes. The fan axis
            # follows the short path away from the fault shoulder into the graben.
            az=strike+side*rng.uniform(.34,1.37)
            size=rng.uniform(57,146)*(.50+intensity*.70)
            if (x-41)**2+(y-12)**2<4.0 or (x-36.2)**2+(y-1.7)**2<2.0:
                size*=1.48
            width=size*rng.uniform(.27,.72)
            window=spatial_window(lon,lat,x,y,size*1.95)
            if window is None:
                continue
            idx,dx,dy=window
            bulk,mid,fine=n1[idx],n2[idx],n3[idx]
            a=(dx*cos(az)+dy*sin(az))/size
            b=(-dx*sin(az)+dy*cos(az))/width
            # Inverse current deformation drags the source observation around blocks.
            drift=.12*np.sin(3.7*a+j*1.37)+.16*bulk+.05*mid
            b=b-drift+.15*a*a*side
            u=.42+a*.44+.06*bulk+.018*mid
            v=.50+b*.49+.047*bulk-.020*mid
            if j%2:
                v=1-v
            if j%3==0:
                u=.94-u
            measured=sample(src,u,v)
            edge=ease(0,.088,u)*ease(1,.89,u)*ease(0,.09,v)*ease(1,.89,v)
            cover=measured[:,:,0]*edge
            # Successive basalt units weather differently, leaving dark glassy fronts and
            # oxidized rafted interiors. No part of this layer is incandescent.
            reflect=measured[:,:,1]*.66+.18+rng.uniform(-.10,.09)+.14*mid+.07*fine
            old=rock[idx]
            take=cover>old*.77
            tone[idx]=np.where(take,tone[idx]*(1-cover)+reflect*cover,tone[idx])
            rock[idx]=np.maximum(old,cover)
            if rng.random()<.49:
                continue
            # Independent low and upper winds follow geographic circulation. In Africa
            # the equatorial belt peels west. In the Andes ash is mainly swept east.
            wind=(radians(15+26*sin(y*.16)) if region=='andes' else
                  radians(-155+24*sin(y*.24)) if y<17 else radians(3+23*sin(y*.36)))
            reach=rng.uniform(115,370)*(.58+.52*intensity)
            spread=rng.uniform(20,62)
            sky=spatial_window(lon,lat,x,y,reach+spread*2)
            if sky is None:
                continue
            idx,dx,dy=sky
            macro,meso,small=n1[idx],n2[idx],n3[idx]
            down=dx*cos(wind)+dy*sin(wind);cross=-dx*sin(wind)+dy*cos(wind)
            t=np.clip(down/reach,0,1)
            bend=spread*(.4+.65*sin(j*2.41))*np.sin(t*2.9)
            bwidth=5+spread*(t**.77)*(.84+.22*np.cos(8*t+j))
            tracing=macro*(3+12*t)+meso*(1.7+5*t)+small*2
            center=cross-bend-tracing
            z=center/bwidth
            skin=np.clip(.74+.41*meso+.21*small+.12*np.sin(8*z+7.1*t+13*macro),.12,1)
            envelope=ease(-8,9,down)*(1-ease(.56,1.02,down/reach))
            airmass=envelope*np.exp(-1.19*z*z)
            # A near-surface blanket hugs the fissure; fines slip sideways aloft.
            elevated=(center-bwidth*(.36+1.60*t)-spread*.50*np.sin(5.2*t))/(bwidth*(.74+.49*t))
            stream=envelope*ease(.025,.22,t)*np.exp(-1.57*elevated**2)
            dense=np.clip(airmass*skin*(.79-.24*t)*rng.uniform(.72,1.09),0,.91)
            filament=np.clip(.58+.21*np.cos(7*elevated+9*t+macro*6)+.45*meso+.24*small,0,1)
            veil=stream*filament*(.59-.21*t)
            lower[idx]=np.maximum(lower[idx],dense)
            upper[idx]=np.maximum(upper[idx],veil)
            coat=np.exp(-.62*(center/(bwidth*1.2+4))**2)*envelope*(1-.47*t)*(.72+.27*meso+.17*small)
            fall[idx]=np.maximum(fall[idx],coat)
            # Only a short section facing each vent can receive scattered light from below.
            age=.5+.5*sin(x*1.47-y*1.19+j*.42)
            radius=16+37*age
            lateral=(cross-3*macro-2.1*meso)/(4+spread*(.17+.31*age))
            along=(down-.27*radius)/radius
            lit=np.exp(-1.45*along**2-1.7*lateral**2)*(.08+.92*age**1.9)
            firelight[idx]=np.maximum(firelight[idx],lit)
    for filename,channels in [('facies',(rock,tone,fall)),('ash',(lower,upper,firelight))]:
        image=np.uint8(np.clip(np.stack(channels,axis=2),0,1)*255)
        Image.fromarray(image).save(ASSET/f'{region}-{filename}.png',optimize=True)
        if filename=='ash':
            # Sparse mesh support at approximately 12 km sampling. The rendered
            # reflectance and opacity maps retain their full original resolution.
            down=(round(w/8),round(h/8))
            height=np.asarray(Image.fromarray(image).resize(down,Image.Resampling.BOX))[:,:,:2]
            np.savez_compressed(ASSET/f'{region}-cloud-geometry.npz',height=height)
    if region=='africa':
        # Dry air on the lee side of the Ethiopian highlands opens intermittent breaks
        # in the relatively uninterrupted deck in the source weather composite.
        opening=np.zeros(shape,'float32')
        for x,y,angle,l,b,strength in [(40.4,11.6,63,350,122,.84),
                                       (38.5,7.15,48,275,110,.86),
                                       (36.3,2.6,78,296,123,.89),
                                       (36.6,-2.6,81,217,87,.66),
                                       (27.1,17.5,-26,267,89,.59),
                                       (16.8,23.3,-24,244,115,.65)]:
            idx,dx,dy=spatial_window(lon,lat,x,y,l*1.55)
            angle=radians(angle)
            u=(dx*cos(angle)+dy*sin(angle))/l
            v=(-dx*sin(angle)+dy*cos(angle))/b
            d=np.hypot(u+.09*n1[idx],v+.37*n1[idx]+.15*n2[idx])
            opening[idx]=np.maximum(opening[idx],(1-ease(.36,1.30,d))*strength)
        Image.fromarray(np.uint8(opening*255)).resize((2560,2432),Image.Resampling.LANCZOS).save(ASSET/'africa-cloud-breaks.png',optimize=True)
    print(region,'positive basalt hectares',np.count_nonzero(rock>.35),'pixels',flush=True)


def build(rows):
    ASSET.mkdir(parents=True,exist_ok=True)
    src=basalt_observation()
    for region in REGIONS:
        texture_atlas(region,rows,src)


if __name__=='__main__':
    from fault_geography import FAULTS
    build([(field.name,field.points,field.activity) for field in FAULTS])
