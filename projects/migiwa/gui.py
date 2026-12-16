"""汀 - 1920×1080 frame buffer, window manager and hand-drawn icons."""
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
import math, os
from pathlib import Path
W, H = (1920, 1080)
ink = '#11242a'
charcoal = '#26393b'
black = '#07171c'
dark = '#08252a'
paper = '#e7e6d8'
white = '#fffcf0'
lt = '#f4f3e8'
grey = '#bbc4ba'
dim = '#53645f'
shade = '#82958b'
teal = '#0b545a'
sel = '#00575e'
mint = '#99ebc9'
cyan = '#66c6bd'
orange = '#e15a2a'
amber = '#ffb15d'
red = '#a73319'
blue = '#2848a1'

def cap(v, a=0, b=1):
    return min(b, max(a, v))

def smooth(v):
    v = cap(v)
    return v * v * (3 - 2 * v)

def mix(a, b, f):
    return round(a + (b - a) * f)

def clock(t):
    s = int(t) + 2 * 3600 + 15 * 60
    return '%02d:%02d:%02d' % (s // 3600, s // 60 % 60, s % 60)

@lru_cache(None)
def font(size, face='j'):
    path = {'j': 'opentype/noto/NotoSansCJK-Regular.ttc',
        'b': 'opentype/noto/NotoSansCJK-Bold.ttc', 's': 'opentype/noto/NotoSerifCJK-Regular.ttc',
        'm': 'truetype/dejavu/DejaVuSansMono.ttf', 'M': 'truetype/dejavu/DejaVuSansMono-Bold.ttf',
        'd': 'truetype/dejavu/DejaVuSans-Bold.ttf'}[face]
    return ImageFont.truetype(str(Path(os.getenv('MIGIWA_FONTS', '/usr/share/fonts')) / path), size, index=0)

@lru_cache(1024)
def glyph(txt, z, face):
    f = font(z, face)
    x, y, r, b = f.getbbox(txt, anchor='ls')
    im = Image.new('L', (r - x + 2, b - y + 2))
    ImageDraw.Draw(im).text((1 - x, 1 - y), txt, font=f, fill=255, anchor='ls')
    return (im, x - 1, y - 1, round(f.getlength(txt)))

class Canvas:

    def __init__(self, base=black, w=W, h=H):
        self.im = base.copy() if isinstance(base, Image.Image) else Image.new('RGB', (w, h), base)
        self.d = ImageDraw.Draw(self.im)

    def box(self, x, y, w, h, c, o=None, n=1):
        if w > 0 and h > 0:
            self.d.rectangle((x, y, x + w - 1, y + h - 1), c, o, n)

    def line(self, pts, c=ink, n=2):
        self.d.line(pts, fill=c, width=n)

    def dot(self, x, y, r, c, o=None, n=2):
        self.d.ellipse([x - r, y - r, x + r, y + r], c, o, n)

    def poly(self, p, c, o=None, n=2):
        self.d.polygon(p, fill=c, outline=o, width=n)

    def text(self, x, y, txt, z=30, c=ink, face='j', align='l'):

        # y is the optical midline
        if not txt:
            return 0
        mask, dx, dy, w = glyph(str(txt), z, face)
        x -= w // 2 if align == 'c' else w if align == 'r' else 0
        y += round(z * (0.36 if face in 'mMd' else 0.37))
        p = (round(x) + dx, round(y) + dy)
        self.im.paste(c, (*p, p[0] + mask.width, p[1] + mask.height), mask)
        return w

    def center(self, x, y, txt, z=30, c=ink, face='j'):
        return self.text(x, y, txt, z, c, face, 'c')

    def bevel(self, x, y, w, h, c=paper, down=False, n=3):
        a, b = (dim, white) if down else (white, dim)
        self.box(x, y, w, h, c)
        self.line((x, y + h - 2, x, y, x + w - 2, y), a, n)
        self.line((x, y + h - 1, x + w - 1, y + h - 1, x + w - 1, y), b, n)

    def button(self, x, y, w, s, state=False, prime=False, h=56):
        if prime:
            self.box(x - 6, y - 6, w + 12, h + 12, None, ink, 3)
        self.box(x, y, w, h, ink)
        self.bevel(x + 2, y + 2, w - 4, h - 4, teal if state else paper, state)
        self.center(x + w // 2 + int(state) * 2, y + h // 2 + int(state) * 2, s, 27, white if state else ink, 'b')

    def check(self, x, y, yes, s):
        self.bevel(x, y - 16, 34, 34, white, True)
        if yes:
            self.line((x + 6, y, x + 13, y + 9, x + 28, y - 10), sel, 5)
        self.text(x + 50, y, s, 29)

    def logo(self, x, y, u=4, c=teal, a=orange):
        for i in range(3):
            x0 = x + i * 4 * u
            self.poly([(x0, y + 10 * u), (x0 + 5 * u, y), (x0 + 8 * u, y), (x0 + 3 * u, y + 10 * u)], c)
        self.poly([(x + 12 * u, y + 10 * u), (x + 14 * u, y + 6 * u), (x + 18 * u, y + 6 * u),
            (x + 16 * u, y + 10 * u)], a)

    def window(self, x, y, w, h, title='', active=True, dialog=False):
        self.box(x + 11, y + 13, w, h, black)
        self.box(x, y, w, h, paper, black, 3)
        self.bevel(x + 5, y + 5, w - 10, h - 10, paper)
        if dialog:
            self.box(x + 12, y + 12, w - 24, h - 24, None, dim, 2)
        if not title:
            return
        bg = teal if active else grey
        fg = white if active else dim
        self.box(x + 10, y + 10, w - 20, 54, bg)
        self.bevel(x + 21, y + 20, 34, 34, paper)
        self.box(x + 26, y + 34, 24, 5, ink)
        self.bevel(x + w - 55, y + 20, 34, 34, paper)
        self.box(x + w - 49, y + 26, 21, 21, None, ink, 2)
        self.box(x + w - 49, y + 26, 21, 6, ink)
        width = glyph(title, 30, 'b')[3]
        mid = x + w // 2
        for i in range(5):
            self.box(x + 72, y + 23 + i * 7, mid - width // 2 - 20 - x - 72, 2, cyan if active else shade)
            self.box(mid + width // 2 + 20, y + 23 + i * 7, w // 2 - width // 2 - 92, 2,
                cyan if active else shade)
        self.center(mid, y + 36, title, 30, fg, 'b')
        if not dialog:
            for i in range(3):
                self.line((x + w - 27 + 7 * i, y + h - 9, x + w - 9, y + h - 27 + 7 * i), dim)

    def icon(self, x, y, typ, scale=2):
        ico = icon(typ, scale)
        self.im.paste(ico, (x - ico.width // 2, y - ico.height // 2), ico)

    def meter(self, x, y, w, h, f, c=teal, n=30):
        self.bevel(x, y, w, h, black, True)
        for i in range(n):
            self.box(x + 5 + i * (w - 10) // n, y + 5, (w - 10) // n - 3, h - 10, c if i < n * f else charcoal)

    def sep(self, x, y, w):
        self.box(x, y, w, 2, shade)
        self.box(x, y + 2, w, 2, white)

    def wait(self, x, y, w, s, f):
        self.window(x, y, w, 164, dialog=True)
        self.center(x + w // 2, y + 53, s, 30, ink, 'b')
        self.meter(x + 42, y + 92, w - 84, 32, f, cyan)

@lru_cache(None)
def icon(kind, scale=2):
    im = Image.new('RGBA', (46, 42))
    d = ImageDraw.Draw(im)

    def r(x, y, X, Y, c, o=black):
        d.rectangle((x, y, X, Y), c, o)

    def p(q, c, o=black):
        d.polygon(q, c, o)

    def l(q, c, n=1):
        d.line(q, c, width=n)

    def e(q, c, o=black):
        d.ellipse(q, c, o)
    if kind == 'drive':
        p([2, 22, 11, 6, 36, 6, 44, 22, 44, 35, 2, 35], grey)
        p([4, 22, 12, 7, 35, 7, 42, 22], paper, white)
        r(2, 22, 44, 34, grey)
        l([3, 33, 3, 23, 43, 23], white)
        r(8, 26, 31, 28, black)
        r(35, 28, 40, 31, orange)
        for j in range(4):
            l([26, 10 + j * 2, 33, 10 + j * 2], shade)
    if kind in ('folder', 'night'):
        p([3, 35, 3, 7, 17, 7, 21, 11, 40, 11, 40, 35], '#eaa251')
        r(6, 13, 38, 31, white)
        l([9, 15, 36, 15], grey)
        p([3, 36, 7, 17, 44, 17, 40, 36], '#ffd27d')
        l([5, 35, 8, 18, 43, 18], white)
        if kind == 'night':
            e((18, 20, 30, 32), teal, teal)
            e((23, 19, 32, 28), '#ffd27d', '#ffd27d')
    if kind in ('note', 'txt', 'snd'):
        p([9, 2, 29, 2, 37, 10, 37, 39, 9, 39], white)
        p([29, 2, 29, 10, 37, 10], grey)
        for j in range(4):
            l([13, 16 + 5 * j, 32, 16 + 5 * j], shade)
        if kind == 'note':
            p([13, 34, 15, 27, 35, 7, 40, 12, 20, 32], amber)
            l([17, 29, 36, 10], white)
            p([13, 34, 14, 30, 17, 33], ink)
        if kind == 'snd':
            r(4, 15, 42, 32, dark)
            l([6, 24, 40, 24], teal)
            for i, k in enumerate([2, 3, 1, 6, 3, 7, 4, 2, 3, 1, 6, 4, 2, 3, 1, 2, 1]):
                l([7 + 2 * i, 24 - k, 7 + 2 * i, 24 + k], mint)
    if kind in ('trash', 'full'):
        if kind == 'full':
            p([11, 18, 4, 7, 15, 9, 20, 1, 25, 7, 35, 3, 40, 10, 32, 21], white)
            l([15, 9, 21, 14, 23, 7, 26, 10, 34, 5], shade)
        p([8, 13, 38, 13, 34, 39, 12, 39], grey)
        for x in range(12, 36, 4):
            X = round(23 + (x - 23) * 0.74)
            l([x, 16, X, 36], dim)
            l([x + 1, 16, X + 1, 36], white)
        r(6, 11, 40, 15, paper)
        if kind == 'trash':
            r(18, 7, 28, 11, grey)
            r(6, 10, 40, 12, white)
    if kind in ('term', 'screen'):
        r(14, 31, 31, 37, shade)
        r(9, 36, 36, 39, paper)
        r(2, 3, 43, 33, grey)
        l([3, 32, 3, 4, 42, 4], white)
        r(6, 7, 39, 28, dark)
        r(35, 30, 39, 31, orange, orange)
        if kind == 'term':
            l([10, 12, 15, 17, 10, 22], mint, 2)
            r(19, 21, 27, 22, mint, mint)
        else:
            e((25, 9, 33, 17), mint)
            p([7, 26, 15, 16, 21, 22, 26, 19, 38, 26], cyan)
    if kind == 'prefs':
        r(3, 4, 42, 37, grey)
        l([4, 36, 4, 5, 41, 5], white)
        for i, j in enumerate([14, 24, 18]):
            x = 12 + i * 11
            r(x - 1, 9, x + 1, 33, dark)
            r(x - 4, j - 3, x + 4, j + 4, orange if i == 1 else paper)
            l([x - 3, j + 3, x - 3, j - 2, x + 3, j - 2], white)
    if kind in ('audio', 'mute'):
        p([4, 15, 13, 15, 25, 5, 25, 36, 13, 26, 4, 26], paper)
        r(4, 15, 13, 26, grey)
        l([14, 16, 23, 9], white, 2)
        if kind == 'mute':
            for q in [[29, 14, 41, 26], [29, 26, 41, 14]]:
                l(q, orange, 4)
        else:
            for i in range(3):
                d.arc((14 - i * 5, 13 - i * 5, 32 + i * 5, 27 + i * 5), -45, 45, teal, 2)
    if kind in ('warn', 'msg'):
        p([2, 37, 22, 2, 24, 2, 44, 37], amber)
        l([5, 35, 23, 5, 41, 35, 5, 35], white)
        r(21, 14, 25, 25, ink)
        r(21, 29, 25, 32, ink)
    if kind in ('net', 'ports'):
        r(21, 12, 24, 29, shade)
        r(8, 21, 38, 24, grey)
        for x, y in [(15, 2), (1, 25), (29, 25)]:
            r(x, y, x + 15, y + 12, paper)
            r(x + 2, y + 2, x + 13, y + 9, teal if kind == 'net' else orange)
            r(x + 3, y + 12, x + 12, y + 14, grey)
    if kind == 'proc':
        r(2, 5, 43, 36, paper)
        r(5, 8, 40, 33, dark)
        for i in range(10, 40, 6):
            l([i, 9, i, 32], teal)
        l([6, 24, 11, 24, 15, 20, 19, 29, 23, 12, 26, 26, 30, 21, 34, 24, 39, 24], mint, 2)
    if kind == 'watch':
        e((5, 3, 40, 38), grey)
        e((8, 6, 37, 35), white)
        l([23, 10, 23, 21, 32, 25], ink, 2)
        l([23, 21, 15, 28], orange, 2)
    if kind == 'human':
        e((15, 3, 30, 20), paper)
        p([17, 19, 28, 19, 29, 23, 38, 27, 41, 36, 5, 36, 8, 27, 16, 23], paper)
        r(11, 36, 34, 38, shade)
    return im.resize((46 * scale, 42 * scale), Image.Resampling.NEAREST)
