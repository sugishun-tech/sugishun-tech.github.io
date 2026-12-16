"""Low-resolution optical scanner for the device inspector."""
from gui import Canvas, amber, cap, mint
from functools import lru_cache
import math
import numpy as np

@lru_cache(1)
def head():

    # Horizontal sections (level, half-width, face, rear)
    import scipy.interpolate as ip
    rows = np.array([(-1, 0, 0, 0), (-0.94, 0.4, 0.46, 0.48), (-0.73, 0.69, 0.8, 0.82),
        (-0.42, 0.8, 0.92, 0.97), (-0.12, 0.8, 0.89, 1), (0.17, 0.752, 0.88, 0.98),
        (0.4, 0.689, 0.83, 0.83), (0.66, 0.586, 0.81, 0.58), (0.85, 0.417, 0.81, 0.12),
        (0.987, 0.155, 0.761, -0.46), (1, 0, 0.639, -0.639)])
    Y, A = np.meshgrid(np.linspace(-1, 1, 103), np.linspace(-np.pi, np.pi, 153), indexing='ij')
    W, F, R = ip.PchipInterpolator(rows[:, 0], rows[:, 1:], axis=0)(Y).transpose(2, 0, 1)
    X = W * np.sin(A)
    Z = (F - R) / 2 + (F + R) / 2 * np.cos(A)

    def bump(x, y, sw, sh):
        return np.exp(-(((abs(X) - x) / sw) ** 2 + ((Y - y) / sh) ** 2))
    Z += (0.23 * bump(0, 0.29, 0.111, 0.115) + 0.136 * bump(0, 0.12, 0.103,
        0.285) + 0.06 * bump(0.095, 0.295, 0.075, 0.055) - 0.113 * bump(0.322, 0.015, 0.185,
        0.122) + 0.079 * bump(0.32, -0.126, 0.229, 0.074) + 0.048 * bump(0.438, 0.21, 0.171,
        0.139) + 0.047 * bump(0.075, 0.475, 0.178, 0.052) - 0.029 * bump(0, 0.521, 0.236,
        0.024) + 0.076 * bump(0, 0.568, 0.18, 0.04) + 0.056 * bump(0, 0.798, 0.222, 0.119)) * (np.cos(A) > 0)
    X += np.sign(X) * np.exp(-(((abs(A) - 1.52) / 0.16) ** 2 + ((Y - 0.128) / 0.218) ** 4)) * 0.121
    return (X, Y, Z)

@lru_cache(32)
def view(yaw, pitch):
    yaw = yaw * 0.025
    pitch = pitch * 0.017
    c = Canvas('#031e21', 494, 474)
    for i in range(7, 490, 40):
        c.box(i, 0, 1, 474, '#0a3939')
    for i in range(18, 473, 40):
        c.box(0, i, 494, 1, '#0a3939')
    for i in range(15):
        j = i / 14
        w = 68 + 160 * j ** 2.8
        c.line([(round(247 + u * w),
            round(328 + j * 113 + (1 - abs(u) ** 2) * 26)) for u in np.linspace(-1, 1, 40)], '#348077', 2)
    X, Y, Z = head()
    x = X * math.cos(yaw) + Z * math.sin(yaw)
    z = Z * math.cos(yaw) - X * math.sin(yaw)
    y = Y * math.cos(pitch) - z * math.sin(pitch)
    z1 = z * math.cos(pitch) + Y * math.sin(pitch)
    coords = np.stack([247 + 147 * x, 221 + 172 * y], axis=2).round().astype(int)

    # Scan-convert visible sections; conceal rear contours.
    v = np.stack([x, y, z1], axis=2)
    N = np.cross(np.gradient(v, axis=1), np.gradient(v, axis=0))
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-05)
    lum = np.clip(N @ [-0.55, -0.65, 0.48], 0, 1)
    colors = ['#%02x%02x%02x' % (5 + i * 3, 34 + i * 7, 38 + i * 5) for i in range(16)]
    tones = (lum * 15).astype(int)
    grid = coords.reshape((-1, 2)).tolist()
    for j in range(101, -1, -1):
        left = coords[j, :, 0].argmin()
        right = coords[j, :, 0].argmax()
        for k in range(left, right):
            h = j * 153 + k
            c.d.polygon([tuple(grid[q]) for q in [h, h + 1, h + 154, h + 153]], colors[tones[j, k]])
        if j % 3 == 0 and right > left:
            c.line([tuple(p) for p in grid[j * 153 + left:j * 153 + right + 1]], '#7cdabb', 1)
        for k in range((left + 3) // 4 * 4, right + 1, 4):
            h = j * 153 + k
            c.line((tuple(grid[h]), tuple(grid[h + 153])), '#449881', 1)
    for j in range(3, 101, 5):
        left = coords[j, :, 0].argmin()
        right = coords[j, :, 0].argmax()
        if right > left:
            c.line([tuple(p) for p in grid[j * 153 + left:j * 153 + right + 1]], '#5bbaa6', 1)
    for x in (19, 474):
        for y in (21, 454):
            c.line((x + (22 if x < 60 else -22), y, x, y, x, y + (22 if y < 60 else -22)), mint, 2)
    return c.im

def scope(c, x, y, t, mouse):
    gaze = 366.6 <= t < 391.3
    if gaze:
        a = round(cap((mouse[0] - 886) / 13, -34, 34))
        b = round(cap((535 - mouse[1]) / 12, -20, 20))
    else:
        a = round(math.sin(t * 0.57) * 18)
        b = round(2 * math.sin(t * 0.63))
    im = view(a, b)
    limit = round(474 * cap((t - 349.4) / 3.7))
    c.im.paste(im.crop((0, 0, 494, limit)), (x, y))
    yy = limit if limit < 474 else int(t * 0.293 % 1 * 474)
    c.box(x, y + yy, 494, 2, mint)
    c.text(x + 34, y + 39, 'VIS 07', 18, mint, 'M')
    if gaze:
        xx = cap(mouse[0] - x, 25, 470)
        yy = cap(mouse[1] - y, 25, 446)
        c.dot(x + xx, y + yy, 17, None, amber, 2)
        c.line((x + xx - 25, y + yy, x + xx + 25, y + yy), amber)
        c.line((x + xx, y + yy - 25, x + xx, y + yy + 25), amber)
