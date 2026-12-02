"""Assemble rendered eye tiles into a full-height, left-over-right VR360 JPEG."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work" / "quest-16k"
WIDTH, HEIGHT = 16384, 8192
TILE_W, TILE_H, PAD = 4096, 2048, 48
SHOTS = {
    "04": ("04", "04_Freight_Line"),
    "05": ("05-drum", "05_Night_Shift"),
}


def tiles():
    for y in range(0, HEIGHT, TILE_H):
        for x in range(0, WIDTH, TILE_W):
            bounds = (max(0, x - PAD), max(0, y - PAD),
                      min(WIDTH, x + TILE_W + PAD), min(HEIGHT, y + TILE_H + PAD))
            yield x, y, bounds


def pack(shot):
    from PIL import Image, ImageCms, ImageStat

    folder_name, stem = SHOTS[shot]
    folder = WORK / "tiles" / folder_name
    output = ROOT / "stills" / "Quest-16K" / f"{stem}_16K_360_TB.jpg"
    output.parent.mkdir(parents=True, exist_ok=True)
    # The two panoramas together exceed Pillow's default input pixel limit.
    Image.MAX_IMAGE_PIXELS = WIDTH * HEIGHT * 2
    photo = Image.new("RGB", (WIDTH, HEIGHT * 2))
    reference_size = (256, 128)
    references = []
    for eye, offset in (("left", 0), ("right", HEIGHT)):
        for x, y, (left, top, right, bottom) in tiles():
            path = folder / f"{x:05}_{y:05}_{eye}.png"
            with Image.open(path) as tile:
                if tile.size != (right - left, bottom - top) or tile.mode != "RGB":
                    raise ValueError(f"Unexpected tile raster in {path}")
                crop = tile.crop((x - left, y - top, x - left + TILE_W, y - top + TILE_H))
                photo.paste(crop, (x, offset + y))
                references.append(((x, offset + y, x + TILE_W, offset + y + TILE_H),
                                   crop.resize(reference_size, Image.Resampling.BOX)))
    pending = output.with_suffix(".partial.jpg")
    exif = Image.Exif()
    exif[270] = f"The Devourer / {stem} / 360 x 180 equirectangular stereo / top: left, bottom: right"
    exif[305] = "Blender Cycles"
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    photo.save(pending, quality=96, subsampling=0, progressive=False, icc_profile=profile, exif=exif)
    photo.close()

    from PIL import ImageChops
    with Image.open(pending) as check:
        check.load()
        if check.size != (WIDTH, HEIGHT * 2):
            raise ValueError(f"Unexpected delivery dimensions {check.size}")
        for box, reference in references:
            region = check.crop(box).resize(reference_size, Image.Resampling.BOX)
            diff = ImageStat.Stat(ImageChops.difference(region, reference))
            if max(diff.mean) > 1:
                raise ValueError(f"Eye assembly check failed at {box}: {diff.mean}")
    pending.replace(output)
    print(f"Verified {output} ({output.stat().st_size:,} bytes)", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shot", choices=SHOTS)
    pack(parser.parse_args().shot)
