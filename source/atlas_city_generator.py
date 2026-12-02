"""Build the full-scale settlement map from NASA VIIRS and drafted transport routes.

Run with system Python (NumPy, Pillow). Input is NASA Black Marble 2016 3-km
grayscale Earth at Night, world equirectangular JPG. No Earth coastline is used.
    python atlas_city_generator.py --viirs /path/to/night-lights.jpg
"""
import argparse
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image


ROOT=Path(__file__).resolve().parents[1]
WIDTH,HEIGHT=16384,3840
ORBIT,SECTION=math.tau*20,29.48629681603139
DU,DV=WIDTH/ORBIT,HEIGHT/SECTION
Image.MAX_IMAGE_PIXELS=160_000_000

# Inner continental interiors and river basins. The atlas samples and warps
# fragments of these light fields, never land polygons or geographical outlines.
DONORS=[
    (7.0,51.48,2.0),(9.81,48.78,2.7),(9.42,45.48,2.0),(11.27,44.55,2.2),
    (4.58,50.65,2.05),(21.03,52.12,2.2),(16.8,49.53,2.6),(37.58,55.71,3.0),
    (73.98,31.54,2.7),(77.15,28.56,2.9),(80.8,26.6,2.5),(75.7,30.89,2.4),
    (114.46,34.58,3.3),(116.87,36.48,2.8),(104.11,30.69,2.8),(114.3,30.58,2.7),
    (118.44,31.91,2.4),(109.00,34.36,2.1),(112.39,34.59,2.35),(113.65,37.84,2.5),
    (-84.36,39.70,3.5),(-81.46,41.11,3.0),(-75.9,40.63,2.7),(-84.21,33.94,3.0),
    (-96.99,32.96,2.9),(-90.04,38.62,2.8),(-100.34,25.67,2.4),(-99.09,19.46,2.0),
    (-46.96,-23.27,2.35),(-58.82,-34.60,2.85),(32.00,30.62,2.15),(28.09,-26.13,2.55),
]

# Networks are drafted on the unwrapped vessel in units of 1,000 km. They
# deliberately separate continents of settlement with large uninhabited reaches.
# A unit of longitude can cross zero on both sides of the major circle.
PROVINCES=[
    (1.35,[(116.4,12.9),(119.6,14.0),(123.4,14.6),(126.7,15.9),(130.16,16.0),(133.2,17.3),(138.6,19.3)]),
    (1.12,[(26.4,13.4),(29.7,14.3),(33.9,14.6),(35.8,15.74),(40.6,16.1),(44.5,14.8),(46.9,13.0)]),
    (1.00,[(49.9,6.3),(54.1,6.8),(59.2,8.35),(62.6,7.9),(66.2,9.54),(71.7,10.8)]),
    (.92,[(71.5,18.1),(75.4,16.5),(78.0,14.6),(82.1,12.65),(85.8,12.5),(89.1,10.9)]),
    (1.38,[(91.9,9.1),(96.8,8.5),(100.5,8.1),(105.6,6.43),(108.9,5.35),(111.6,3.8)]),
    (1.08,[(.4,7.3),(3.1,7.1),(6.0,8.2),(8.5,9.57),(11.1,8.1),(13.6,8.5),(17.1,10.75)]),
    (.66,[(17.8,22.2),(21.7,22.65),(25.6,24.5),(27.5,25.9),(31.63,26.1)]),
    (.8,[(52.2,24.0),(55.0,23.6),(58.6,21.8),(63.2,22.30),(68.1,20.8)]),
    (1.05,[(79.3,27.0),(82.8,26.6),(86.1,24.5),(91.1,24.9),(95.4,26.72),(99.4,26.55)]),
    (.85,[(106.2,25.7),(109.1,26.8),(111.9,29.0),(115.4,30.4),(120.1,30.0),(124.7,32.1)]),
    (.65,[(13.6,-.65),(19.0,-.12),(21.7,1.9),(26.5,2.7),(31.0,1.6)]),
    (.75,[(36.3,6.6),(37.6,6.25),(41.5,4.65),(45.30,3.7),(48.8,2.2)]),
    (.59,[(16.1,14.9),(18.0,16.2),(21.7,16.4),(23.8,17.7)]),
    (.83,[(99.6,18.1),(103.4,18.5),(106.3,19.8),(110.9,19.8),(114.5,21.0)]),
    (1.14,[(85.7,27.8),(90.0,28.9),(94.7,29.0),(98.6,30.3),(103.8,30.7),(106.8,31.8),(111.6,31.1)]),
    (.87,[(111.8,6.4),(115.1,5.2),(118.4,6.5),(122.4,5.7),(128.9,6.15)]),
]

HARBORS=[(11.1,8.1),(37.6,6.25),(71.7,10.8),(96.8,8.5),(118.4,6.5)]
WARDS=[(4.5,16.0),(35.8,15.74),(8.5,9.57),(59.2,8.35),(82.1,12.65),(105.6,6.43)]


def display(x):
    return np.where(x>.0031308,1.055*np.maximum(x,0)**(1/2.4)-.055,12.92*x)


class Atlas:
    def __init__(self,viirs):
        self.src=np.asarray(Image.open(viirs).convert('L'))
        self.tex=np.zeros((HEIGHT,WIDTH,3),dtype=np.uint8)
        self.rng=np.random.default_rng(196209)
        self.donor_order=list(self.rng.permutation(len(DONORS)))
        self.donor_index=0
        self.stamps=0

    def sample_donor(self,xx,yy,coverage=1.):
        index=self.donor_order[self.donor_index%len(DONORS)];self.donor_index+=1
        lon,lat,span=DONORS[index];h,w=self.src.shape
        rad=span*w/360*self.rng.uniform(1.22,1.82)*coverage;cx=(lon+180)*w/360;cy=(90-lat)*h/180
        sx=np.mod(cx+xx*rad,w-1);sy=np.clip(cy+yy*rad,0,h-2)
        ix=np.floor(sx).astype(int);iy=np.floor(sy).astype(int);fx=sx-ix;fy=sy-iy
        return ((self.src[iy,ix]*(1-fx)+self.src[iy,ix+1]*fx)*(1-fy)+
                (self.src[iy+1,ix]*(1-fx)+self.src[iy+1,ix+1]*fx)*fy)/255

    def write_patch(self,x,y,patch):
        h,w=patch.shape[:2];x%=WIDTH;y%=HEIGHT
        if x+w<=WIDTH and y+h<=HEIGHT:
            v=self.tex[y:y+h,x:x+w];np.maximum(v,patch,out=v);return
        for dy,ny in ((0,min(h,HEIGHT-y)),(HEIGHT-y,max(0,y+h-HEIGHT))):
            if ny==0:continue
            for dx,nx in ((0,min(w,WIDTH-x)),(WIDTH-x,max(0,x+w-WIDTH))):
                if nx==0:continue
                dest=self.tex[(y+dy)%HEIGHT:(y+dy)%HEIGHT+ny,(x+dx)%WIDTH:(x+dx)%WIDTH+nx]
                np.maximum(dest,patch[dy:dy+ny,dx:dx+nx],out=dest)

    def settlement(self,position,radius,azimuth,power,thermal,coverage=1.):
        """A clipped conurbation, sheared along its underlying transport spine."""
        self.stamps+=1;rng=self.rng
        x,y=position;rx,ry=radius;ca,sa=math.cos(azimuth),math.sin(azimuth)
        w=int(math.ceil(DU*(abs(ca)*rx+abs(sa)*ry)*1.16));h=int(math.ceil(DV*(abs(sa)*rx+abs(ca)*ry)*1.16))
        cx,cy=round(x*DU),round(y*DV)
        dx=(np.arange(-w,w+1,dtype=np.float32)/DU)[None,:];dy=(np.arange(-h,h+1,dtype=np.float32)/DV)[:,None]
        a=(ca*dx+sa*dy)/rx;b=(-sa*dx+ca*dy)/ry
        angles=rng.uniform(-math.pi,math.pi,6)
        # Bend each donor fragment around a different set of terrace lines.
        sx=a+.042*np.sin(b*3.7+angles[0])+.048*np.sin(a*2.9+b*3.2+angles[1])+rng.uniform(-.15,.15)*b
        sy=b+.063*np.sin(a*3.1+angles[2])+.023*np.sin(a*7.2-b*2.6+angles[3])+.025*np.sin(b*4.4+angles[4])
        env=np.clip(2.4*(1.03-np.maximum(abs(a)*(.95+.11*np.sin(b*6+angles[2])),abs(b)*(.94+.18*np.sin(a*5.4+angles[1])))),0,1)
        # A corridor is long and narrow, but the kilometric scale of the urban
        # map inside it is invariant. Preserve this metric before sampling;
        # otherwise a market town would stretch into an implausible light streak.
        aspect=math.sqrt(rx/ry)
        ux=sx*aspect;uy=sy/aspect
        src=self.sample_donor(ux,uy,coverage)
        raw=np.maximum((src-.022)/.978,0)**1.54
        # The coarser VIIRS signal sets neighborhood occupancy. A second,
        # independently oriented high-resolution field resolves dark blocks and
        # lighted rights-of-way even in saturated metropolitan cores.
        micro=self.sample_donor(.68*ux-.73*uy,.73*ux+.68*uy,coverage*2.95)
        in_core=np.clip(raw*1.85,0,1)
        blocks=.24+.76*np.clip(micro*2.4,0,1)**.57
        raw*=1-(1-blocks)*in_core
        # Break up the saturated city-center cores into street / building texture.
        cadence=(np.sin(sx*rx*DU*.91+sy*ry*DV*.33+angles[4])*.5+.5)**12
        transverse=(np.sin(sy*ry*DV*1.10-sx*rx*DU*.17+angles[3])*.5+.5)**15
        fabric=(1-.32*cadence)*(1-.26*transverse)*rng.uniform(.76,1.16,raw.shape)
        v=np.clip(raw*env*fabric*power,0,1)
        # River ports and loading districts tend cooler than neighboring housing.
        hue=np.clip(thermal+.16*np.sin(2.4*sx+3.1*sy+angles[4])+.11*raw,0,1)**1.67
        red=.99-.29*hue;green=.37+.48*hue;blue=.083+.89*hue
        values=[]
        for ch in (red,green,blue):values.append(np.uint8(np.clip(display(v*ch)*255,0,255)))
        self.write_patch(cx-w,cy-h,np.stack(values,axis=-1))

    def points(self,x,y,light,color):
        xp=np.rint(x*DU).astype(int)%WIDTH;yp=np.rint(y*DV).astype(int)%HEIGHT
        for ch in range(3):
            val=np.uint8(np.clip(display(np.minimum(1,light*color[ch]))*255,0,255))
            np.maximum.at(self.tex[:,:,ch],(yp,xp),val)

    def railway(self,start,end,factor,thermal=0,minor=False):
        rng=self.rng;a,b=np.asarray(start),np.asarray(end);dv=b-a;length=np.linalg.norm(dv)
        normal=np.array((-dv[1],dv[0]))/max(length,.001)
        # Consecutive segments share both station coordinates but curve individually.
        ts=np.linspace(0,1,max(14,round(length*DU*1.7)),dtype=np.float32)
        bend=rng.uniform(-.105,.105)*length;second=rng.uniform(-.048,.048)*length
        shape=np.sin(math.pi*ts)*bend+np.sin(2*math.pi*ts)*second
        p=a+ts[:,None]*dv+shape[:,None]*normal
        pulse=np.sin(length*ts*66+rng.uniform(0,6))*.5+.5
        duty=rng.random(len(ts))>.08
        intensity=factor*(.016+.19*pulse**7)*(.63+.37*np.sin(ts*11+.32)**2)*duty
        color=np.array([.9,.59,.29])*(1-thermal)+np.array([.68,.81,.94])*thermal
        self.points(p[:,0],p[:,1],intensity,color)
        if minor:return
        # Switching yards and siding pairs grow along an arterial, with deliberately
        # long dark gaps beyond the inhabited factories.
        for tt in rng.uniform(.055,.945,max(2,round(length*2.0))):
            i=round(tt*(len(ts)-1));node=p[i]
            axis=dv/length;sp=rng.uniform(.014,.057)
            qr=rng.normal(0,1,(rng.integers(8,29),2))
            pt=node+qr[:,0,None]*sp*axis+qr[:,1,None]*sp*.43*normal
            self.points(pt[:,0],pt[:,1],rng.uniform(.12,.57,len(pt))*factor,color)

    def draw_province(self,scale,route):
        rng=self.rng
        route=np.asarray(route,dtype=float)
        # Port/district temperatures remain related across a basin.
        thermal=rng.uniform(.05,.90)
        for j,(a,b) in enumerate(zip(route,route[1:])):
            self.railway(a,b,.78*scale,thermal)
            # Provincial industry reaches far beyond municipal cores. Sampling
            # broad swathes of terrestrial interior at a finer spatial scale
            # supplies thousands of small works along connected river-like belts.
            d=b-a;axis=math.atan2(d[1],d[0]);normal=np.array((-d[1],d[0]))/np.linalg.norm(d)
            regional=(a+b)*.5+normal*rng.uniform(-.48,.48)
            self.settlement(regional,(np.linalg.norm(d)*rng.uniform(.85,1.1),rng.uniform(1.35,2.4)),axis+rng.uniform(-.17,.17),rng.uniform(.38,.64)*scale,thermal,2.05)
            if j%3==0:
                mid=(a+b)*.5;d=b-a;axis=math.atan2(d[1],d[0]);n=np.array((-d[1],d[0]))/np.linalg.norm(d)
                mid+=n*rng.uniform(-.25,.25)
                self.settlement(mid,(rng.uniform(.63,1.9),rng.uniform(.29,.63)),axis,rng.uniform(.34,.67)*scale,thermal)
        kernel=int(rng.integers(1,len(route)-1))
        for j,p in enumerate(route):
            vx=route[min(j+1,len(route)-1)]-route[max(0,j-1)]
            axis=math.atan2(vx[1],vx[0]);normal=np.array((-math.sin(axis),math.cos(axis)))
            amp=rng.uniform(.66,1.12)*(1.35 if j==kernel else 1)
            self.settlement(p,(rng.uniform(1.04,2.68)*amp,rng.uniform(.63,1.33)*amp),axis+rng.uniform(-.48,.48),rng.uniform(.72,1.3)*scale,thermal)
            for k in range(rng.integers(1,4)):
                side=(-1 if k%2 else 1)*(-1 if j%2 else 1)
                away=rng.uniform(.52,2.43)*side;sideways=rng.uniform(-.9,1.28)
                off=p+away*normal+sideways*vx/np.linalg.norm(vx)
                self.railway(p,off,rng.uniform(.47,.7)*scale,thermal,True)
                self.settlement(off,(rng.uniform(.44,1.56),rng.uniform(.22,.61)),axis+side*rng.uniform(.3,1.2),rng.uniform(.37,.85)*scale,thermal)
                if rng.random()<.43:
                    last=off+normal*side*rng.uniform(.38,.98)+vx/np.linalg.norm(vx)*rng.uniform(-.80,.94)
                    self.railway(off,last,.39*scale,thermal,True)
                    self.settlement(last,(rng.uniform(.20,.62),rng.uniform(.105,.38)),axis+rng.uniform(-.7,.7),rng.uniform(.20,.57)*scale,thermal)

    def build(self):
        for scale,route in PROVINCES:self.draw_province(scale,route)
        for x,y in WARDS:
            self.settlement((x,y),(2.8,1.35),self.rng.uniform(-.42,.42),1.26,self.rng.uniform(.18,.58))
        for x,y in HARBORS:
            self.settlement((x,y),(1.92,.83),self.rng.uniform(-.46,.58),1.16,.85)
            for k in range(8):
                a=np.array((x+self.rng.uniform(-.95,.9),y+self.rng.uniform(-.50,.52)))
                b=a+np.array((self.rng.uniform(.21,.82),self.rng.uniform(-.12,.12)))
                self.railway(a,b,1.25,.9,True)
        for i in range(75):
            self.settlement((self.rng.uniform(0,ORBIT),self.rng.uniform(0,SECTION)),(self.rng.uniform(.19,.82),self.rng.uniform(.12,.35)),self.rng.uniform(-2,2),self.rng.uniform(.18,.66),self.rng.uniform(.05,.95))
        return Image.fromarray(np.flip(self.tex,axis=0))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--viirs',type=Path,default=Path(os.getenv('TEMP','/tmp'))/'devourer_earth_assets'/'lights.jpg')
    parser.add_argument('--output',type=Path,default=ROOT/'textures'/'ironwork'/'Imperial_settlement_geography.png')
    options=parser.parse_args();atlas=Atlas(options.viirs);image=atlas.build()
    image.save(options.output,compress_level=5)
    print('Registered',atlas.stamps,'warped settlement fields across',WIDTH,'x',HEIGHT,'pixels:',options.output)


if __name__=='__main__':main()
