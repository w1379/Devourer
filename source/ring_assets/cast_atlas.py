"""Original relief and luminous glazing maps for the generation ship's steel skin.

Run with system Python and Pillow. The Blender scene packs the resulting images.
Quantities of light are deliberately uneven: wards are occupied, most armor is dark.
"""
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw


TARGET = Path(__file__).resolve().parents[2] / "textures" / "ironwork"
SIZE = 2048
r = Random(24213)
albedo = Image.new("RGB", (SIZE, SIZE), (74, 77, 78))
packed = Image.new("RGB", (SIZE, SIZE), (161, 75, 128))
lights = Image.new("RGB", (SIZE, SIZE))
surfaces = [ImageDraw.Draw(im) for im in (albedo, packed, lights)]
color, relief, glow = surfaces


def segments(a, b, minimum, maximum):
    divisions = [a]
    while b - divisions[-1] > minimum * 1.8:
        step = r.randint(minimum, maximum)
        if b - (divisions[-1] + step) < minimum * 0.6:
            break
        divisions.append(divisions[-1] + step)
    return zip(divisions, divisions[1:] + [b])


def polygon(x, y, w, h, bevel):
    return [(x + bevel, y), (x + w, y), (x + w, y + h - bevel),
            (x + w - bevel, y + h), (x, y + h), (x, y + bevel)]


def iron(c, patina):
    return (max(10, int(c + 5 * patina)), max(10, int(c + 1.5)),
            max(10, int(c - 5 * patina + 2)))


def line_pair(points, c=128):
    color.line(points, fill=(c, c + 1, c + 2), width=2)
    relief.line(points, fill=(120, 163, 145), width=2)


def windows(x, y, count, pitch, hue):
    for i in range(count):
        if r.random() < .22:
            continue
        k = r.uniform(.25, 1.0)
        glow.rectangle((x + i * pitch, y, x + i * pitch + 2, y + 1),
                       fill=tuple(int(c * k) for c in hue))


def make_bay(x, y, w, h, lightward, metallic, patina):
    value = max(85, min(154, int(116+(metallic-116)*.54 + r.gauss(0, 4.3))))
    b = r.randint(1, max(2, min(w, h) // 6))
    shape = polygon(x, y, w, h, b)
    color.polygon(shape, iron(value, patina))
    relief.polygon(shape, (r.randint(103, 170), r.randint(106, 138), 184))
    if min(w, h) < 9:
        return
    color.line([(x, y + b), (x + b, y), (x + w, y)],
               fill=iron(value + 11, patina), width=1)
    typ = r.random()
    if typ < .28 and min(w, h) > 19:
        # Slat ends and fin shadows are asymmetric as on a pressed grille.
        gx, gy = x + r.randint(3, 7), y + r.randint(4, 8)
        gw, gh = max(7, w // 2), max(6, h - 15)
        color.rectangle((gx, gy, gx + gw, gy + gh), fill=iron(value - 24, patina))
        relief.rectangle((gx, gy, gx + gw, gy + gh), fill=(184, 81, 120))
        for v in range(gy + 1, gy + gh, r.choice([3, 4, 5])):
            line_pair([(gx + 1, v), (gx + gw - 1, v)], value + 4)
    elif typ < .48 and min(w, h) > 22:
        # Recessed angular inspection covers.
        margin = r.randint(4, 7)
        hatch = polygon(x + margin, y + margin, w - margin * 2, h - margin * 2, 3)
        color.polygon(hatch, iron(value - 6, patina))
        color.line(hatch + [hatch[0]], fill=iron(value - 22, patina))
        relief.line(hatch + [hatch[0]], fill=(157, 93, 133))
        for px, py in hatch[::2]:
            color.point((px + 1, py + 1), fill=iron(value + 27, patina))
    elif typ < .64:
        for i in range(r.randint(1, 4)):
            py = int(y + h * .25 + i * 4)
            if py + 2 < y + h:
                line_pair([(x + 2, py), (x + w * .42, py),
                           (x + w * .42 + 3, py + 3), (x + w - 2, py + 3)], value + 7)
    elif typ < .81 and w > 24 and h > 19:
        # Small cylindrical vents, paired in a service pit.
        radius = r.randint(3, min(9, h // 4, w // 5))
        for k in range(min(w // (radius * 3), 3)):
            px, py = x + 3 + k * radius * 3, y + 4
            rect = (px, py, px + 2 * radius, py + 2 * radius)
            color.ellipse(rect, fill=iron(value - 25, patina), outline=iron(value + 9, patina))
            relief.ellipse(rect, fill=(158, 83, 130), outline=(94, 149, 224))
    if lightward and h > 14 and w > 12 and r.random() < .69:
        choose = r.random()
        hue = ((253, 180, 105) if choose < .67 else
               (193, 220, 232) if choose < .96 else (252, 103, 51))
        pitch = r.choice([4, 5, 6])
        rows = r.choice([1, 1, 1, 2, 3])
        for j in range(rows):
            windows(x + 3, y + h - 4 - j * 4, (w - 7) // pitch, pitch, hue)


for x0, x1 in segments(0, SIZE, 145, 328):
    for y0, y1 in segments(0, SIZE, 119, 270):
        metal = r.choice([101, 112, 119, 129, 137])
        patina = r.uniform(-1.2, 1.6)
        live = r.random() < .47
        for a, b in segments(x0 + 3, x1 - 4, 24, 93):
            for c, d in segments(y0 + 3, y1 - 4, 13, 64):
                make_bay(a + 1, c + 1, b - a - 2, d - c - 2, live, metal, patina)
        # Multiple conduits on district perimeters in insulated channels.
        if r.random() < .8:
            line_pair([(x0 + 4, y0 + 1), (x1 - 5, y0 + 1)], r.randint(98, 145))
        if live and r.random() < .68:
            for py in range(y0 + 9, y1 - 7, 17):
                if r.random() < .59:
                    glow.line((x1 - 3, py, x1 - 3, py + r.randint(2, 9)),
                              fill=(189, 143, 99), width=2)


def mottling(base):
    rng = np.random.default_rng(2904)
    dst = np.asarray(base, dtype=np.float32).copy()
    for count, amount in [(7, 3.1), (31, 2.5), (180, 2.2)]:
        sample = rng.normal(126, 33, (count, count)).clip(1, 254).astype("uint8")
        # Modular endpoints avoid a stain seam at the tile boundaries.
        sample = np.pad(sample, ((0, 1), (0, 1)), mode="wrap")
        noise = Image.fromarray(sample).resize((SIZE + SIZE // count, SIZE + SIZE // count),
                                                Image.Resampling.BICUBIC)
        dst += ((np.asarray(noise)[:SIZE, :SIZE, None].astype(np.float32) - 126) / 33) * amount
    dst += rng.normal(0, 1.15, (SIZE, SIZE, 1))
    return Image.fromarray(np.clip(dst, 0, 255).astype(np.uint8))


def urban_glazing():
    img=lights.copy()
    draw=ImageDraw.Draw(img)
    pal=[(247,167,85),(246,184,117),(230,214,158),(193,213,224)]
    for ward in range(71):
        cx,cy=r.randint(12,SIZE-12),r.randint(12,SIZE-12)
        width,height=r.randint(18,210),r.randint(19,176)
        hue=r.choice(pal)
        for k in range(r.randint(2,9)):
            py=cy+r.randint(-height//2,height//2)
            px=cx-width//2+r.randint(0,9)
            for ix in range(px,px+r.randint(12,width),r.choice([4,5,7,9])):
                if r.random()<.68:
                    brightness=r.uniform(.28,.98)
                    rgb=tuple(int(c*brightness) for c in hue)
                    draw.rectangle((ix,py,ix+r.randint(1,4),py+r.randint(1,2)),fill=rgb)
    return img


if __name__ == "__main__":
    TARGET.mkdir(parents=True, exist_ok=True)
    mottling(albedo).save(TARGET / "Empire_cast_steel.jpg", quality=94, subsampling=0)
    packed.save(TARGET / "Empire_cast_relief.png", optimize=True)
    lights.save(TARGET / "Empire_night_glazing.png", optimize=True)
    urban_glazing().save(TARGET / "Empire_metropolis_glazing.png",optimize=True)
