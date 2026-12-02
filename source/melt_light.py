"""Low-atmosphere irradiance from hot terrestrial openings, registered to Earth."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter

ROOT=Path(__file__).resolve().parents[1]/'textures'


def generate():
    size=(4096,2048)
    def grey(path,channel=0):
        with Image.open(path) as im:
            return np.asarray(im.getchannel(channel).resize(size,Image.Resampling.BOX),dtype='f')/255
    heat=grey(ROOT/'Tectonics/global_faults.png',2)
    ocean=grey(ROOT/'Earth/ocean-mask.png')
    shelf=grey(ROOT/'Decline/global-ground.png')
    flux=np.power(heat,1.6)*(1-ocean*(1-shelf))
    plate=Image.fromarray(np.uint8(np.clip(flux,0,1)*255))
    # Two measured map scales, about 12 and 34 km at the equator.
    broad=np.asarray(plate.filter(ImageFilter.GaussianBlur(3.5)),dtype='f')
    near=np.asarray(plate.filter(ImageFilter.GaussianBlur(1.25)),dtype='f')
    energy=np.clip(.9*near+1.15*broad,0,255)
    Image.fromarray(energy.astype('uint8')).save(ROOT/'Tectonics/cloud_thermal_return.png',optimize=True)


if __name__=='__main__':
    generate()
