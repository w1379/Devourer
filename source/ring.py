"""Steel geography, pressure armor and inner-wall cities of the Devourer.

One Blender unit is 1,000 km. U is measured along the major circle, S along the
pressure shell's cross section. These coordinates keep a continuous cast atlas
and allow editing each individual district as a linked island in the mesh.
"""
import bisect
import math
import random
from array import array
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


TAU = math.tau
ORBIT = 20.0 * TAU
PROFILE = (
    (24.80, -1.38), (24.87, -.98), (24.72, -.76), (24.72, .78),
    (24.88, 1.06), (24.79, 1.74), (24.18, 2.54), (23.13, 3.25),
    (21.68, 3.83), (19.80, 3.93), (18.04, 3.70), (16.53, 3.16),
    (15.48, 2.57), (15.08, 2.01), (15.08, -2.01), (15.50, -2.57),
    (16.58, -3.11), (18.04, -3.61), (20.06, -3.82), (21.96, -3.69),
    (23.59, -3.08), (24.40, -2.31),
)
STATION = [0.0]
NORMALS = []
for i, (rad, z) in enumerate(PROFILE):
    r2, z2 = PROFILE[(i + 1) % len(PROFILE)]
    length = math.hypot(r2 - rad, z2 - z)
    STATION.append(STATION[-1] + length)
    NORMALS.append(((z2 - z) / length, (rad - r2) / length))
PERIMETER = STATION[-1]
# build() populates this from the actually exposed rotary process chambers.
# Each item contains the world position, outward unit normal and mouth radius.
FORGE_OUTLETS = []
_candidate_outlets = []
_protected_circles = []


def section(s):
    s %= PERIMETER
    i = bisect.bisect_right(STATION, s) - 1
    t = (s - STATION[i]) / (STATION[i + 1] - STATION[i])
    a, b = PROFILE[i], PROFILE[(i + 1) % len(PROFILE)]
    # Averaged miter normal at vertices makes hard-offset panels meet at corners.
    def miter(k):
        n, p = NORMALS[k % len(PROFILE)], NORMALS[(k - 1) % len(PROFILE)]
        fac = 1 / (1 + n[0] * p[0] + n[1] * p[1])
        return ((n[0] + p[0]) * fac, (n[1] + p[1]) * fac)
    na, nb = miter(i), miter(i + 1)
    return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]),
            na[0] + t * (nb[0] - na[0]), na[1] + t * (nb[1] - na[1]))


def world_frame(u, s, h):
    r,z,nr,nz=section(s)
    c,sine=math.cos(u/20),math.sin(u/20)
    return Vector(((r+h*nr)*c,(r+h*nr)*sine,z+h*nz)),Vector((nr*c,nr*sine,nz)).normalized()


class ShellMesh:
    def __init__(self, collection, name, materials):
        self.collection, self.name, self.materials = collection, name, materials
        self.co = array("f")
        self.uv = array("f")
        self.corners = array("i")
        self.mtl = array("h")

    def vertex(self, u, s, h):
        rad, z, nr, nz = section(s)
        rad += h * nr
        ang = u / 20.0
        idx = len(self.co) // 3
        self.co.extend((rad * math.cos(ang), rad * math.sin(ang), z + h * nz))
        # Include height in both axes, so narrow vertical cut faces carry detail.
        self.uv.extend(((u + h * .59) / 3.77, (s + h * .83) / 3.77))
        return idx

    def face(self, a, b, c, d, mat):
        self.corners.extend((a, b, c, d))
        self.mtl.append(mat)

    def strip(self, path, bottom, height, top_mat, side_mat=5, max_step=.55,
              transverse=1, closed=True):
        """Sweep a polygonal, irregular-width shell panel between two rails.

        Each path station has an arc coordinate, lower/upper cross coordinates and,
        optionally, its own height multiplier for sloping crowns.
        """
        marks = [(*p, 1.) if len(p) == 3 else p for p in path]
        samples = [marks[0]]
        for p, q in zip(marks, marks[1:]):
            n = max(1, math.ceil(abs(q[0] - p[0]) / max_step))
            for i in range(1, n + 1):
                t = i / n
                samples.append(tuple(a + t * (b - a) for a, b in zip(p, q)))
        last = None
        for i, (u, a, b, fac) in enumerate(samples):
            floor = [self.vertex(u, a, bottom), self.vertex(u, b, bottom)] if closed else []
            top = [self.vertex(u, a + (b - a) * j / transverse, bottom + height * fac)
                   for j in range(transverse + 1)]
            if last is not None:
                lf, lt = last
                for j in range(transverse):
                    self.face(lt[j], top[j], top[j + 1], lt[j + 1], top_mat)
                if closed:
                    self.face(lf[0], floor[0], top[0], lt[0], side_mat)
                    self.face(lt[-1], top[-1], floor[1], lf[1], side_mat)
            if closed and i == 0:
                self.face(floor[1], floor[0], top[0], top[-1], side_mat)
            if closed and i == len(samples) - 1:
                self.face(floor[0], floor[1], top[-1], top[0], side_mat)
            last = (floor, top)

    def rect(self, u, length, s, width, bottom, height, mat, side=5):
        self.strip([(u, s, s + width), (u + length, s, s + width)],
                   bottom, height, mat, side)

    def finish(self):
        if not self.mtl:
            return
        mesh = bpy.data.meshes.new(self.name)
        n = len(self.mtl)
        mesh.vertices.add(len(self.co) // 3)
        mesh.vertices.foreach_set("co", self.co)
        mesh.loops.add(n * 4)
        mesh.loops.foreach_set("vertex_index", self.corners)
        mesh.polygons.add(n)
        mesh.polygons.foreach_set("loop_start", np.arange(0, n * 4, 4, dtype=np.int32))
        for mat in self.materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", np.asarray(self.mtl, dtype=np.int32))
        mesh.polygons.foreach_set("use_smooth", np.zeros(n, dtype=bool))
        uv = mesh.uv_layers.new(name="Cast-plate continuous coordinates", do_init=False)
        coords = np.frombuffer(self.uv, dtype=np.float32).reshape(-1, 2)
        uv.uv.foreach_set("vector", coords[np.asarray(self.corners)].ravel())
        mesh.update(calc_edges=True)
        ob = bpy.data.objects.new(self.name, mesh)
        self.collection.objects.link(ob)
        return ob


def collection(name, parent):
    out = bpy.data.collections.new(name)
    parent.children.link(out)
    return out


def materials():
    base = Path(__file__).resolve().parent.parent / "textures" / "ironwork"
    def img(name, noncolor=False):
        im = bpy.data.images.load(str(base / name), check_existing=True)
        if noncolor:
            im.colorspace_settings.name = "Non-Color"
        if im.packed_file is None:
            im.pack()
        return im
    color = img("Empire_cast_steel.jpg")
    surface = img("Empire_cast_relief.png", True)
    lit = img("Empire_night_glazing.png")
    mats = []
    defs = [
        ("01 • Carbonized armor", (.53, .59, .62), .61, .18),
        ("02 • Mill steel", (.95, 1.00, 1.02), .67, .27),
        ("03 • Forged titanium", (1.30, 1.25, 1.16), .72, .22),
        ("04 • Silicate shielding", (1.59, 1.55, 1.38), .48, .32),
        ("05 • Ancient oxide", (.90, .59, .43), .51, .22),
        ("06 • Service trench / cast basalt", (.32, .36, .40), .49, .10),
        ("07 • Inhabited strata", (.72, .83, .87), .52, 4.20),
        ("08 • Inside of a pressure flange", (.64, .61, .54), .66, .65),
    ]
    for name, tint, metallic, light in defs:
        m = bpy.data.materials.new("Empire | " + name)
        m.use_nodes = True
        m.diffuse_color = (*[min(1., c * .21) for c in tint], 1)
        n, link = m.node_tree.nodes, m.node_tree.links.new
        bs = next(node for node in n if node.type == "BSDF_PRINCIPLED")
        bs.location = (530, 130)
        bs.inputs["Metallic"].default_value = metallic
        bs.inputs["Emission Strength"].default_value = light
        next(node for node in n if node.type == "OUTPUT_MATERIAL").location = (835, 130)
        tex = n.new("ShaderNodeTexImage"); tex.image = color; tex.location = (-700, 430)
        mix = n.new("ShaderNodeVectorMath"); mix.operation = "MULTIPLY"; mix.location = (-450, 410)
        mix.inputs[1].default_value = tint
        link(tex.outputs["Color"], mix.inputs[0])
        geom = n.new("ShaderNodeNewGeometry"); geom.location = (-700, 10)
        noise = n.new("ShaderNodeTexNoise"); noise.location = (-460, 70)
        noise.inputs["Scale"].default_value = .64
        noise.inputs["Detail"].default_value = 3
        link(geom.outputs["Position"], noise.inputs["Vector"])
        scale = n.new("ShaderNodeMath"); scale.operation = "MULTIPLY_ADD"; scale.location = (-200, 190)
        scale.inputs[1].default_value = .88; scale.inputs[2].default_value = .59
        link(noise.outputs["Fac"], scale.inputs[0])
        roughcast = n.new("ShaderNodeVectorMath"); roughcast.operation = "SCALE"; roughcast.location = (100, 380)
        link(mix.outputs["Vector"], roughcast.inputs[0]); link(scale.outputs[0], roughcast.inputs["Scale"])
        link(roughcast.outputs["Vector"], bs.inputs["Base Color"])
        packed = n.new("ShaderNodeTexImage"); packed.image = surface; packed.location = (-700, -230)
        sep = n.new("ShaderNodeSeparateColor"); sep.location = (-430, -210)
        link(packed.outputs["Color"], sep.inputs["Color"]); link(sep.outputs["Red"], bs.inputs["Roughness"])
        bump = n.new("ShaderNodeBump"); bump.location = (120, -90)
        bump.inputs["Distance"].default_value = .003; bump.inputs["Strength"].default_value = .32
        link(sep.outputs["Green"], bump.inputs["Height"]); link(bump.outputs["Normal"], bs.inputs["Normal"])
        windows = n.new("ShaderNodeTexImage"); windows.image = lit; windows.location = (-160, -450)
        link(windows.outputs["Color"], bs.inputs["Emission Color"])
        mats.append(m)
    for name, colorval, power in [
            ("Hearth glass", (1., .46, .18), 2.8), ("Limestone work lamps", (.79, .88, 1.), 2.1),
            ("Aft annular emitter / standby", (.052, .32, 1.), 1.85),
            ("Refractory copper / insulated furnace", (1., .145, .041), 1.35)]:
        m = bpy.data.materials.new("Empire | " + name); m.use_nodes = True
        bs = next(node for node in m.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value = (*colorval, 1)
        bs.inputs["Emission Color"].default_value = (*colorval, 1)
        bs.inputs["Emission Strength"].default_value = power
        m.diffuse_color = (*colorval, 1); mats.append(m)
    urban = mats[6].copy()
    urban.name = "Empire | Metropolitan windows and avenues"
    window_node = next(n for n in urban.node_tree.nodes if n.type == "TEX_IMAGE" and n.image == lit)
    window_node.image = img("Empire_metropolis_glazing.png")
    next(n for n in urban.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 6.2
    mats.append(urban)
    return mats


def interval(start, end, lo, hi, rng):
    while start < end - .001:
        length = rng.uniform(lo, hi)
        if start + length > end - lo * .55:
            length = end - start
        yield start, length
        start += length


# Axial slipways were cut through several older steel provinces. Their different
# lengths and skew angles interrupt the pressure shell's circumferential growth.
SLIPWAYS = [(5.8, -.19, .49), (21.7, .32, .71), (47.8, -.27, .58),
            (66.4, .19, .39), (87.2, -.35, .66), (110.6, .25, .50)]
HARBORS = [(11.1, 8.1, 4.6, 1.95), (37.6, 6.25, 7.8, 2.16),
           (71.7, 10.8, 4.4, 1.82), (96.8, 8.5, 7.8, 2.95),
           (118.4, 6.5, 3.8, 1.65)]


def slip_position(x, slope, s):
    delta = s - 8.2
    return x + slope * delta + .28 * max(0, min(1., (s - 7.1) / .5))


def cut_armor(a, b, s):
    if not (STATION[5] < s < STATION[12]):
        return [(a, b)]
    segments = [(a, b)]
    bounds = []
    for x, slope, width in SLIPWAYS:
        p = slip_position(x, slope, s)
        bounds.append((p - width / 2 - .07, p + width / 2 + .07))
    for x, y, ln, width in HARBORS:
        fy = abs(s-y)/(width*.5)
        if fy < 1.08:
            taper = max(0.,fy-.6)*.45
            bounds.append((x-ln*(.46-taper), x+ln*(.46-taper)))
    for low, high in bounds:
        cut = []
        for start, end in segments:
            if end <= low or start >= high:
                cut.append((start, end))
            else:
                if low - start > .23: cut.append((start, low))
                if end - high > .23: cut.append((high, end))
        segments = cut
    return segments


def pressure_hull(group, mats):
    mesh = ShellMesh(group, "00 | Keel • continuous pressure vessel", mats)
    for i in range(len(PROFILE)):
        lo, hi = STATION[i:i + 2]
        mat = 6 if i == 13 else (5 if i in (1, 2, 3) else 0)
        mesh.strip([(0, lo, hi), (ORBIT, lo, hi)], -.015, .015, mat, closed=False, max_step=.17)
    ob = mesh.finish()
    ob["Reference scale"] = "1 Blender unit = 1000 km"
    ob["Nominal diameters (km)"] = "50,000 outer / 30,000 inner"


def crown_plates(group, mats, rng):
    for k, (first, last) in enumerate(((4, 13), (14, len(PROFILE)), (0, 1))):
        mesh = ShellMesh(group, ("11 | Northern armor provinces", "12 | Southern armor provinces",
                                 "13 | Equatorial sill")[k], mats)
        for i in range(first, last):
            start, end = STATION[i], STATION[i + 1]
            width = end - start
            # Stagger courses around a structural seam. Broad armor provinces alternate
            # with narrow, long circumferential collector terraces.
            cuts = [0, 1] if width < 1.4 else [0, rng.uniform(.25, .61), 1]
            offset = rng.uniform(-1.8, 0.)
            for c1, c2 in zip(cuts, cuts[1:]):
                s, w = start + c1 * width + .024, (c2 - c1) * width - .049
                courses = [(a, b - a) for x, ln in interval(offset, ORBIT + offset, 1.7, 6.3, rng)
                           for a, b in cut_armor(x, x + ln, s + w / 2)]
                for x, length in courses:
                    gap = rng.uniform(.015, .095)
                    a, b = x + gap, x + length - gap
                    notch = min(w * .32, rng.uniform(.07, .25))
                    lead, trail = min(.39, (b-a) * .19), min(.51, (b-a) * .26)
                    base, h = -.005, rng.uniform(.035, .125)
                    mat = rng.choices([0, 1, 2, 3, 4, 7], [5, 54, 23, 4, 2, 12])[0]
                    mesh.strip([(a, s + notch, s + w - .03), (a + lead, s, s + w),
                                (b - trail, s, s + w), (b, s + .03, s + w - notch)],
                               base, h, mat, 5)
                    if w > .41 and length > 1.7 and rng.random() < .60:
                        # Shallow stepped armor cap with non-congruent, cut-off ends.
                        ins = rng.uniform(.035, .14); long = (b - a) * rng.uniform(.36, .88)
                        x2 = a + rng.uniform(.14, max(.16, b - a - long))
                        yy = s + ins
                        if w - 2 * ins > .13:
                            mesh.strip([(x2, yy + .06, s + w - ins), (x2 + .13, yy, s + w - ins),
                                        (x2 + long - .1, yy, s + w - ins),
                                        (x2 + long, yy, s + w - ins - .05)], h, rng.uniform(.015, .068),
                                       rng.choice([mat, mat, 1, 2]), 0)
        mesh.finish()


def equator(group, mats, rng):
    ribs = ShellMesh(group, "21 | Equatorial canyon • rib frames and galleries", mats)
    lo, hi = STATION[2], STATION[3]
    for s, w, h in [(lo - .10, .14, .10), (lo + .055, .047, .065), (lo + .17, .075, .04),
                    (hi - .22, .056, .07), (hi - .10, .16, .11)]:
        ribs.strip([(0, s, s + w), (ORBIT, s, s + w)], 0, h, 2, 0, max_step=.20)
    for u, length in interval(0, ORBIT, .89, 2.31, rng):
        lean = rng.choice([-.34, -.22, .28, .28])
        girderwidth = rng.uniform(.095, .18)
        # Cross-beams are diagonal across the recessed belt, with bolted steel shoes.
        u0 = u + max(.1, -lean + .06)
        ribs.strip([(u0, lo + .10, lo + .11), (u0 + girderwidth, lo + .10, lo + .11)],
                   .0, .08, 1)
        def diagonal(v, ds, du, sign):
            a, b = sorted([v, v + du])
            if sign > 0:
                mark = [(a, lo + ds, lo + ds + .16), (b, hi - ds - .16, hi - ds)]
            else:
                mark = [(a, hi - ds - .16, hi - ds), (b, lo + ds, lo + ds + .16)]
            ribs.strip(mark, -.005, .15, 2, 0)
        diagonal(u0, .055, max(.28, abs(lean)), 1 if lean > 0 else -1)
        panel_len = length * .45
        ribs.rect(u + length * .37, panel_len, lo + .28, (hi - lo) * .47, .003, .035, 6)
        if length > 1.3:
            n = rng.randint(5, 12)
            for i in range(n):
                x = u + length * .34 + panel_len * i / n
                ribs.rect(x, panel_len * .34 / n, lo + .34, (hi - lo) * .38, .04, .05, 0)
        if rng.random() < .4:
            ribs.rect(u + .18, length * .27, lo + .22, .024, .02, .022, 8)
    ribs.finish()


def massif(group, mats, rng, flip=False):
    """Long stepped metal massifs with offset ridgelines and inhabited cliff bands."""
    smin, smax = (STATION[15], STATION[21]) if flip else (STATION[6], STATION[12])
    mesh = ShellMesh(group, ("32 | Southern" if flip else "31 | Northern") + " steel ranges and scarps", mats)
    for u, length in interval(-.5, ORBIT - .5, 2.8, 7.7, rng):
        length *= rng.uniform(.59, .95)
        mid = rng.uniform(smin + .85, smax - .75)
        span = rng.uniform(.56, 1.5)
        tilt = rng.uniform(-.8, .8)
        phase = rng.random() * TAU
        total = rng.choices([2, 3, 4, 5], [1, 5, 5, 1])[0]
        crown = rng.uniform(.09, .16)
        last = .075
        mat = rng.choice([0, 1, 1, 2, 2, 7, 7])
        for tier in range(total):
            p, q = tier / total, (tier + 1) / total
            first = u + p * length * .34
            length2 = length * (1 - p * .52)
            width = span * (1. - p * .73)
            spine = mid + p * rng.uniform(-.18, .18)
            marks = []
            for f, w in [(0, .20), (.11, .68), (.32, 1), (.63, .78), (.84, .83), (1, .22)]:
                y = spine + tilt * (f - .5) + .12 * math.sin(phase + 5 * f)
                marks.append((first + f * length2, y - width * w / 2, y + width * w / 2,
                              .60 + .4 * math.sin(math.pi * f)))
            h = crown * (1.15 - q * .35)
            mesh.strip(marks, last - .045, h + .045, rng.choice([mat, mat, 1, 2, 7]),
                       6 if tier == 1 else 0, transverse=2 if width > 1 else 1)
            last += h * .86
        # Trackways and thermal galleries parallel to, but displaced from, the ridge.
        if length > 2.:
            for track in range(rng.randint(2, 5)):
                a = u + rng.uniform(0, length * .36)
                end = a + length * rng.uniform(.30, .70)
                lower = mid + span * .60 + .043 * track
                mesh.strip([(a, lower - tilt * .34, lower - tilt * .34 + .022),
                            (end, lower + tilt * .35, lower + tilt * .35 + .022)],
                           .073, .058, rng.choice([1, 2, 2, 7]), 0)
    mesh.finish()


def boroughs(group, mats, rng):
    top, floor = STATION[13], STATION[14]
    for tile in range(4):
        mesh = ShellMesh(group, f"4{tile + 1} | Cylindrical city • quarter {tile + 1}", mats)
        for u, length in interval(tile * ORBIT / 4, (tile + 1) * ORBIT / 4, .82, 2.55, rng):
            phase = rng.random()
            for s, width in interval(top + .018, floor - .018, .27, .92, rng):
                a, b, lo, hi = u + .019, u + length - .032, s + .016, s + width - .022
                h = rng.uniform(.022, .087)
                mesh.strip([(a, lo + .04, hi), (a + length * .11, lo, hi),
                            (b - length * .09, lo, hi), (b, lo, hi - .06)],
                           -.012, h, rng.choice([6, 6, 0, 7, 1]), 5)
                block_height = rng.uniform(.026, .13) * (1 + phase * .4)
                for x, wide in interval(a + .02, b - .025, .13, .47, rng):
                    if wide < .12:
                        continue
                    lower = lo + width * rng.uniform(.04, .25)
                    upper = hi - width * rng.uniform(.08, .34)
                    roof = block_height * rng.uniform(.45, 1.2)
                    if upper - lower < .06:
                        continue
                    mesh.rect(x, wide - .024, lower, upper - lower, h - .008, roof,
                              rng.choices([0, 1, 2, 3, 6, 7], [8, 15, 7, 3, 44, 23])[0], 6)
                    if wide > .22 and rng.random() < .46:
                        mesh.rect(x + wide * .12, wide * .67, lower + .014,
                                  (upper - lower) * .37, h + roof - .009, roof * .36, 1, 6)
                if rng.random() < .65:
                    for j in range(rng.randint(1, 4)):
                        x = a + length * (.04 + .2 * j)
                        mesh.rect(x, length * rng.uniform(.025, .13), hi - .025, .014,
                                  h - .012, .020, rng.choice([8, 8, 9]), 6)
        mesh.finish()


def infrastructure(group, mats, rng):
    shop = ShellMesh(group, "51 | Foundry combs and axial process plants", mats)
    cities = ShellMesh(group, "52 | Continental city lights and heat exchangers", mats)
    for side in [1, -1]:
        lo, hi = (STATION[5], STATION[12]) if side == 1 else (STATION[15], STATION[21])
        for u, length in interval(-.30, ORBIT - .30, 1.35, 4.5, rng):
            s = rng.uniform(lo + .40, hi - .55)
            a, b = u + .10, u + length * rng.uniform(.39, .85)
            if rng.random() < .70:
                height = rng.uniform(.15, .26)
                width = rng.uniform(.31, .76)
                mat = rng.choice([0, 2, 7])
                # Machinery beds follow the curvature of the deck. The fin banks
                # across them cast long, anisotropic shadows under a raking sun.
                shop.strip([(a, s + .06, s + width), (a + .12, s, s + width),
                            (b - .11, s, s + width), (b, s, s + width - .07)],
                           .025, height, 5, mat)
                count = rng.randint(6, 20)
                pitch = (b - a - .21) / count
                for j in range(count):
                    x = a + .10 + j * pitch
                    z = rng.choice([.07, .08, .09])
                    shop.strip([(x, s + .05, s + width - .08),
                                (x + pitch * .43, s + .08, s + width - .05)],
                               height + .02, z, mat, 0)
                if rng.random() < .22:
                    shop.rect(a + .12, (b - a) * .68, s + .052, .025,
                              height + .024, .012, 11, 0)
            # An illuminated network has many short street rows clustered in terraces
            # and routing cabinets, interspersed with long unlit sectors.
            for city in range(rng.randint(1, 4)):
                s0 = rng.uniform(lo, hi)
                u0 = rng.uniform(u, u + length)
                hue = rng.choices([8, 9, 11], [57, 37, 6])[0]
                blocks = rng.randint(4, 14)
                pitch = rng.uniform(.034, .083)
                width = rng.uniform(.012, .029)
                bottom = rng.uniform(.13, .20)
                for row in range(rng.randint(1, 4)):
                    for j in range(blocks):
                        if rng.random() < .42: continue
                        x = u0 + pitch * j
                        y = s0 + row * .048 + (.033 if j > blocks * .55 else 0)
                        cities.rect(x, pitch * rng.uniform(.35, .89), y, width, bottom, .008,
                                    hue, 7)
    shop.finish(); cities.finish()


def aft_emitters(group, mats, rng):
    aft = ShellMesh(group, "60 | Aft propulsion throat • segmented ceramic annulus", mats)
    s = STATION[10] - .17
    for offset, width, height, mat in [(-.17,.13,.092,2), (-.055,.10,.097,5),
                                        (.047,.066,.105,5), (.116,.14,.102,2)]:
        aft.rect(0, ORBIT, s + offset, width, .107, height, mat)
    for u, length in interval(0, ORBIT, .39, .98, rng):
        # Standby blue is buried between the black ceramic flanges.
        aft.rect(u + .018, length - .045, s + .029, .026, .201, .006, 10, 5)
        for n in range(rng.choice([1, 1, 2])):
            aft.rect(u + n * .13, .045, s - .13, .35, .198, .041, 0, 0)
    aft.finish()


def linework(mesh, points, radius, mat=2, count=6):
    """A continuous pipe or lattice member in the unwrapped local frame."""
    p = [Vector(pt) for pt in points]
    global_up, global_y = Vector((0, 0, 1)), Vector((0, 1, 0))
    prev = None
    for i, v in enumerate(p):
        axis = (p[min(i + 1, len(p) - 1)] - p[max(0, i - 1)]).normalized()
        reference = global_up if abs(axis.z) < .82 else global_y
        right = axis.cross(reference).normalized()
        up = axis.cross(right).normalized()
        ring = []
        for j in range(count):
            angle = TAU * j / count
            point = v + radius * (math.cos(angle) * right + math.sin(angle) * up)
            ring.append(mesh.vertex(*point))
        if prev is not None:
            for j in range(count):
                k = (j + 1) % count
                mesh.face(prev[k], ring[k], ring[j], prev[j], mat)
        prev = ring


def drum(mesh, u, s, size, levels, count=24, angle=0):
    """Stepped rotary sorting drum or pressure vessel, with an open central recess."""
    last = None
    for diameter, h, mat in levels:
        rad = diameter * size
        vertices = [mesh.vertex(u + rad * math.cos(angle + TAU * j / count),
                                s + rad * math.sin(angle + TAU * j / count), h)
                    for j in range(count)]
        if last is not None:
            for j in range(count):
                k = (j + 1) % count
                mesh.face(last[j], last[k], vertices[k], vertices[j], mat)
        last = vertices


def service_yards(group, mats, rng):
    skeletal = ShellMesh(group, "53 | Thermal conduits and drydock gantries", mats)
    rotary = ShellMesh(group, "54 | Reclamation drums, cisterns and rotary hearths", mats)
    # Longitudinal service slots also read across the broad top faces at long range.
    for i, (x0, slope, width) in enumerate(SLIPWAYS):
        s0, s1 = STATION[5] + .08, STATION[12] - .06
        for s, length in interval(s0, s1, .38, 1.33, rng):
            x = slip_position(x0, slope, s + length / 2)
            skeletal.rect(x - width / 2, width, s, length - .014, .014, .014, 5)
            # Interlocking buttress shoes narrow the canyon in uneven intervals.
            for sign in [-1, 1]:
                u = x + sign * width * .50
                lip = width * rng.uniform(.2, .40)
                skeletal.rect(min(u, u - sign * lip), lip + .08, s + .015,
                              max(.09, length * .89 - .05), .029,
                              rng.uniform(.085, .23), rng.choice([0, 1, 2, 7]), 5)
            if rng.random() < .3:
                linework(skeletal, [(x-width*.46,s+.14,.24), (x+width*.46,s+.14,.24)],
                         .019, 2)
        for n in range(3):
            pts = []
            for j in range(35):
                s = s0 + (s1 - s0) * j / 34
                pts.append((slip_position(x0, slope, s)+(n-1)*.062,s,.071))
            linework(skeletal, pts, .018 if n!=1 else .027, (7,2,0)[n])
    for side in [1,-1]:
        lo, hi = (STATION[6],STATION[12]) if side == 1 else (STATION[15], STATION[20])
        for u, length in interval(0, ORBIT, 3.4, 9., rng):
            y = rng.uniform(lo + .65, hi - .68)
            x = u + .23
            rad = rng.uniform(.27, .81)
            h = rng.uniform(.23,.38)
            # A broad octagonal footing flares into a battered, copper-lined collar.
            levels = [(1.14,.06,0),(1.14,h*.71,0),(1.03,h,2),(.90,h+.06,2),
                      (.84,h+.06,1),(.82,h-.045,7),(.73,h-.09,0),
                      (.71,h-.03,2),(.65,h-.02,7),(.62,.195,5),(.022,.195,5)]
            drum(rotary,x,y,rad,levels,rng.choice([16,20,24]),angle=rng.uniform(0,.5))
            if side > 0:
                pt, nrm = world_frame(x + rad*.07,y,.212)
                _candidate_outlets.append((pt,nrm,rad*.56))
                _protected_circles.append((x,y,rad*1.15))
            ribcount = rng.choice([8,12,16])
            for j in range(ribcount):
                a = TAU*j/ribcount
                a0=(x+rad*.88*math.cos(a),y+rad*.88*math.sin(a),h+.064)
                a1=(x+rad*1.08*math.cos(a),y+rad*1.08*math.sin(a),h-.011)
                linework(rotary,[a0,a1],rad*.032,0,4)
            if rng.random() < .55:
                # A furnace core is visible only as a few narrow refractory slots.
                for n in range(rng.randint(2,5)):
                    rotary.rect(x-rad*.26,rad*rng.uniform(.3,.63),y+(n-2)*rad*.11,
                                rad*.031,.197,.006,11,5)
            # The neighboring field contains pressure vessels of several diameters.
            for j in range(rng.choice([1,2,3,4])):
                r = rad*rng.uniform(.21,.52)
                u1=x+rad*(1.38 + j*.68); s1=y+rad*rng.uniform(-.65,.50)
                roof=h+r*rng.uniform(.42,.99)
                drum(rotary,u1,s1,r,[(1,.05,0),(1,.17,0),(.93,.18,7),
                                      (.93,roof-.08,1),(.95,roof-.072,2),
                                      (.92,roof-.051,2),(.68,roof,1),(.02,roof+.022,1)],12)
                linework(rotary,[(u1,s1-r*.9,.28),(u1,s1-r*1.5,.28),
                                 (u1+.06,s1-r*1.6,.25),(u1+.22,s1-r*1.6,.25)],.021,7)
            # A mechanically credible rail-mounted bridge crane spanning the worksite.
            if length > 5.2 and rng.random() < .80:
                cx = x + rng.uniform(.40,1.0)*length*.42
                cy = y + rng.uniform(-.3,.3)
                width = rng.uniform(.47,.91); base=.18; roof=rng.uniform(.49,.79)
                long = rng.uniform(.64,1.38)
                for sign in (-1,1):
                    v=cy+sign*width*.5
                    skeletal.rect(cx-.2,long+.49,v-.063,.126,.085,.11,0)
                    linework(skeletal,[(cx-.19,v,.20),(cx+long+.24,v,.20)],.029,2)
                    for ux in (cx,cx+long):
                        ft=(ux,v,base)
                        for dx in [-.10,.10]:
                            linework(skeletal,[(ft[0]+dx,ft[1],ft[2]),
                                             (ux,cy+sign*width*.38,roof)],.021,2)
                    p0=(cx,cy+sign*width*.38,roof);p1=(cx+long,cy+sign*width*.38,roof)
                    linework(skeletal,[p0,p1],.028,2)
                    linework(skeletal,[(p0[0],p0[1],roof+.10),(p1[0],p1[1],roof+.10)],.019,1)
                    for k in range(5):
                        xa = cx+long*k/5; xb= cx+long*(k+1)/5
                        linework(skeletal,[(xa,p0[1],roof+.10*(k%2)),
                                         (xb,p0[1],roof+.10*((k+1)%2))],.012,1)
                for ux in (cx,cx+long):
                    linework(skeletal,[(ux,cy-width*.38,roof+.08),
                                       (ux,cy+width*.38,roof+.08)],.026,2)
                skeletal.rect(cx+long*.31,long*.27,cy-width*.28,width*.56,roof-.02,.12,0,6)
    rotary.finish(); skeletal.finish()


def steel_continents(group, mats, rng):
    """Accreted, inhabited tablelands perched upon the older pressure courses."""
    plateaus = ShellMesh(group, "33 | Continental shelves, dark cliffs and steel summits", mats)
    towns = ShellMesh(group, "34 | Highland settlements • pylons, blocks and furnace routes", mats)
    # U-center, S-center, length, width, fault obliquity and escarpment height.
    forms = [(1.5,7.4,10.4,3.75,2.3,.73), (18.2,10.25,12.9,3.52,-2.05,.85),
             (30.9,6.1,6.7,2.85,1.70,.58), (43.7,10.9,12.4,3.85,.92,.64),
             (56.8,6.6,14.7,4.40,-2.68,1.02), (76.5,6.9,8.6,3.11,1.2,.66),
             (85.0,10.6,10.75,3.78,-2.54,.91), (104.6,6.3,10.95,4.47,2.21,.94),
             (115.2,10.5,8.1,2.76,-.99,.65)]
    for side in (1,-1):
        for landmark, (x,y,length,width,diagonal,h) in enumerate(forms):
            if side < 0:
                x=(x+9.1) % ORBIT; y=29-y; diagonal*= -.81; h*=.79
            # A jagged shoulder including several orthogonal coves, capped with an
            # asymmetric upper table. Different edges of each continent have their own
            # pattern of scarps, offset terraces and shadow pockets.
            A=[.39,.46,.58,.44,.51,.33,.47,.37]
            B=[.27,.42,.53,.46,.61,.47,.36,.31]
            jitter=rng.uniform(-.12,.12)
            def tracks(shrink, move):
                out=[]
                for f,w1,w2 in zip([.0,.10,.21,.36,.59,.77,.89,1.0],A,B):
                    tip= .30 if f in (0.,1.) else 1.
                    u=x+(f-.5)*length*(1-shrink*.78)+move*length*.14
                    c=y+(f-.5)*diagonal+.19*math.sin(5.*f+landmark)+move*.26
                    out.append((u,c-(w1+jitter)*width*(1-shrink)*tip,
                                c+(w2-jitter)*width*(1-shrink)*tip))
                return out
            base=.11
            for shrink,move,tier,mat in [(0,0,.19,0),(.08,-.1,.12,7),(.21,.12,.27,1),
                                       (.29,.34,.19,2),(.41,.44,.18,1),(.51,.53,.12,2)]:
                marks = tracks(shrink,move)
                step=h*tier
                plateaus.strip(marks,base-.016,step+.016,mat,6 if tier in (.19,.27) else 5,
                               max_step=.39,transverse=7)
                base+=step
            # Sloping, vertical buttresses under the cliff lip put an alternating
            # line of black voids, silver teeth and inhabited strata on the flanks.
            marks = tracks(.14,0)
            for a,b in zip(marks[1:-2],marks[2:-1]):
                for n in range(rng.randint(2,7)):
                    t=rng.uniform(.03,.92);u=a[0]+(b[0]-a[0])*t
                    edge=a[1]+(b[1]-a[1])*t; span=rng.uniform(.16,.32)
                    plateaus.strip([(u,edge-.12,edge+.08,.49),
                                    (u+span*.31,edge-.07,edge+.10,1),
                                    (u+span,edge,edge+.15,.77)],.12,h*.44,
                                   rng.choice([0,1,2,7]),5)
            # Compact street blocks inside grouped wards, with open land between them.
            for ward in range(rng.randint(5,11)):
                f=rng.uniform(.28,.76)
                ox=x+(f-.5)*length*.62; oy=y+(f-.5)*diagonal+.12+rng.uniform(-.14,.14)*width
                for row in range(rng.randint(2,5)):
                    block_x=ox+rng.uniform(-.08,.08)
                    for col in range(rng.randint(2,6)):
                        length2=rng.uniform(.055,.24)
                        dy=rng.uniform(.04,.11); hh=rng.uniform(.028,.13)
                        towns.rect(block_x,length2,oy+row*.12,dy,base-.034,hh+.034,
                                   rng.choice([1,2,3,6,7]),6)
                        if rng.random()<.18:
                            towns.rect(block_x+.01,length2*.50,oy+row*.12+.008,
                                       .017,base+hh-.005,.013,rng.choice([8,9]),6)
                        block_x+=length2+rng.uniform(.017,.08)
            # Several world-sized urban centers have a mile after mile of rough-edged
            # laminar peaks; other continents retain low empty plains.
            if landmark in (0,1,4,6,7):
                fx=x+length*rng.uniform(-.10,.12);fy=y+rng.uniform(-.18,.28)
                count=rng.choice([2,3,4])
                for j in range(count):
                    a=fx+(.68*j);b=fy+rng.uniform(-.25,.25)
                    extent=rng.uniform(.45,1.12); width2=rng.uniform(.28,.52)
                    altitude=h*rng.uniform(.37,.93)
                    ledges=rng.choice([3,4,5,6]); z=base-.025
                    for n in range(ledges):
                        p=n/ledges
                        w=width2*(1-.70*p);ll=extent*(1-.70*p)
                        u=a+(extent-ll)*.60; s=b+(width2-w)*.32
                        pts=[(u,s+.08*w,s+w*.72),(u+.16*ll,s,s+w),
                             (u+.76*ll,s,s+w),(u+ll,s+.18*w,s+w*.70)]
                        step=altitude/ledges
                        towns.strip(pts,z,step,2 if n%3 else 0,6,max_step=.30)
                        if n in (1,3) and length>8:
                            towns.rect(u+ll*.20,ll*.32,s+.009,.014,z+step-.009,.012,8,6)
                        z+=step
                    if j==0:
                        for uu in [a+extent*.32,a+extent*.57]:
                            linework(towns,[(uu,b+.35*width2,z-.02),(uu,b+.35*width2,z+.16)],.012,2)
    plateaus.finish();towns.finish()


def basin_docks(group,mats,rng):
    docks=ShellMesh(group,"55 | Open caldera docks and transverse bridge trusses",mats)
    for x,y,ln,w in HARBORS:
        first=x-ln*.5; last=x+ln*.5
        outer=[(first,y-w*.18,y+w*.18),(first+ln*.15,y-w*.5,y+w*.5),
               (last-ln*.18,y-w*.5,y+w*.5),(last,y-w*.16,y+w*.16)]
        docks.strip(outer,.016,.034,5,5,max_step=.27,transverse=5)
        for sign in (-1,1):
            for stat in range(3):
                off=.045+stat*.077; ww=.113 if stat==0 else .062
                cross=[]
                for u,bl,bh in outer:
                    center=(bl if sign<0 else bh)+sign*off
                    cross.append((u,center-ww*.5,center+ww*.5))
                docks.strip(cross,.035, (.26,.20,.14)[stat],1 if stat==0 else 7,6)
            for n in range(int(ln*3)):
                u=first+ln*.17+(ln*.62)*(n/(int(ln*3)-1))
                s=y+sign*(w*.44)
                docks.rect(u,.085,s-.12,.24,.058,.18,2,5)
        # Clear shadowed interior, low tracks with no decking over the trench.
        for j in range(5):
            v=y+w*(j-2)*.094
            docks.rect(first+ln*.059,ln*.85,v,.043,.052,.06,7,5)
        for bridge in range(2):
            u=x+ln*(-.22 + bridge*.275)
            span=w*1.10
            z=.47+bridge*.12
            for dx in [-.18,.18]:
                for zz in [z,z+.14]:
                    linework(docks,[(u+dx,y-span*.5,zz),(u+dx,y+span*.5,zz)],.032,2)
                for n in range(10):
                    s=y-span*.5+span*n/10;e=s+span/10
                    linework(docks,[(u+dx,s,z+.14*(n%2)),(u+dx,e,z+.14*((n+1)%2))],.022,7)
                for end in [-1,1]:
                    foot=y+end*span*.5
                    docks.rect(u+dx-.07,.14,foot-.09,.18,.07,z-.06,0,6)
            for k in range(8):
                v=y-span*.50 + k*span/7
                linework(docks,[(u-.18,v,z+.07),(u+.18,v,z+.07)],.022,1)
    docks.finish()


def metropolitan_districts(group,mats,rng):
    """Six densely settled regions with feeder streets that follow the actual relief."""
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    scene=bpy.context.scene
    ground_cache={}
    def ground(u,s):
        key=(round(u,3),round(s,3))
        if key not in ground_cache:
            origin,normal=world_frame(u,s,0)
            hit,p,*other=scene.ray_cast(dg,origin+normal*3,-normal,distance=3.2)
            nr,nz=section(s)[2:]
            ground_cache[key]=max(.01,(p-origin).dot(normal)/math.hypot(nr,nz)) if hit else .02
        return ground_cache[key]
    def furnace_clear(u,s):
        return all((u-x)**2+(s-y)**2>(r+.09)**2 for x,y,r in _protected_circles)
    def lamp(mesh,x,y,angle,ln,w,mat):
        if not furnace_clear(x,y):return
        dx,dy=math.cos(angle),math.sin(angle)
        nx,ny=-dy*w*.5,dx*w*.5
        limits=[(x+nx,y+ny),(x+dx*ln+nx,y+dy*ln+ny),
                (x+dx*ln-nx,y+dy*ln-ny),(x-nx,y-ny)]
        # Very small pads touch both edges of an occasional retaining-wall step.
        z=max(ground(x,y),ground(x+dx*ln,y+dy*ln))+.013
        a,b,c,d=[mesh.vertex(u,s,z) for u,s in limits]
        mesh.face(d,c,b,a,mat)
    # Coordinates span the illuminated foredeck, terminator and two exposed inner-wall
    # faces. Long axial extent and branching feeder belts distinguish these from ports.
    wards=[(4.5,16.0,3.55,1.43,1.),(35.8,15.74,3.08,1.55,.91),
           (8.5,9.57,3.1,1.6,.78),(59.2,8.35,3.9,1.78,1.02),
           (82.1,12.65,3.07,1.77,.85),(105.6,6.43,4.02,1.75,.99)]
    for index,(cx,cy,rx,ry,size) in enumerate(wards,1):
        houses=ShellMesh(group,f"70.{index} | Urban core • towers, arcades and refinery stacks",mats)
        streets=ShellMesh(group,f"71.{index} | Branching night avenues • district lights",mats)
        theta=rng.uniform(-.25,.25)
        # Each process spine has a junction, sidings and independently occupied
        # street fronts. Curved routes change bearing at a small number of nodes.
        for branch in range(11):
            direction=1 if branch%2 else -1
            angle=theta+direction*rng.uniform(.12,.65)
            x=cx+rx*rng.uniform(-.4,.4);y=cy+ry*rng.uniform(-.45,.45)
            if branch%3==0: angle+=math.pi
            for leg in range(rng.randint(2,4)):
                ln=rng.uniform(.38,1.08)*size
                hue=rng.choices([8,9,11],[65,32,3])[0]
                i=0.
                while i<ln:
                    lit=rng.uniform(.025,.115)
                    if rng.random()<.88:
                        lamp(streets,x+math.cos(angle)*i,y+math.sin(angle)*i,angle,
                             min(lit,ln-i),rng.uniform(.013,.033),hue)
                    i+=lit+rng.uniform(.008,.047)
                x+=ln*math.cos(angle); y+=ln*math.sin(angle)
                angle+=direction*rng.choice([.32,.53,-.26])
        for site in range(295):
            # A Gaussian center is diluted by scattered compact satellite works.
            dx=max(-.97,min(.97,rng.gauss(0,.43))); dy=max(-.95,min(.95,rng.gauss(0,.41)))
            x=cx+dx*rx;y=cy+dy*ry
            if not furnace_clear(x,y): continue
            core=math.exp(-3*(dx*dx+dy*dy))
            if rng.random()<.14 and core>.45:
                h=rng.uniform(.28,.74)*size*core
                sx=rng.uniform(.10,.24)*size; sy=rng.uniform(.08,.22)*size
                tiers=rng.choice([3,4,5]);z=ground(x,y)-.046
                # Slender foundations with offset set-backs, occupied gallery bands
                # and uneven asymmetrical roof crowns.
                for j in range(tiers):
                    sc=1-.58*j/tiers
                    xx=x-sx*sc*.5+sx*.13*j/tiers
                    yy=y-sy*sc*.5
                    part=h/tiers
                    houses.strip([(xx,yy+.012,yy+sy*sc*.79),(xx+sx*sc*.18,yy,yy+sy*sc),
                                  (xx+sx*sc*.88,yy,yy+sy*sc),(xx+sx*sc,yy+.014,yy+sy*sc*.79)],
                                 z,part,1 if j%2 else 7,12)
                    if j%2 and rng.random()<.75:
                        houses.rect(xx+sx*sc*.18,sx*sc*.47,yy-.003,.009,z+part-.013,.009,
                                    rng.choice([8,8,9]),12)
                    z+=part
                if rng.random()<.34:
                    linework(houses,[(x,y,z-.008),(x,y,z+rng.uniform(.055,.24))],
                             rng.uniform(.005,.012),2)
            else:
                uwidth=rng.uniform(.075,.32)*size
                vwidth=rng.uniform(.042,.145)*size
                z=ground(x,y)
                h=rng.uniform(.034,.14)*size*(.62+.65*core)
                houses.rect(x-uwidth*.5,uwidth,y-vwidth*.5,vwidth,z-.029,h+.029,
                            rng.choice([0,1,2,7,12]),12)
                if rng.random()<.34:
                    houses.rect(x-uwidth*.34,uwidth*.65,y-vwidth*.28,vwidth*.49,z+h-.004,
                                h*.30,7,12)
                if rng.random()<.41:
                    houses.rect(x-uwidth*.40,uwidth*.38,y-vwidth*.47,vwidth*.09,
                                z+h+.002,.004,rng.choice([8,8,9]),12)
        houses.finish();streets.finish()


def build():
    """Build and return the ring collection. Does not change lights, cameras or world."""
    rng = random.Random(19790618)
    FORGE_OUTLETS.clear(); _candidate_outlets.clear(); _protected_circles.clear()
    empire = collection("EMPIRE  /  50,000 km generation ship", bpy.context.scene.collection)
    hull = collection("01  /  Pressure vessel and armor provinces", empire)
    relief = collection("02  /  Steel ranges and equatorial rift", empire)
    city = collection("03  /  Inhabited inner wall and industrial works", empire)
    engine = collection("04  /  Propulsion", empire)
    mats = materials()
    pressure_hull(hull, mats)
    crown_plates(hull, mats, rng)
    equator(relief, mats, rng)
    massif(relief, mats, rng)
    massif(relief, mats, rng, flip=True)
    boroughs(city, mats, rng)
    infrastructure(city, mats, rng)
    aft_emitters(engine, mats, rng)
    service_yards(city, mats, rng)
    steel_continents(relief, mats, rng)
    basin_docks(city, mats, rng)
    metropolitan_districts(city,mats,rng)
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    for pt,nrm,rad in _candidate_outlets:
        hit,loc,normal,face,ob,matrix = scene.ray_cast(dg,pt+nrm*2.5,-nrm,distance=2.9)
        if hit and ob.name.startswith("54 |") and (loc-pt).length < .17:
            FORGE_OUTLETS.append({"position":tuple(pt),"normal":tuple(nrm),"radius":rad})
    return empire
