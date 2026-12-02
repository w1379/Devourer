"""Original micro-lighting mask for inhabited roads, loading decks and galleries."""
from pathlib import Path
from random import Random
import numpy as np
from PIL import Image, ImageDraw


def make_atlas():
    prng=Random(4417)
    noise=np.random.default_rng(2472)
    side=1024
    canvas=Image.new('L',(side,side),19)
    draw=ImageDraw.Draw(canvas)
    y=-32
    while y<side:
        height=prng.randint(19,52)
        x=-prng.randint(6,100)
        while x<side:
            width=prng.randint(23,114)
            hot=prng.random()
            base=prng.randrange(32,126) if hot>.17 else prng.randrange(8,30)
            draw.rectangle((x+2,y+2,x+width-2,y+height-2),fill=base)
            if hot>.2:
                pitch=prng.randrange(5,10)
                for row in range(y+5,y+height-3,pitch):
                    xx=x+4+prng.randint(0,3)
                    while xx<x+width-5:
                        span=prng.randint(2,12)
                        if prng.random()<.73:
                            draw.rectangle((xx,row,min(x+width-4,xx+span),row+prng.randrange(1,4)),
                                           fill=prng.randint(133,253))
                        xx+=span+prng.randint(2,6)
            if hot>.92:
                draw.line((x+3,y+3,x+3,y+height-3),fill=230,width=2)
            x+=width
        y+=height
    values=np.asarray(canvas).astype('f')
    values=np.clip(values+noise.normal(0,4,values.shape),0,255).astype('uint8')
    output=Path(__file__).resolve().parents[2]/'textures'/'ironwork'/'Metropolitan_operating_floors.png'
    Image.fromarray(values).save(output,optimize=True)


if __name__=='__main__':
    make_atlas()
