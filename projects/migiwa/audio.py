"""Sound design for the screen recording. No audio files, microphone or MIDI needed.

make_audio(path, duration, events) writes a 48 kHz stereo PCM WAV.
Time is in seconds. Events take the form (time, name). The ambience follows
the film clock. Rendering a short prefix therefore previews the same scene.
"""
from functools import lru_cache
import math
import wave

import numpy as np
from scipy import signal


RATE = 48000
TAU = 2.0 * np.pi
D = 146.83238396
ROOM_TAKE = ((.30, 'chair'), (1.65, 'key1'), (1.82, 'key2'), (2.12, 'key3'),
             (3.30, 'cup'), (4.15, 'knock'))
KEYS = ('key', 'space', 'back', 'enter')
MOUSE = ('click', 'double', 'release')
COMMANDS = ('power', 'post', 'boot', 'login', 'tick', 'open', 'close',
            'notify', 'error', 'plug', 'unplug', 'scan', 'pulse', 'play',
            'echo_play', 'shutdown', 'off', 'key1', 'key2', 'key3', 'chair',
            'cup', 'knock')


def _n(t):
    return int(round(t * RATE))


def _clock(duration):
    return np.arange(_n(duration)) / RATE


def _place(x, delay, s, gain=1.):
    p = _n(delay)
    start = max(0, -p)
    stop = min(len(s), len(x) - p)
    if stop > start:
        x[p+start:p+stop] += gain * s[start:stop]


def _fade(x, attack=.00016, release=.014):
    """Half-cosine tapers on the outer samples, in place."""
    for a, t in ((x, attack), (x[::-1], release)):
        n = min(_n(t), len(x))
        if n > 1:
            f = .5 - .5 * np.cos(np.linspace(0, np.pi, n))
            a[:n] *= f if x.ndim == 1 else f[:, None]
    return x


def _norm(s, peak=1.):
    return s * (peak / max(1e-9, np.max(np.abs(s))))


@lru_cache(maxsize=128)
def _bp(lo, hi):
    return signal.butter(2, [lo, hi], btype='bandpass', fs=RATE, output='sos')


def _band(x, lo, hi):
    return signal.sosfilt(_bp(lo, hi), x, axis=0)


def _noise(rng, t, lo, hi):
    s = _band(rng.standard_normal(len(t)), lo, hi)
    return s / max(np.std(s), 1e-8)


def _resonate(t, modes, f=1., attack=.00027):
    """Impulse response specified by (frequency, amplitude, time constant)."""
    y = np.zeros_like(t)
    for hz, gain, decay in modes:
        y += gain * np.exp(-t/decay) * np.sin((TAU*hz*f)*t)
    y *= -np.expm1(-t/attack)
    return y


def _contact(rng, modes, hz, impact, pitch=1., span=.18, dura=.003):
    t = _clock(span)
    y = _resonate(t, modes, pitch)
    y += _noise(rng, t, *hz) * impact * np.exp(-t/dura)
    return _fade(y)


@lru_cache(maxsize=2)
def _room(large):
    """Stereo reflections in the workroom or in the OS's chime synthesizer."""
    rng = np.random.default_rng(524 + int(large))
    t = _clock(1.48 if large else .29)
    diff = np.exp(-t/(.24 if large else .044))
    h = []
    for channel in range(2):
        side = _noise(rng, t, 270, 4200 if large else 6500) * diff
        side[:_n(.027 if large else .011)] = 0
        side *= (.51 if large else .19) / np.linalg.norm(side)
        for delay, gain in ((.0063, .24), (.0095, -.13), (.017, .17), (.029, .11),
                            (.041, -.08), (.058, .06), (.073, .05)):
            i = _n(delay * (3.1 if large else 1.) + rng.uniform(-.0014, .0014))
            side[i] += gain * rng.uniform(.68, 1.)
        h.append(_fade(side, .001, .02))
    return np.column_stack(h)


def _stereo(s, pan=0., wet=.32, large=False):
    h = _room(large)
    out = signal.fftconvolve(s[:, None], h, axes=0) * wet
    # Up to 0.44 ms of lateral delay.
    for ch, side in enumerate((pan, -pan)):
        _place(out[:, ch], max(0., side)*.00044, s, math.sqrt(1. - side))
    return _fade(out, .00005, .009)


def _keyboard(rng, name):
    """Bottoming out, case vibration and the spring coming back up."""
    x = np.zeros(_n(.29))
    pitch, volume, bounce, width = {
        'key':   (1., .27, .065, .0),
        'enter': (.78, .34, .088, .8),
        'space': (.67, .29, .070, 1.),
        'back':  (.93, .24, .076, .45),
    }[name]
    pitch *= rng.uniform(.91, 1.085)
    pan = rng.uniform(-.34, .13) if name == 'key' else -.12 + .25*(name != 'space')
    _place(x, 0, _contact(rng, ((2420, .23, .002), (4830, .18, .0023)),
                          (2200, 7200), .12, pitch, .032, .0009))
    strike = rng.uniform(.004, .011)
    _place(x, strike, _contact(rng, ((330, .42, .013), (509, .62, .010),
                           (970, .34, .006), (1641, .74, .004),
                           (2970, .28, .0017), (3670, .15, .006)),
                          (490, 7100), .56, pitch, .096, .0025))
    # The case modes stay put when a different key is struck.
    t = _clock(.186)
    _place(x, strike+.0004, _resonate(t, ((128, .19, .033), (214, .14, .022),
                                          (425, .17, .014))), 1. + width)
    release = bounce * rng.uniform(.68, 1.36)
    _place(x, release, _contact(rng, ((633, .48, .007), (1110, .26, .012),
                                  (2377, .51, .006), (3806, .46, .005)),
                                (850, 5950), .36, pitch, .122, .004), .67)
    if width:
        _place(x, release+.0056, _contact(rng, ((2460, .32, .008), (3210, .41, .005)),
                                      (1100, 5200), .31, pitch, .055), width)
    return _stereo(_norm(x, volume * rng.uniform(.81, 1.10)), pan)


def _mouse(rng, name):
    x = np.zeros(_n(.39 if name == 'double' else .24))
    pitch = rng.uniform(.97, 1.034)
    for start in ([0., rng.uniform(.114, .152)] if name == 'double' else [0.]):
        if name != 'release':
            _place(x, start, _contact(rng, ((563, .23, .009), (1150, .38, .008),
                                        (2280, .5, .004), (3870, .55, .0026)),
                                    (1600, 7100), .32, pitch, .091, .0014))
        t = 0 if name == 'release' else rng.uniform(.046, .078)
        _place(x, start+t, _contact(rng, ((780, .2, .011), (1660, .42, .006),
                                           (3060, .52, .0035)),
                                      (1500, 7700), .29, pitch, .095, .0018), .75)
    return _stereo(_norm(x, (.16 if name == 'release' else .239)*rng.uniform(.84, 1.06)),
                   .28, .26)


def _drive(rng):
    x = np.zeros(_n(1.5))
    for start, count, interval in ((0., 4, .039), (.33, 7, .025), (.64, 2, .061),
                                   (.92, 7, .032), (1.26, 1, .04)):
        for i in range(count):
            at = start + interval * (i + .15*rng.random())
            _place(x, at, _contact(rng, ((185, .52, .019), (411, .32, .013),
                                   (875, .28, .009), (2120, .22, .006)),
                                   (390, 3600), .24, 1.+rng.normal()*.035, .13, .004),
                   rng.uniform(.5, 1.))
    t = _clock(1.5)
    x += .04*np.sin(TAU*(120*t + .25*np.sin(t*15.)))*np.sin(t*np.pi/1.5)
    return _stereo(_norm(x, .127), -.37, .44)


def _power(rng, on):
    t = _clock(2.4 if on else .49)
    x = np.zeros_like(t)
    for d, pitch, strength in ((0, .82, .8), (.014, 1.11, 1.), (.071, .97, .54)):
        _place(x, d, _contact(rng, ((174, .4, .041), (310, .39, .018), (590, .45, .011),
                                     (1974, .51, .007), (2950, .32, .004)),
                                (400, 6500), .38, pitch), strength)
    if on:
        y = _clock(1.9)
        # Decaying inrush of the degaussing coil, then flyback electronics.
        b = np.sin(TAU*50*y) + .35*np.sin(TAU*201*y)
        b = np.tanh(2.4*b)*np.exp(-y/.23)
        b += .25*_noise(rng, y, 65, 375)*np.exp(-y/.148)
        _place(x, .089, _fade(b, .016), .62)
        w = .09*np.sin(TAU*(2600*y + 455*np.exp(-y*2.1))) * np.exp(-y/.55)
        w += .15*_noise(rng, y, 4800, 9200)*np.exp(-y/.32)
        _place(x, .197, _fade(w, .042))
    return _stereo(_norm(x, .454 if on else .215), -.26, .41)


def _heartbeat():
    x = np.zeros(_n(.67))
    t = _clock(.35)
    rng = np.random.default_rng(101)
    for d, pitch, gain in ((0., 1., 1.), (.211, 1.26, .58)):
        y = _resonate(t, ((64, 1., .055), (113, .43, .033), (172, .12, .018)),
                      pitch, .011)
        y += _noise(rng, t, 39, 161) * np.exp(-t/.074) * .27
        _place(x, d, _fade(y, .011), gain)
    return _stereo(_norm(x, .216), -.055, .22)


def _foley(name):
    rng = np.random.default_rng(1123)
    if name.startswith('key'):
        return _keyboard(np.random.default_rng(614+int(name[-1])), 'key')
    if name == 'chair':
        # Vary the stick-slip rate under load. The squeak is framed by cloth
        # movement, the chair's low groan and the wheel hitting a floor seam.
        t = _clock(1.04)
        x = .047*_noise(rng, t, 260, 2460) * np.sin(np.pi*t/1.04)**2
        x += .061*_noise(rng, t, 72, 234) * np.sin(np.pi*t/1.04)
        hz = np.interp(t, [0., .09, .19, .33, .49, .57, .78, 1.04],
                       [203, 251, 375, 313, 250, 397, 285, 194])
        phase = np.cumsum(TAU/RATE * (hz + 6*np.sin(97*t) + _noise(rng, t, 11, 110)*7))
        env = np.interp(t, [0, .025, .14, .28, .43, .46, .53, .66, .79, 1.04],
                        [0, .0, .42, .51, .06, .0, .44, .33, .0, .0])
        env *= .67+.33*np.sin(158*t+2.4*np.sin(27*t))
        x += env * (np.sin(phase) + .49*np.sin(phase*2.) + .24*np.sin(phase*3.))
        for s in (.015, .036, .21, .76, .79):
            _place(x, s, _contact(rng, ((96, .32, .027), (208, .32, .019),
                                     (404, .18, .014)), (90, 1550), .19, 1., .15, .018),
                   rng.uniform(.47, .90))
        return _stereo(_norm(_fade(x, .012, .12), .228), -.38, .69)
    if name == 'cup':
        x = np.zeros(_n(.83))
        t = _clock(.79)
        for at, amp in ((0, 1.), (.009, .72), (.041, .21)):
            ring = _resonate(t, ((1013, .34, .122), (1754, .26, .083),
                                 (2864, .21, .048), (4102, .19, .031),
                                 (6771, .07, .026)))
            _place(x, at, ring, amp)
            _place(x, at, _contact(rng, ((148, .34, .039), (235, .36, .022),
                                         (513, .25, .016)),
                                    (280, 3900), .42, 1., .17, .003), amp)
        _place(x, .141, _fade(_noise(rng, _clock(.14), 600, 2140), .023, .113), .051)
        return _stereo(_norm(_fade(x), .333), .24, .62)
    if name == 'knock':
        x = np.zeros(_n(.65))
        for at, pitch, gain in ((0, 1., 1.), (.24, .977, .86)):
            hit = _contact(rng, ((121, .82, .041), (244, .59, .031),
                                 (395, .85, .018), (584, .29, .028), (918, .32, .011)),
                           (114, 2050), .55, pitch, .36, .006)
            _place(x, at, _fade(hit, .0012), gain)
        return _stereo(_norm(x, .393), -.19, .75)
    raise ValueError(name)


def _take(speaker):
    x = np.zeros((_n(5.), 2))
    for at, cue in ROOM_TAKE:
        _place(x, at, _template(cue))
    rng = np.random.default_rng(221)
    for ch in range(2):
        x[:, ch] += .0038*_noise(rng, _clock(5.), 220, 4900)
    if speaker:
        mono = _band(np.mean(x, axis=1), 345, 3820)
        mono += .39*_band(mono, 985, 1840)
        mono = _band(np.tanh(4.*mono)*.32, 285, 4250)
        mono = np.round(512*mono)/512
        return _stereo(_fade(mono, .006, .071), -.12, .68)[:len(x)]
    return _fade(x, .015, .045)


def _tone(hz, duration, bend=1., attack=.009, decay=.32, glass=.24):
    # A small two-operator synth with a second, slightly detuned tine.
    t = _clock(duration)
    p = TAU*hz*(t + (bend-1.)*.042*(1.-np.exp(-t/.042)))
    mod = glass * np.exp(-t/.082) * np.sin(2.004*p)
    s = np.sin(p+mod) + .27*np.sin(1.0024*p-.11) + .075*np.sin(2.001*p)
    s += glass * (.27*np.sin(3.997*p)+.2*np.sin(5.03*p))*np.exp(-t/.17)
    s *= -np.expm1(-t/attack) * np.exp(-t/decay)
    return _fade(s, min(.002, attack), min(.18, duration*.43))


def _signature(reverse):
    # One identity across boot, login, alerts and shutdown. The final
    # signature folds the opening interval pattern back on itself.
    x = np.zeros((_n(4.7), 2))
    notes = [(0., 0, .64, .0), (.02, 12, .40, -.24), (.31, 19, .43, .17),
             (.49, 26, .28, -.16), (.91, 23, .37, .19), (1.26, 16, .47, -.06),
             (1.28, -5, .32, .04), (1.30, 7, .24, -.31)]
    for at, step, gain, pan in notes:
        f = D * 2**(step/12.)
        if reverse:
            at = (1.30-at)*1.32
            f *= .75
        s = _tone(f, 2.89, .985, .019 if reverse else .006, .77, .73)
        stereo = _stereo(s, pan, .48, True)
        _place(x, at, stereo, gain)
        _place(x, at+.389, stereo[:, ::-1], .103*gain)
    return _norm(_fade(x, .005, .46), .251)


def _ui(name):
    if name in ('boot', 'shutdown'):
        return _signature(name == 'shutdown')
    if name == 'post':
        t = _clock(.138)
        p = TAU*987.8*t
        y = np.sin(p)+.17*np.sin(3*p)+.052*np.sin(5*p)
        return _stereo(_norm(_fade(y, .002, .008), .119), -.19, .28)
    if name == 'scan':
        x = np.zeros((_n(4.), 2))
        for i in range(12):
            g = (1., .39, .39, .43)[i % 4]
            n = (12, 24, 19, 26)[i % 4] + (0, 5, -2)[i//4]
            y = _tone(D*2**(n/12.), .54, 1.18, .009, .11, .13)
            _place(x, .302*i, _stereo(y, .45*math.sin(i*.76), .42, True), g)
        return _norm(_fade(x, .002, .24), .159)
    notes, peak, decay, bend = {
        'login':  ((7, 16, 19, 26), .172, .36, .94),
        'open':   ((16, 19), .113, .046, .78),
        'close':  ((19, 12), .097, .052, 1.14),
        'tick':   ((22,), .081, .017, 1.06),
        'notify': ((24, 31, 26), .151, .213, .977),
        'error':  ((9, 4, 3), .23, .137, 1.12),
        'plug':   ((12, 19, 24), .154, .103, .88),
        'unplug': ((24, 19, 10), .167, .155, 1.09),
    }[name]
    interval = min(.172, decay*.82)
    dur = decay*4.6
    x = np.zeros(_n(dur + interval * len(notes)))
    for i, note in enumerate(notes):
        s = _tone(D*2**(note/12.), dur, bend, min(.007, decay*.096),
                  decay, 1.09 if name == 'error' else .31)
        _place(x, i*interval, s, 1.-i*.083)
    return _stereo(_norm(x, peak), -.064, .33, decay > .16)


@lru_cache(maxsize=48)
def _template(name):
    if name in ('key1', 'key2', 'key3', 'cup', 'chair', 'knock'):
        s = _foley(name)
    elif name in ('power', 'off'):
        s = _power(np.random.default_rng(85), name == 'power')
    elif name in ('play', 'echo_play'):
        s = _take(name == 'echo_play')
    elif name == 'pulse':
        s = _heartbeat()
    elif name in COMMANDS:
        s = _ui(name)
    else:
        raise ValueError('Unknown sound: %r' % name)
    return s.astype(np.float32)


def _air(start, n, rng):
    """Computer fan, room air, a brushed motor at 3,600 rpm and a CRT."""
    t = (start + np.arange(n)) / RATE
    x = np.zeros((n, 2))
    for k, (lo, hi, gain) in enumerate(((82, 376, .0059), (341, 1470, .0039),
                                        (1480, 5600, .00165))):
        # Generate the extra samples as warm-up for the low filters.
        s = _band(rng.standard_normal((n+4096, 3)), lo, hi)[4096:]
        s *= gain / np.std(s)
        a = .79 + .15*np.sin(.27*t+k*3) + .108*np.sin(.87*t+k)
        x += (s[:, :2]*.78 + .626*s[:, 2:3])*a[:, None]
    return x


def _motor(t):
    h = .0041*np.sin(TAU*50*t)+.0026*np.sin(TAU*100*t+.56)
    p = TAU*60*t + .51*np.sin(1.09*t) + 3.6*np.sin(.14*t)
    h += .003*np.sin(2*p) + .0023*np.sin(4*p) + .00082*np.sin(7*p)
    return h[:, None]*[1.1, .82]


def _undertone(start, n):
    """Slow interference patterns under the fan. Each partial moves in the
    stereo field independently. Hold continuity between blocks by computing
    phase on the absolute clock with a margin for the interpolation filter.
    """
    rate = 4000
    step = RATE // rate
    t = (start//step + np.arange(n//step+68) - 32) / rate
    x = np.zeros((len(t), 2))
    rise = np.interp(t, [0, 16, 33, 95, 180, 300, 373, 427, 505, 570, 589, 600],
                     [0., 0., .21, .32, .54, .48, .65, .42, .92, 1., .45, .17])
    uneasy = np.interp(t, [0., 110., 171., 372., 418., 496., 551., 600.],
                       [0., 0., .22, .45, .23, .85, 1., .49])
    # (frequency, level, slow modulation, onset in the second half)
    for i, (f, g, r, late) in enumerate((
        (D/2., .024, .113, False), (D*.749, .018, .124, False),
        (D, .012, .196, False), (D*1.5, .009, .099, False),
        (D*2.245, .005, .269, False), (D*3.003, .004, .165, False),
        (D*4.008, .0016, .201, False), (D*.529, .014, .139, True),
        (D*1.0042, .013, .115, True), (D*1.413, .011, .228, True),
        (D*2.008, .007, .174, True), (D*3.178, .004, .083, True),
        (D*6.02, .0023, .292, True))):
        a = .5 + .29*np.sin(t*r+i*1.81) + .205*np.sin(t*r*.467-i*.571)
        pan = .37*np.sin(t*r*.39+i*4.4)
        p = TAU*f*t + .98*np.sin(t*.293+i) + .27*np.cos(t*.62-i)
        b = rise*g*a*(uneasy if late else 1.)
        x[:, 0] += np.sin(p)*b*(1.+pan)
        x[:, 1] += np.sin(p+.49*np.sin(t*.187+i))*b*(1.-pan)
    y = signal.resample_poly(x, step, 1, axis=0)
    first = 32*step + start%step
    return y[first:first+n]


def make_audio(path, duration, events):
    """Create a deterministic mix. No file or device other than path is used."""
    count = _n(duration)
    events = sorted(((float(at), name) for at, name in events), key=lambda e: e[0])
    on = next((at for at, name in events if name == 'power'), 0.)
    off = next((at for at, name in events if name == 'off'), float('inf'))
    # Ambient noise overlaps across block edges. Use a short equal-power blend.
    hop = RATE*6
    blend = _n(.073)
    alpha = np.linspace(0, np.pi/2, blend)[:, None]
    noise = np.random.default_rng(311)
    rng = np.random.default_rng(7007)
    tail = None
    pending = []
    event_index = 0
    with wave.open(str(path), 'wb') as out:
        out.setparams((2, 2, RATE, count, 'NONE', 'PCM'))
        for start in range(0, count, hop):
            n = min(hop, count-start)
            stop = start+n
            room = _air(start, hop+blend, noise)
            if tail is not None:
                room[:blend] = room[:blend]*np.sin(alpha) + tail*np.cos(alpha)
            tail = room[hop:].copy()
            x = room[:n] + _undertone(start, n)
            t = (start + np.arange(n)) / RATE
            x += _motor(t)
            x *= (np.clip((t-on)*1.35, 0., 1.) * np.clip((off+.21-t)*5., 0., 1.))[:, None]
            while event_index < len(events) and _n(events[event_index][0]) < stop:
                at, name = events[event_index]
                event_index += 1
                if at > off:
                    continue
                if name in KEYS:
                    sound = _keyboard(rng, name)
                elif name in MOUSE:
                    sound = _mouse(rng, name)
                elif name == 'disk':
                    sound = _drive(rng)
                else:
                    sound = _template(name)
                pending.append((_n(at), sound))
            for at, s in pending:
                _place(x, (at-start)/RATE, s)
            pending = [(at, s) for at, s in pending if at+len(s) > stop]
            x *= np.minimum(np.clip((off+.68-t)*5., 0., 1.),
                            np.clip((duration-t)*65., 0., 1.))[:, None]
            # Preserve dynamics while leaving headroom for simultaneous events.
            pcm = np.rint(.90*32767*np.tanh(x*1.86)).astype('<i2')
            out.writeframesraw(pcm.tobytes())

@lru_cache(maxsize=16)
def room_waveform(width, name='play'):
    """Per-column linear peaks of the actual sound, scaled to [0, 1].

    'play' and 'echo_play' cover five seconds. 'knock' covers one second
    starting at the first tap, including the second tap at 240 ms.
    """
    if width <= 0:
        raise ValueError('width must be positive')
    y = np.max(np.abs(_template(name)), axis=1)
    if name == 'knock':
        y = np.pad(y, (0, max(0, RATE - len(y))))
    cuts = np.linspace(0, len(y), int(width) + 1, dtype=np.int64)
    peaks = _norm(np.maximum.reduceat(y, cuts[:-1]))
    peaks.setflags(write=False)
    return peaks
