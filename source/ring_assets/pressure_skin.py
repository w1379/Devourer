"""Packed reflectance / cold-rolled relief / roughness of tanker service plating."""
from pathlib import Path
from random import Random
import numpy as np
from PIL import Image, ImageDraw


def make_atlas():
    rng=Random(13911)
    size=1024
    canvas=Image.new('RGB',(size,size),(157,85,141))
    draw=ImageDraw.Draw(canvas)
    y=-92
    while y<size:
        height=rng.randint(135,229)
        x=-rng.randint(30,190)
        while x<size:
            width=rng.randint(115,252)
            refl=rng.randint(185,220)
            deep=rng.randrange(121,135)
            rough=rng.randint(99,169)
            draw.rectangle((x+2,y+2,x+width-3,y+height-3),fill=(refl,deep,rough))
            draw.line((x+5,y+4,x+width-6,y+4),fill=(refl+3,144,rough+6),width=2)
            draw.line((x+4,y+5,x+4,y+height-5),fill=(refl+2,136,rough+6),width=1)
            for px in range(x+11,x+width-8,16):
                for py in (y+9,y+height-11):
                    draw.ellipse((px,py,px+2,py+2),fill=(refl-25,110,rough+7))
            if rng.random()<.48:
                hx=x+rng.randint(12,26)
                hy=y+rng.randint(15,42)
                w=rng.randint(14,43)
                h=rng.randint(16,41)
                draw.rounded_rectangle((hx,hy,hx+w,hy+h),radius=4,outline=(119,75,156),width=2)
                if rng.random()<.6:
                    for k in range(hy+4,hy+h-2,4):
                        draw.line((hx+4,k,hx+w-4,k),fill=(110,101,161),width=1)
                for inc in (0,4,8):
                    draw.line((hx+w+6,hy+inc,hx+w+11+inc,hy+inc),fill=(157,126,143))
            if rng.random()<.25:
                for j in range(rng.randrange(3,7)):
                    sy=y+height-24-j*4
                    draw.line((x+width-39,sy,x+width-11,sy),fill=(133,121,171),width=2)
            x+=width
        y+=height
    img=np.asarray(canvas).astype('f')
    noise=np.random.default_rng(1572)
    img[:,:,0]+=noise.normal(0,1.7,(size,size))
    img[:,:,2]+=noise.normal(0,2.8,(size,size))
    output=Path(__file__).resolve().parents[2]/'textures'/'ironwork'/'Carrier_service_skin.png'
    Image.fromarray(img.clip(0,255).astype('uint8')).save(output,optimize=True)


if __name__=='__main__':
    make_atlas()
