"""An inland sea at night.  Deterministic 960×540, displayed at 2:1 pixel scale."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates


W, H = 960, 540
MX, MY, R = 730, 150, 66
SEA = 309


def landscape():
    rng = np.random.default_rng(625)
    y, x = np.mgrid[:H, :W].astype(np.float32)

    def noise(w, h):
        a = rng.normal(size=(int(H / h) + 5, int(W / w) + 5)).astype(np.float32)
        return map_coordinates(a, (y / h + 1, x / w + 1), order=3)

    def unit(a):
        return np.clip(a, 0., 1.)

    def blend(a, b, factor):
        return a + (b - np.asarray(a)) * unit(factor)[..., None]

    def col(*v):
        return np.asarray(v, dtype=np.float32)

    # Luminous mist below the blue-black sky.
    dist = np.hypot(x - MX, y - MY)
    haze = np.exp(-np.square((x - MX) / 425.))
    sky = blend(col(5, 19, 32), col(41, 105, 114), (y / SEA)**1.52)
    sky += (haze * (y / SEA)**2.8)[..., None] * col(66, 65, 51)
    sky += np.exp(-dist / 160)[..., None] * col(26, 69, 63)
    sky += np.exp(-np.abs(dist - R) / 20)[..., None] * col(29, 49, 32)
    sky += (.8*noise(97, 57) + .6*noise(38, 17))[..., None] * col(1, 2, 2)

    for _ in range(275):
        px, py = rng.integers(2, W-2), rng.integers(0, SEA-3)
        mag = rng.random()**3
        intensity = (19 + 133 * mag) * (1 - (py / SEA)**1.5)
        sky[py, px] += col(1., 1., .84) * intensity
        if mag > .92 and py > 1:
            sky[py-1:py+2, px] += intensity * .27
            sky[py, px-1:px+2] += intensity * .22

    # The seas on the moon are softly stepped, like plate lithography.
    maria = noise(13, 14) + .56 * noise(6, 4) + .37 * noise(2, 2)
    moon = blend(col(251, 253, 219), col(187, 228, 202),
                 .35 * np.square(dist / R) + .21 * np.maximum(0, maria + .5) + .12 * (y - MY) / R)
    sky = blend(sky, moon, R+.52-dist)

    # Thin broken strata of cloud. Long narrow gaps catch light at the edges.
    cloudmass = (noise(114, 9)*.55 + noise(42, 3.6)*.45 +
                 noise(13, 1.35)*.24 + .10*noise(4, 1.2))
    bands = sum(np.exp(-np.square((y-cy) / dy) - np.square((x-cx) / dx))
                for cx, cy, dx, dy in [(260, 120, 220, 22), (580, 195, 230, 19),
                                      (880, 173, 116, 16), (235, 167, 108, 12),
                                      (780, 245, 210, 12), (510, 223, 148, 11)])
    cover = unit((cloudmass + bands * 1.25 - 1.03)*1.85) * unit(bands*3.8)
    cloud = sky*.51 + col(3, 12, 18)
    edge = unit(cover - np.roll(cover, -1, axis=0))
    sky = blend(sky, cloud, cover*.70)
    sky += ((.25 + .64*haze)*edge)[..., None] * col(35, 51, 46)

    # Atmospheric perspective, from distant foothills to dark near headlands.
    def hill(canvas, anchors, base, color, roughness, forest=0):
        sx, sy = zip(*anchors)
        X = np.arange(W)
        curve = np.interp(X, sx, sy)
        relief = np.zeros(W)
        for width, height in [(36, 4.), (13, 2.4), (5, 1.4), (2, .77), (1, .48)]:
            grid = np.arange(0, W + width, width)
            relief += height * np.interp(X, grid, rng.normal(size=len(grid)))
        curve += roughness * relief
        if forest > 0:
            for _ in range(int(W*.43)):
                px = int(rng.integers(2, W-2))
                h = rng.random()**2 * forest
                if base-curve[px] > 5:
                    curve[px-1:px+2] -= np.array([.34, .99, .39])*h
        mask = (y >= curve) & (y <= base)
        fade = unit((base-y) / 75.)
        layer = col(*color) - fade[...,None]*col(4, 9, 10)
        canvas[mask] = layer[mask]
        return np.where(mask, base, 0)

    hill(sky, [(0, 224), (175, 249), (273, 210), (377, 265), (459, 238), (523, 277),
               (557, 260), (628, 286), (714, 325), (805, 275), (848, 284), (960, 254)],
         SEA, (64, 123, 130), 1.)
    hill(sky, [(0, 194), (115, 229), (188, 202), (262, 246), (333, 230), (421, 277),
               (472, 263), (546, 289), (586, 283), (678, 316), (748, 332),
               (840, 283), (871, 268), (908, 273), (960, 243)],
         SEA, (38, 96, 106), .94)
    hill(sky, [(0, 192), (88, 231), (182, 247), (226, 236), (300, 262),
               (334, 251), (421, 299), (455, 293), (527, 313), (770, 343),
               (861, 282), (955, 221)],
         SEA, (22, 71, 84), .85, 1.7)

    # Wind-driven capillary ripples. Their size increases with proximity.
    z = unit((y-SEA)/(H-SEA))
    py = 80*np.log1p(z*8)
    px = (x-MX) / (5+z*16)
    def water_noise(fx, fy):
        grid = rng.standard_normal((int(188*fy)+8, int(209*fx)+8)).astype(np.float32)
        return map_coordinates(grid, (py*fy+2, (px+149)*fx+2), order=3)

    slope = (water_noise(.45, .35)*.47 + water_noise(1.0, 1.2)*.65 +
             water_noise(1.8, 1.7)*.45 + water_noise(3., 2.)*.24)
    deviation = np.abs((x - MX) + slope * (48 + z*121))
    sparkle = unit((55 - deviation)/14.) * unit((slope*.34 + water_noise(.8, 1.6) - z*.76)*1.9 + .55)
    sea = blend(col(37, 100, 106), col(2, 24, 33), z**.68)
    sea += np.exp(-np.square((x-MX)/(170 + z*114)))[...,None] * col(25, 39, 35)
    sea += np.tanh(slope*1.7)[...,None]*col(9, 17, 17)
    sea += (unit(1.6 - deviation/(82+z*24))*unit(.65+water_noise(1.4, .9)*.48))[..., None]*col(31, 43, 35)
    sea = blend(sea, col(226, 245, 211), (1.-.17*z) * sparkle)
    sea += (unit(1.8*slope-1.6) * (1.-sparkle))[..., None]*col(27, 36, 34)
    sky[SEA:] = sea[SEA:]

    # A pair of promontories and their broken reflections.
    def promontory(points, base, color, roughness, forest):
        heights = hill(sky, points, base, color, roughness, forest)
        yn = (2*base - y + slope*(1+(y-base)*.28)).astype(int).clip(0, H-1)
        xn = (x + slope*(4+(y-base)*.20)).astype(int).clip(0, W-1)
        strength = ((heights[yn, xn]>0) & (y>base)) * np.exp(-np.maximum(0, y-base)/55)
        strength[base+1:base+3, heights[base]>0] = .96
        sky[:] = blend(sky, col(*color), strength * .9)

    promontory([(0, 180), (49, 217), (124, 200), (194, 253), (249, 246), (324, 293),
                (377, 306), (410, 322), (470, 335)], 323, (9, 43, 56), .9, 3)
    promontory([(769, 348), (815, 322), (856, 308), (881, 286), (915, 291),
                (960, 265)], 324, (10, 43, 54), .64, 4)
    promontory([(0, 246), (68, 280), (97, 257), (165, 291), (202, 299), (234, 323),
                (291, 344), (330, 360)], 346, (5, 28, 41), .83, 6)
    promontory([(340, 356), (404, 334), (426, 315), (457, 310), (480, 310),
                (505, 325), (549, 339)], 331, (7, 34, 41), .43, 4)

    # Across the water the only warm light is on a night boat.
    rgb = Image.fromarray(np.clip(sky, 0, 255).astype('uint8'))
    pen = ImageDraw.Draw(rgb)
    hull = (4, 24, 30)
    pen.polygon([(560, 362), (608, 362), (615, 359), (612, 365), (605, 368), (564, 368)], hull)
    pen.rectangle((571, 356, 590, 361), hull)
    pen.line((569, 355, 592, 355), hull, 2)
    pen.line((582, 357, 582, 335), hull)
    pen.line((582, 339, 604, 361), hull)
    pen.line((582, 340, 563, 361), hull)
    pen.line((577, 340, 588, 340), hull)
    for i in range(3):
        pen.rectangle((574+i*5, 357, 576+i*5, 358), (252, 202, 124))
    pen.point((582, 334), (255, 183, 117))
    for _ in range(60):
        xx, yy = rng.integers(562, 608), rng.integers(369, 384)
        pen.line((xx, yy, xx+int(rng.integers(1, 8)), yy), (9, 40, 47))
    for _ in range(14):
        xx, yy = rng.integers(573, 585), rng.integers(369, 396)
        pen.line((xx, yy, xx+int(rng.integers(1, 5)), yy), (173, 148, 98))

    # Reduce the ink near the icon column. Quantise with a faint ordered screen.
    picture = np.asarray(rgb).astype('float32')
    picture *= (.6 + .4*unit(x/380.))[...,None]
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
    dither = np.tile((bayer - 7.5)/16, (H//4, W//4))
    picture = 4*np.round(picture/4. + .72*dither[...,None])
    return Image.fromarray(np.clip(picture, 0, 255).astype('uint8')).resize((1920, 1080), Image.Resampling.NEAREST)


if __name__ == '__main__':
    landscape().save('wallpaper.png')
