"""Author displaced crust and thermally active rifts in surveyed kilometres.

R = fresh/collapsed terrain, G = elevation about byte 128, B = optical heat.
Raster samples are shared by the displaced ground and the material. No art is
projected into the camera frame. Requires NumPy, SciPy, and Pillow.
"""
from functools import lru_cache
from pathlib import Path
import math
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
from PIL import Image
from fault_geography import FAULTS,ATLASES

OUT=Path(__file__).resolve().parents[1]/'textures'/'Tectonics'
KM=math.pi*6371/180


def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)


@lru_cache(maxsize=32)
def tile(seed):
    return np.random.default_rng(seed).uniform(-1,1,(257,257)).astype('f')


def field(x,y,sx,sy,seed):
    """Continuous, non-directional value noise in physical coordinates."""
    a=x/sx
    b=y/sy
    i=np.floor(a).astype('i');j=np.floor(b).astype('i')
    p=smooth(a-i);q=smooth(b-j)
    grid=tile(seed)
    low=grid[j%257,i%257]*(1-p)+grid[j%257,(i+1)%257]*p
    high=grid[(j+1)%257,i%257]*(1-p)+grid[(j+1)%257,(i+1)%257]*p
    return low*(1-q)+high*q


class Province:
    def __init__(self,f):
        self.f=f
        ll=np.asarray(f.points)
        self.kx=KM*math.cos(math.radians(ll[:,1].mean()))
        xy=ll*np.array([self.kx,KM])
        distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
        self.length=distance[-1]
        self.s=np.linspace(0,self.length,round(self.length/1.6)+1)
        pos=np.column_stack([gaussian_filter1d(np.interp(self.s,distance,axis),7,mode='nearest') for axis in xy.T])
        tangent=np.gradient(pos,axis=0)
        normal=np.column_stack((-tangent[:,1],tangent[:,0]))
        normal/=np.linalg.norm(normal,axis=1)[:,None]
        zero=0*self.s
        j=f.seed
        self.pos=pos+normal*(5.0*field(self.s,zero,78,1,j)
                             +1.1*field(self.s,zero,30,1,j+1))[:,None]
        tangent=np.gradient(self.pos,axis=0)
        self.tan=tangent/np.linalg.norm(tangent,axis=1)[:,None]
        self.norm=np.column_stack((-self.tan[:,1],self.tan[:,0]))
        self.tree=cKDTree(self.pos)
        self.bounds=np.c_[self.pos[:,0]/self.kx,self.pos[:,1]/KM]

    def samples(self,x,y,pixel):
        dist,indices=self.tree.query(np.c_[x.ravel(),y.ravel()])
        vec=np.c_[x.ravel(),y.ravel()]-self.pos[indices]
        s=self.s[indices]+np.sum(vec*self.tan[indices],axis=1)
        t=np.copysign(dist,np.sum(vec*self.norm[indices],axis=1))
        # Outside an endpoint the nearest station stays fixed. Fade on its
        # projected chainage to keep the terminal scars naturally feathered.
        cap=smooth(s/105)*smooth((self.length-s)/120)
        s,t,cap=[v.reshape(x.shape) for v in (s,t,cap)]
        j=self.f.seed;w=self.f.width
        def along(scale,seed):
            return field(s,0*s,scale,1,j+seed)
        def local(xs,ys,seed):
            return field(s,t,xs,ys,j+seed)
        wide=(.56+.27*along(207,6)+.19*along(69,7)+.07*along(24,8))*w
        wide=np.maximum(.18*w,wide)
        # Oblique, stepped walls with talus fans and abandoned raised benches.
        debris=local(14.6,11,16)*3.1+local(5.4,5.6,17)*1.6
        left=wide*(1+.26*along(75,9))+.055*w*along(14,10)+debris
        right=wide*(.82+.39*along(107,11))+.051*w*along(21,12)-debris
        d=np.maximum(t-left,-t-right)
        floor=1-smooth((d+3)/12)
        banks=np.exp(-abs(d)/np.where(t>=0,26,13))
        slices=np.floor((s+17*local(95,67,13))/np.maximum(23.,.51*w))
        ledge=tile(j+14)[0,slices.astype('i')%257]
        block=smooth((t-left-1)/9)*(1-smooth((t-left-10)/(36+.3*w)))
        opposite=smooth((-t-right+3)/12)*(1-smooth((-t-right-7)/28))
        floor_height=-2.25-1.65*(.5+.5*along(140,19))-.62*local(35,20,20)
        height=(floor*floor_height+block*(2.8+1.65*ledge)+opposite*(1.4+.9*along(65,22))
                +floor*.82*smooth((local(43,25,23)-.15)/.5))*cap
        damage=(floor*(.83+.13*local(46,20,26))+.32*banks+.15*(block+opposite))
        damage=np.clip(damage,0,1)*cap

        # Melt collects between foundering slabs, rises along several en-echelon
        # dikes, and spreads into short lobate lakes at extensional junctions.
        # Correlated kilometre-scale irregular edges survive in the close cameras.
        scale=.60+.56*self.f.activity
        core=wide*(.23*along(130,28)+.31*along(270,29)) + .1*w*along(35,31)
        q=t-core
        molten=0*s
        for k,(offset,amp,l1,l2) in enumerate(((.0,1.,173,52),(-.62,.77,227,72),(.66,.62,279,69))):
            n=32+k*7
            track=(core+offset*wide+wide*(.40*along(l1,n)+.22*along(l2,n+1))
                   +3.2*along(13,n+2))
            # A narrow, discontinuous incandescent axis with wider lava windows.
            opening=.80+.48*along(l1,n+3)+.24*along(l2,n+4)+.16*along(16,n+5)
            vent=smooth((opening-.49)/.76)
            seam=(.9+.019*w+(.093*w)*vent**1.8)*amp*scale
            delta=np.abs(t-track+.38*debris)
            band=1-smooth((delta-seam*.18)/(seam*.88+pixel*.29))
            smoulder=np.exp(-(delta/(seam*1.65+pixel*.12))**1.6)
            # Each open stretch has different start/stop chainages. Numerous
            # collapsed sections are fully roofed over by dark basalt.
            chamber=along(185+k*46,85+k)*.68+along(65,94+k)*.37+along(23,98+k)*.2
            persistence=.23+.77*smooth((chamber+.24)/.78) if k==0 else .08+.92*smooth((chamber+.06)/.62)
            crust=local(21,12,n+6)+.40*local(6.5,5,142+k)
            lids=.28+.72*smooth((crust+.45)/.86)
            melt=amp*(.15*smoulder+.93*band*(.29+.71*vent))*lids*persistence
            molten=np.maximum(molten,melt)
        basin_size=(.20+.65*smooth((along(210,57)+.52)/1.1))*(.58+.42*smooth((along(69,58)+.46)/.9))
        lagoon=(1-smooth((abs(q+wide*.12)-wide*.13*basin_size)/(wide*.6*basin_size+1)))
        rafts=local(28,19,59)+.42*local(11,7,60)+.20*local(4.4,3.9,61)
        islands=smooth((rafts+.11)/.65)
        vitreous=smooth((basin_size-.29)/.44)
        interior=local(22,16,143)+.42*local(8.4,5.2,144)+.19*local(3.4,2.7,145)
        margins=np.exp(-(interior/.17)**2)
        lake=(.14+.45*(1-islands)+.34*margins)*lagoon*vitreous*scale
        # Broad incandescent breakouts spill down one side of individual basins.
        # Their lobate toes and cool islands make the opening read as broken land.
        spill=core+.35*wide*np.sin(s/88+.8*along(190,146))
        pocket=smooth((local(102,55,147)+.48)/1.)*smooth((along(213,148)+.13)/.68)
        reach=np.maximum(2,wide*(.28+.66*pocket+.13*along(34,149)))
        tongue=(1-smooth((abs(t-spill)-reach*.28)/(reach*.76)))*pocket
        lava_fingers=tongue*(.17+.80*smooth((interior+.3)/.85))
        lake=np.maximum(lake,lava_fingers)
        molten=np.maximum(molten,lake)
        # Transverse scarps are only intermittently exposed. They join a few
        # branches obliquely and divide the broadest molten basins into plates.
        en=s+(.78*t+10*local(120,40,63))
        cross=field(en,0*en,91,1,j+64)
        line=np.exp(-((cross-.02)/.12)**2)
        extensions=line*floor*(.12+.43*vitreous)*smooth((local(210,95,65)+.22)/.75)
        molten=np.maximum(molten,extensions)
        active=(.65+.30*self.f.activity)*(.74+.26*smooth((along(350,66)+.52)/1.05))
        thermal=molten*cap*active*(1-smooth((d+1)/21))
        return np.uint8(damage*255),np.uint8(np.clip(128+height*127/7,0,255)),np.uint8(np.clip(thermal,0,1)*255)


def author(region,provinces):
    (west,south,east,north),(width,height)=ATLASES[region]
    dx=(east-west)/width;dy=(north-south)/height
    data=np.zeros((height,width,3),dtype='uint8')
    data[:,:,1]=128
    side=224
    for p in provinces:
        span=1.65*p.f.width+35
        left,bottom=p.bounds.min(axis=0)-[span/p.kx,span/KM]
        right,top=p.bounds.max(axis=0)+[span/p.kx,span/KM]
        x0=max(0,int((left-west)/dx));x1=min(width,math.ceil((right-west)/dx))
        y0=max(0,int((north-top)/dy));y1=min(height,math.ceil((north-bottom)/dy))
        if x0>=x1 or y0>=y1:continue
        for v in range(y0,y1,side):
            ve=min(y1,v+side)
            for u in range(x0,x1,side):
                ue=min(x1,u+side)
                mid=((west+(ue+u)*.5*dx)*p.kx,(north-(ve+v)*.5*dy)*KM)
                if p.tree.query(mid)[0]>span+math.hypot((ue-u)*dx*p.kx,(ve-v)*dy*KM)*.5:continue
                x,y=np.meshgrid((west+(np.arange(u,ue)+.5)*dx)*p.kx,(north-(np.arange(v,ve)+.5)*dy)*KM)
                damage,elev,heat=p.samples(x,y,(dx*p.kx+dy*KM)*.5)
                view=data[v:ve,u:ue]
                # At joining scarps retain the deeper floor. Outside the valley
                # the greater uplift survives for the transcurrent escarpment.
                ag=view[:,:,1];low=np.minimum(ag,elev);high=np.maximum(ag,elev)
                view[:,:,1]=np.where(low<127,low,high)
                np.maximum(view[:,:,0],damage,out=view[:,:,0])
                np.maximum(view[:,:,2],heat,out=view[:,:,2])
        print(region,p.f.name,flush=True)
    destination=OUT/(region+'_faults.png')
    pending=OUT/(region+'_pending.png')
    Image.fromarray(data).save(pending,compress_level=5)
    pending.replace(destination)
    print('Packed atlas',region,int(data[:,:,2].max()),flush=True)


if __name__=='__main__':
    import sys
    OUT.mkdir(parents=True,exist_ok=True)
    paths=[Province(f) for f in FAULTS]
    for region in sys.argv[1:] or ATLASES:
        author(region,paths)
