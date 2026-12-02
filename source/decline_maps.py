"""Generate the editable geographic masks for a fictional mid-harvest Earth.

The bathymetry and land mapping are measured. Shore retreat, deposition, drift and
vegetation loss are art direction for Liu Cixin's story.
"""
from pathlib import Path
from math import cos, pi, sin, radians
import tempfile
import urllib.request
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / 'textures' / 'Earth'
OUT = ROOT / 'textures' / 'Decline'
CACHE = Path(tempfile.gettempdir()) / 'devourer_earth_assets'
NASA = 'https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bathymetry/'
Image.MAX_IMAGE_PIXELS = None

from decline_geography import BELTS


def sstep(low, high, value):
    v = np.clip((value-low)/(high-low),0,1)
    return v*v*(3-2*v)


def mapdata(path, size, mode):
    return np.asarray(Image.open(path).convert(mode).resize(size,Image.Resampling.LANCZOS), dtype='float32')/255


def noise(size, cells, rng):
    coarse = np.uint8(rng.uniform(0,255,(max(3,round(cells*size[1]/size[0])),cells)))
    return np.asarray(Image.fromarray(coarse).resize(size,Image.Resampling.BICUBIC),dtype='float32')/255


def raster(x, file):
    Image.fromarray(np.uint8(np.clip(x,0,1)*255)).save(OUT/file, **({'quality':95,'subsampling':0} if file.endswith('jpg') else {'optimize':True}))


def fetch(name, suffix):
    path = CACHE/name
    if not path.exists():
        urllib.request.urlretrieve(NASA+suffix, path)
    return path


def atlas(name, bounds, size, source_day, source_sea, source_tide, bath):
    west,east,south,north = bounds
    wide,high=size
    lon = np.linspace(west,east,wide,endpoint=False,dtype='float32')[None,:]+(east-west)/(wide*2)
    lat = np.linspace(north,south,high,endpoint=False,dtype='float32')[:,None]-(north-south)/(high*2)
    rng=np.random.default_rng(9213)
    span=east-west
    broad = noise(size,max(10,round(span/2.8)),rng)
    terrain = noise(size,max(12,round(span/.51)),rng)
    fine = noise(size,max(15,round(span/.16)),rng)
    dust=np.zeros(size[::-1],'float32');ash=np.zeros_like(dust);high_air=np.zeros_like(dust)
    burial=np.zeros_like(dust)
    for index, (_,x0,y0,angle,kilometres,width,bend,strength,kind) in enumerate(BELTS):
        c=max(.27,cos(radians(y0)));length=kilometres/111;w=width/111;b=bend/111
        radius=(length+2*w+abs(b)+3)
        ii=np.where(np.abs((lon[0]-x0+180)%360-180)<radius/c)[0]
        jj=np.where(np.abs(lat[:,0]-y0)<radius)[0]
        if len(ii)==0 or len(jj)==0:continue
        idx=np.ix_(jj,ii)
        dx=((lon[0,ii]-x0+180)%360-180)[None,:]*c
        dy=(lat[jj,0]-y0)[:,None]
        a=radians(angle);along=dx*cos(a)+dy*sin(a);cross=-dx*sin(a)+dy*cos(a)
        t=np.clip(along/length,0,1)
        env=sstep(-.07,.035,along)* (1-sstep(.67,1.08,along/length))
        phase=index*2.173
        swirl=b*np.sin(t*np.pi*1.13)+.38*b*np.sin(t*8.9+phase)*np.sin(t*np.pi)
        n1=broad[idx]-.5;n2=terrain[idx]-.5;n3=fine[idx]-.5
        localwidth=.05+w*(t**.73)*(.88+.30*np.sin(6*t+phase))
        offset=cross-swirl-(n1*1.6+n2*.54+n3*.10)*localwidth
        # Distinct narrow filaments entrain and fork as the ash cloud expands.
        filament=(.49+.16*np.sin(offset/(localwidth+.12)*7.2+t*6+phase+n1*11+n2*4)
                  +.11*np.sin(offset/(localwidth+.1)*13.7-t*9+n1*8)+.34*n2+.23*n3)
        g=np.exp(-.5*(offset/(localwidth+.03))**2)
        main=(.42+.76*np.clip(filament,0,1))*g*env*(1-.22*t)*strength
        main=np.clip(main,0,1)
        field=ash if kind=='ash' else dust
        field[idx]=1-(1-field[idx])*(1-main*.99)
        high_air[idx]=1-(1-high_air[idx])*(1-(g**.35)*env*(.35+.25*t)*strength)
        fallout=(g**.60)*env*(1-.48*t)*(.67+n2*.54+n3*.15)*strength
        burial[idx]=1-(1-burial[idx])*(1-fallout*(.87 if kind=='ash' else .43))
    # Older continental aerosol reservoirs have already lost their point-source shape.
    # Each broad filament follows a different path and is optically thin.
    for start,stop,latitude,meander,phase,amount in [
            (-36,97,46,8,.4,.45), (-26,77,15,6,1.4,.49),
            (42,168,33,9,2.3,.42), (99,208,12,7,.8,.28),
            (-113,-18,-16,8,-.9,.26), (-178,-31,52,10,.6,.30)]:
        longitudinal=(lon-start+360)%360
        length=stop-start
        t=longitudinal/length
        center=latitude+meander*np.sin(t*np.pi*2+phase)+2.7*np.sin(t*11.6+phase)
        width=4.0+3.8*(.5+.5*np.sin(t*8+phase))
        distance=lat-center-(broad-.5)*7.6-(terrain-.5)*2.25
        body=np.exp(-.5*(distance/width)**2)*sstep(0,.18,t)*(1-sstep(.72,1,t))
        clouds=body*(.49+.51*broad)*(.79+.21*terrain)*amount
        high_air=1-(1-high_air)*(1-clouds)
    # Ground records years of shifting wind, long after each individual plume
    # has dispersed. Overlapping lobes retain the narrow origins and old margins.
    historic=[(18.0,20.3,-148,19,6.7,.93),(17.7,20.0,-47,12,5.1,.89),
              (7.0,23.5,-126,14,6.3,.82),(24.2,13.0,-163,15,5.2,.85),
              (41.4,13.5,126,17,6.2,.94),(39.8,24.1,48,12,4.6,.90),
              (29.1,-1.5,-150,19,5.7,.92),(14.9,37.7,-75,13,5.1,.93),
              (23.5,36.3,-58,12,3.3,.83),(37.7,38.8,27,15,4.3,.82),
              (121.2,14.5,-146,13,4.4,.89),(110.8,-7.5,154,13,4.8,.89),
              (138.6,36.4,25,12,4.7,.83),(-70.2,-18.9,-49,17,4.9,.83),
              (-156.6,58.3,35,17,4.5,.78),(-98.7,19.1,-125,11,4.9,.81)]
    for k,(cx,cy,bearing,length,width,amount) in enumerate(historic):
        a=radians(bearing);c=max(.3,cos(radians(cy)))
        dx=((lon-cx+180)%360-180)*c;dy=lat-cy
        u=dx*cos(a)+dy*sin(a);v=-dx*sin(a)+dy*cos(a);t=np.clip(u/length,0,1)
        v=v-1.65*np.sin(t*4.4+k*.76)-(broad-.5)*4.0-(terrain-.5)*1.45
        spanwidth=.34+width*(.17+.83*np.sin(t*pi*.83))
        lobe=np.exp(-.5*(v/spanwidth)**2)*sstep(-.8,1.2,u)*(1-sstep(.66,1,t))
        texture_factor=np.clip(.53+.54*broad+.43*terrain-.10*fine,0,1)
        increased=sstep(.05,.70,lobe*texture_factor)*amount
        burial=1-(1-burial)*(1-increased)
    sea=source_sea
    original_water=sea
    depth=np.maximum(0,(1-bath)*255*32)
    limit=(520+125*(np.cos(np.deg2rad(lat))**2)+36*(broad-.5))
    shelf=original_water*(1-sstep(limit-36,limit+34,depth))
    tidal=source_tide
    stranded=np.maximum(shelf,tidal*.96)
    red,green,blue=source_day[:,:,0],source_day[:,:,1],source_day[:,:,2]
    vegetation=sstep(-.035,.09,green-red)*sstep(-.03,.10,green-blue)*(1-sstep(.64,.87,(red+green+blue)/3))
    death=(.29+.65*vegetation)*np.clip(.82+.38*broad+.24*terrain,0,1)*(1-sea)
    death*=1-sstep(.70,.88,np.minimum(red,np.minimum(green,blue)))
    # Dark wet silt, ferric sediment, and the bright lip of an abandoned salt basin.
    norm=np.clip(depth/limit,0,1)
    contour=(.5+.5*np.cos((norm*4.4+terrain*.31+fine*.11)*2*np.pi))
    salt=np.clip(.14+.51*(contour**8)+.35*(1-sstep(.025,.25,norm))+.31*(terrain-.5),0,1)
    brine=np.clip(.25+.66*norm-.45*salt+.35*(broad-.5),0,1)
    sediment=np.stack([.32+.25*terrain+.10*fine,.19+.18*terrain+.09*fine,.105+.12*terrain+.055*fine],axis=-1)
    sediment=sediment*(1-brine[:,:,None]*.66)+np.array([.115,.135,.121])*brine[:,:,None]*.66
    sediment=sediment*(1-salt[:,:,None]*.78)+np.array([.76,.70,.55])*salt[:,:,None]*.78
    # Abandoned floodplain mud is drier and redder than the newly uncovered wet shelves.
    floodiron=tidal*(.43+.49*broad)*(1-sea)
    sediment=sediment*(1-floodiron[:,:,None]*.65)+np.array([.47,.24,.153])*floodiron[:,:,None]*.65
    raster(sediment,name+'-seabed.jpg')
    raster(np.stack((stranded,death,np.clip(burial*(1-sea*.7),0,1)),axis=-1),name+'-ground.png')
    raster(np.stack((ash,dust,high_air),axis=-1),name+'-air.png')
    if name=='global':
        refuges=np.zeros_like(dust)
        for cx,cy,sx,sy,factor in [(8.5,47.3,4,2,.76),(35.1,31.7,2.5,1.5,.30),
                (77.3,29.0,5.5,2.1,.48),(103.9,30.8,4.8,2.2,.52),(-105,39.6,4,2.2,.54),
                (-74,4.6,3,1.7,.56),(38.7,9.1,2,1.5,.47),(85,55,5,2,.30)]:
            dist=(((lon-cx+180)%360-180)/sx)**2+((lat-cy)/sy)**2
            refuges=np.maximum(refuges,np.exp(-.5*dist)*factor)
        raster(refuges*(.25+.75*terrain), 'night-refuges.png')
    print(name, 'water loss in map pixels', round(float(shelf.mean()),4), flush=True)


def main():
    OUT.mkdir(exist_ok=True);CACHE.mkdir(exist_ok=True)
    size=(4096,2048)
    global_bath=fetch('bathy.tif','gebco_08_rev_bath_5400x2700.tif')
    atlas('global',(-180,180,-90,90),size,mapdata(TEX/'earth-july.jpg',size,'RGB'),
          mapdata(TEX/'ocean-mask.png',size,'L'),mapdata(TEX/'tidal-lowlands.png',size,'L'),mapdata(global_bath,size,'L'))
    size=(3072,2723)
    local_bath=fetch('bathy-C1.jpg','gebco_08_rev_bath_C1_grey_geo.jpg')
    with Image.open(local_bath) as im:
        x,y=im.size
        cut=im.crop((round(x*25/90),round(y*35/90),round(x*69/90),round(y*74/90)))
        basin=np.asarray(cut.convert('L').resize(size,Image.Resampling.LANCZOS),dtype='float32')/255
    coastal=mapdata(TEX/'west-asia-shorelines.png',size,'RGB')
    atlas('regional',(25,69,16,55),size,mapdata(TEX/'west-asia-500m.jpg',size,'RGB'),
          coastal[:,:,0],coastal[:,:,1],basin)


if __name__=='__main__':
    main()
