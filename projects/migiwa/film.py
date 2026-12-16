"""汀 4.1  /  夜勤  —  programs on the workstation."""
from pathlib import Path
from functools import lru_cache
import math
from PIL import Image
from scan import scope
from gui import Canvas, H, W, amber, black, blue, cap, charcoal, clock, cyan, dark, dim, grey, ink, lt, mint, mix, orange, paper, red, sel, shade, smooth, teal, white
from score import binwin, clicks, cmds, eject, memo, net, night, note, opens, player, pointer, ports, proc, props, raw, sound, term, test, typed, writer

@lru_cache(1)
def wallpaper():
    if Path('wallpaper.png').exists():
        return Image.open('wallpaper.png').convert('RGB')
    from landscape import landscape
    im = landscape()
    im.save('wallpaper.png')
    return im

def pressed(t, s):
    return 0 <= t - s < 0.22

def blink(t):
    return int(t * 2.35) % 2 == 0

def tip(c, head, msg, typ='msg'):
    c.window(1169, 78, 717, 145, dialog=True)
    c.icon(1244, 149, typ)
    c.text(1314, 124, head, 29, teal, 'b')
    c.text(1314, 172, msg, 26)

def startup(c, t):
    if t < 0.62:
        return
    if t < 1.22:
        v = round(440 * smooth((t - 0.62) / 0.6))
        c.box(150, 540 - v, 1620, v * 2 + 2, dark, mint, 2)
        return
    if t < 10.4:
        c.logo(147, 115, 7, mint, amber)
        c.text(340, 154, 'SHIOMI   /   WS-07                          ROM  2.06', 39, mint, 'M')
        c.box(149, 230, 1616, 2, teal)
        for i, (s, k,
            v) in enumerate([(2, 'SYSTEM BOARD', 'MC-32       40 MHz'),
            (2.7, 'MEMORY BANK 0', f'{int(cap((t - 2.7) / 1.8) * 128) * 128:5} KiB'),
            (4.6, 'DISPLAY', '1920 x 1080   /   RGB'), (5.2, 'SERIAL BUS', 'keyboard    mouse    desk07'),
            (6.1, 'REAL TIME CLOCK', '09.17        ' + clock(t)),
            (7, 'BOOT DEVICE', 'sd0:  /system/migiwa'), (8.3, 'READ AHEAD', '+ 00:01:10')]):
            if t < s:
                break
            yy = 303 + i * 71
            c.text(161, yy, k, 32, cyan, 'm')
            c.text(748, yy, v, 32, white, 'm')
            if t >= s + 0.46 and (i != 1 or t > 4.55):
                c.text(1589, yy, '[ OK ]', 32, mint, 'm')
        if t > 9.1:
            c.text(161, 916, 'Starting MIGIWA' + '.' * int((t - 9.1) * 4), 32, mint, 'm')
        return
    if t < 21.5:
        c.box(0, 0, W, H, dark)

        # The tide table
        for j in range(19):
            c.line([(x,
                round(766 + j * 16 + (10 + j * 1.4) * math.sin(x * 0.008 + t * 0.73 + j * 0.137) + 8 * math.sin(x * 0.019 - j * 0.39 - t))) for x in range(-4, 1930, 6)], ['#0c3439', '#104148', '#19565a', '#247271'][j // 5], 2)
        c.logo(585, 345, 14, mint, amber)
        c.text(886, 415, 'MIGIWA', 110, white, 'd')
        c.center(960, 551, '汀    オペレーティングシステム     4.1', 34, mint, 'b')
        c.meter(631, 638, 658, 25, smooth((t - 11) / 10.5), cyan, 43)
        c.center(960, 699, ['記憶域を検査中', '機器を照合中', '当直表を読み込み中', '机を準備中'][int(cap((t - 11) / 10) * 3.99)], 24, paper)
        return
    again = t >= 560
    checked = t >= (573 if again else 27.1)
    waiting = t >= (575.65 if again else 31.5)
    c.im.paste(wallpaper())
    c.window(498, 216, 924, 604, dialog=True)
    c.logo(566, 280, 8)
    c.text(752, 321, 'MIGIWA', 62, ink, 'd')
    c.text(1344, 325, '汀   4.1', 31, teal, 'b', 'r')
    c.sep(559, 402, 800)
    c.text(581, 463, '第七端末', 32, ink, 'b')
    c.text(1341, 464, ('09.18' if again else '09.17') + '    ' + clock(t - 554 if again else t),
        27, dim, 'm', 'r')
    c.text(579, 533, '利用者', 30)
    c.bevel(788, 503, 540, 65, white, True)
    if checked:
        c.box(793, 509, 530, 52, sel)
    c.text(818, 535, 'ゲスト', 32, white if checked else ink, 'b')
    c.poly([(1273, 527), (1301, 527), (1287, 543)], white if checked else ink)
    if waiting:
        c.center(960, 643, '機器を接続中', 28, teal)
        c.meter(695, 690, 530, 31, cap((t - (575.65 if again else 31.5)) / (1.62 if again else 2.4)), cyan)
    else:
        c.button(606, 661, 212, '終了')
        c.button(972, 661, 316, 'ログイン', pressed(t, 575.4 if again else 31.2), True)
    if again and t < 568:
        c.wait(589, 460, 740, '交代要員を検索中  …  第七端末', cap((t - 561) / 6.4))
    if again and 568 <= t < 572:
        tip(c, '機器を接続しました', '入力機器    /    08', 'human')

def desk(c, t):
    muted = 77.2 <= t < 117.7
    c.bevel(0, 0, W, 58)
    c.logo(21, 10, 4)
    for x, txt in [(131, 'ファイル'), (304, '編集'), (422, '表示'), (539, '特別'), (653, 'ウインドウ')]:
        c.text(x, 28, txt, 28, ink, 'b')
    activity = max((cap(1 - (t - k) * 5) for k in (52.2, 86.4, 86.64, 160.3, 161.65, 161.82,
        162.12, 163.3, 164.15, 164.39, 385, 387.4, 545.4, 545.64, 588.3, 588.54) if k <= t), default=0.0)
    c.bevel(1517, 15, 42, 29, ink, True, 2)
    c.box(1524, 22, 28, 14, orange if activity > 0.15 else teal)
    c.icon(1612, 28, 'mute' if muted else 'audio', 1)
    c.box(1660, 6, 2, 43, shade)
    c.center(1781, 29, clock(t - 554 if t >= 562 else t), 34, ink, 'M')
    for i, (x, y, k, s) in enumerate([(111, 155, 'drive', '第七端末'), (111, 314, 'night', '夜勤'),
        (111, 472, 'term', '端末'), (111, 630, 'proc', 'プロセス'), (111, 789, 'prefs', '環境設定'),
        (1804, 933, 'full' if 90 <= t < 558 else 'trash', 'ごみ箱')]):
        if any((a <= t < a + 0.48 and abs(p - x) < 25 and (abs(q - y) < 26) for a, p, q, _ in opens)):
            c.box(x - 57, y - 51, 115, 103, teal, white, 2)
        c.icon(x, y, k)
        w = len(s) * 26 + 22
        c.box(x - w // 2, y + 51, w, 39, black)
        c.center(x, y + 69, s, 25, white, 'b')
    if 90 <= t < 95.6:
        tip(c, 'ごみ箱に届きました', '机の音.aif    （5.00 秒）', 'snd')
    if 230 <= t < 237.7:
        tip(c, 'ごみ箱に届きました', 'キー入力.log    （1 件）', 'txt')
    if 554.3 <= t < 557.5:
        c.box(5, 3, 102, 52, teal)
        c.logo(21, 10, 4, mint)
        c.window(4, 56, 441, 333)
        for i, s in enumerate(['汀について…', '環境設定…', '画面をロック', '当直を交代', '電源を切る…']):
            y = 100 + 60 * i
            on = abs(pointer(t)[1] - y) < 28
            if on:
                c.box(15, y - 27, 418, 55, teal)
            c.text(46, y, s, 28, white if on else ink)
    if 557.5 <= t < 562:
        c.wait(562, 428, 796, '夜勤  /  記録を保管中', cap((t - 557.5) / 3.8))

def handover(c, t):
    again = t >= 570
    shown = t >= (583.15 if again else 43.85) and (t < 57 or again)
    c.window(*night, '夜勤', not shown)
    c.text(280, 257, '3 項目    /    第七端末', 26, dim)
    c.bevel(264, 288, 941, 360, white, True)
    for x, k, s in [(447, 'folder', '日報'), (696, 'note', '引き継ぎ'), (957, 'folder', '記録庫')]:
        c.icon(x, 367, k)
        if k == 'note' and shown:
            c.box(x - 91, 428, 182, 45, teal)
        c.center(x, 448, s, 28, white if k == 'note' and shown else ink)
    if not shown:
        return
    c.window(*note, '引き継ぎ    —    便箋')
    c.bevel(501, 401, 987, 390, '#fff6d7', True)
    for y in range(473, 790, 64):
        c.box(509, y, 970, 2, '#d6d6ba')
    c.box(562, 408, 2, 374, '#e3ab8d')
    for j in range(5):
        c.dot(533, 447 + j * 73, 8, grey, shade)
    for i, s in enumerate(memo):
        c.text(598, 440 + i * 64 + (64 if i else 0), s, 38, ink, 's')
    c.text(1421, 699, '端末室\u3000夜勤', 32, ink, 's', 'r')
    c.text(522, 826, '読み取り専用', 25, dim)
    c.text(1461, 826, ('09.17' if again else '09.16') + '   02:23:18', 25, dim, 'm', 'r')

def volume(c, t):
    c.window(*sound, '環境設定    /    音')
    c.icon(420, 350, 'mute' if t >= 77.2 else 'audio', 3)
    c.text(545, 333, '内蔵スピーカー', 35, ink, 'b')
    c.text(547, 386, '出力    /    第七端末', 26, dim)
    c.text(389, 448, '音量', 29)
    c.bevel(535, 437, 668, 18, shade, True)
    for j in range(11):
        c.box(543 + 65 * j, 470, 2, 10 if j % 5 else 17, ink)
    f = pointer(t)[0] if 70.4 <= t < 72.1 else 1026 if t < 70.4 else 665
    c.bevel(f - 16, 422, 33, 48, paper)
    c.box(f, 431, 2, 29, dim)
    c.button(402, 530, 327, '試験音を鳴らす', pressed(t, 74.2) or pressed(t, 80.3))
    c.meter(790, 541, 455, 38, cap((75.3 - t) * 1.4) * 0.75 if t > 74.45 else 0, cyan)
    c.check(414, 657, t >= 77.2, 'すべての音を消す')
    c.sep(344, 705, 957)
    c.button(1063, 726, 207, '閉じる', pressed(t, 83.4), True)

def trash(c, t):
    after = t >= 230
    c.window(*binwin, 'ごみ箱', t < (242.1 if after else 109.6))
    c.text(293, 240, ('2' if after else '1') + ' 件', 26, dim)
    for x, s in [(404, '名前'), (874, '種類'), (1194, '作成時刻')]:
        c.text(x, 241, s, 26, dim, 'b')
    c.bevel(282, 278, 1265, 288, white, True)
    for i, (k, s, r, tim) in enumerate([('snd', '机の音.aif', '音声', '02:17:40'),
        ('txt', 'キー入力.log', 'テキスト', '02:20:00')][:1 + int(after)]):
        y = 331 + i * 80
        on = i == 1 and t >= 241.67 if after else t >= 100.5
        if on:
            c.box(289, y - 38, 1250, 76, teal)
        col = white if on else ink
        c.icon(344, y, k, 1)
        c.text(400, y, s, 32, col, 'b')
        c.text(873, y, r, 29, col)
        c.text(1191, y, tim, 32, col, 'M')
        if tim > clock(t):
            c.text(1395, y, '仮', 27, amber if on else red, 'b')

@lru_cache(1)
def waveform():
    from audio import room_waveform
    return [round(80 * v ** 0.57) for v in room_waveform(525)]

def audio_player(c, t):
    c.window(*player, '机の音.aif    —    音盤', t < 137)
    pos = cap(t - 121.3, 0, 5)
    if t >= 129.1:
        pos = 3.85 + cap(t - 132.6, 0, 1.15) if t >= 132.3 else 3.85
    if t >= 160:
        pos = cap(t - 160, 0, 5)
    c.bevel(474, 431, 1096, 306, dark, True)
    if t >= 129.1:
        end = pointer(t)[0] if t < 130.4 else 1546
        c.box(1315, 515, max(0, end - 1315), 177, '#315759')
    for j in range(51):
        x = 496 + 21 * j
        if j % 10 == 0:
            c.center(x, 473, str(j // 10), 24, white, 'm')
        c.box(x, 497, 1, 196 if j % 10 == 0 else 9, teal if j % 10 == 0 else cyan)
    c.box(496, 604, 1050, 1, teal)
    for j, a in enumerate(waveform()):
        c.box(496 + 2 * j, 604 - a, 2, 1 + 2 * a, mint)
    x = 496 + int(pos * 210)
    c.box(x, 508, 3, 198, amber)
    c.poly([(x - 10, 501), (x + 10, 501), (x, 514)], amber)
    c.button(476, 790, 144, '再生', pressed(t, 114.3) or 121 <= t < 126.3 or 132.3 <= t < 133.75)
    c.button(636, 790, 137, '停止')
    c.button(789, 790, 186, '情報…', pressed(t, 136.6))
    c.text(1016, 819, '%05.2f / 05.00' % pos, 27, ink, 'M')
    c.button(1328, 790, 244, '消音を解除' if t < 117.7 else '消音', pressed(t, 117.7))
    c.text(484, 878, '消音中です。出力できません。' if 114.3 <= t < 117.7 else '48 kHz     /     stereo     /     16 bit', 25, red if 114.3 <= t < 117.7 else dim)
    if 137 <= t < 169:
        c.window(*props, '情報    /    机の音.aif')
        c.icon(922, 368, 'snd', 3)
        c.text(1025, 360, '机の音.aif', 42, ink, 'b')
        c.sep(848, 454, 840)
        for j, (k, v) in enumerate([('作成時刻', '09.17   02:17:40'),
            ('現在時刻', '09.17   ' + clock(t)), ('入力元', '/dev/desk07'),
            ('状態', '採取まで   %d 秒' % (160 - int(t)) if t < 160 else '採取中' if t < 165 else '照合完了   /   一致')]):
            y = 520 + j * 74
            c.text(872, y, k, 29, dim)
            c.text(1115, y, v, 34, red if j == 0 or (j == 3 and t < 165) else ink, 'M' if j < 3 else 'b')
        if 160 <= t < 165:
            c.meter(864, 827, 530, 29, (t - 160) / 5, cyan)
        c.button(1501, 821, 179, '閉じる', pressed(t, 168.9), True)

def shell(c, t):
    c.window(*term, '端末    /    guest@ws07')
    c.bevel(263, 216, 1392, 717, black, True)
    c.text(310, 265, 'MIGIWA 4.1    /    tty 07    /    guest', 31, cyan, 'm')
    y = 327
    for j, (tm, cmd, end) in enumerate(cmds):
        c.text(310, y, '>', 32, amber, 'M')
        w = c.text(357, y, typed(t, tm), 33, white, 'm' if j != 1 else 'j')
        if t < end:
            if blink(t) or tm < t < end - 0.3:
                c.box(362 + w, y - 16, 18, 34, mint)
            return
        lines = [['09.17   02:17:58    JST'],
            ['入力元       /dev/desk07     (ローカル)', '受け付け     02:16:30       ごみ箱',
            '実測         02:17:40       差分  0'],
            ['guest       端末 07     入力のみ', 'system      内部        操作権あり'], ['desk07   →   先読みキュー   →   ごみ箱']][j]
        for k, s in enumerate(lines):
            if t < end + 0.14 + k * 0.23:
                return
            y += 44
            c.text(359, y, s, 31, mint, 'm' if j == 0 else 'j')
        y += 60
    c.button(1155, 795, 357, '接続図を開く…', pressed(t, 206.4))
    if blink(t):
        c.box(359, y - 16, 18, 34, mint)
    c.text(310, y, '>', 32, amber, 'M')

def topology(c, t):
    c.window(*net, '接続管理    /    第七端末')
    c.bevel(277, 229, 1353, 510, dark, True)
    for y in range(249, 733, 26):
        for x in range(301, 1612, 26):
            c.box(x, y, 2, 2, '#255054')
    c.text(315, 277, 'LOCAL   /   07', 25, cyan, 'M')
    c.text(1590, 277, clock(t), 25, cyan, 'm', 'r')
    scanning = 207 <= t < 211 or 224 <= t < 228
    for a, b, y in [(534, 859, 435), (1041, 1366, 435), (534, 859, 637)]:
        if y > 600 and t >= 219.3:
            c.line((a, y, a + 121, y), dim, 4)
            c.line((b - 119, y, b, y), dim, 4)
            c.line((680, 624, 706, 650), amber, 4)
            c.line((680, 650, 706, 624), amber, 4)
            continue
        c.line((a, y, b, y), cyan, 3)
        c.poly([(b - 20, y - 11), (b, y), (b - 20, y + 11)], cyan)
        f = (t - 207) * 0.75 % 1
        c.box(a + round((b - a - 20) * f), y - 5, 20, 11, amber if y < 600 else white)
    for x, y, k, s in [(444, 435, 'drive', 'desk07'), (950, 435, 'watch', '先読み'),
        (1456, 435, 'full', 'ごみ箱'), (444, 637, 'net', '外部回線'), (950, 637, 'screen', '中継局')]:
        c.box(x - 85, y - 68, 170, 122, teal if y < 600 or t < 219.3 else charcoal, cyan if y < 600 else shade, 3)
        c.icon(x, y - 10, k)
        c.center(x, y + 76, s, 26, white, 'b')
    c.center(1198, 384, '+ 70 秒', 27, amber, 'b')
    c.center(1383, 616, '装置を照合中…' if scanning else '外部回線   ' + ('切断' if t >= 219.3 else '接続'), 28, white, 'b')
    c.center(1383, 675, '内部転送  ' + ('継続中' if t >= 219.3 else '有効'), 28, mint, 'b')
    c.button(319, 800, 393, '回線を切断' if t < 219.3 else '回線を接続', pressed(t, 219.3))
    c.button(785, 800, 335, '再スキャン', pressed(t, 224))
    c.button(1386, 800, 212, '閉じる', pressed(t, 235.5))
    if t >= 230:
        tip(c, 'ごみ箱に届きました', 'キー入力.log    （1 件）', 'txt')

def prompt(c, title, lines, left, right, t, ltime=0, rtime=0, k='warn'):
    c.window(*eject, title)
    c.icon(576, 513, k, 3)
    for i, s in enumerate(lines):
        c.text(680, 447 + 57 * i, s, 33 if i == 0 else 29, ink if i == 0 else dim, 'b' if i == 0 else 'j')
    if left:
        c.button(637, 646, 302, left, pressed(t, ltime))
    c.button(1034, 646, 330, right, pressed(t, rtime), True)

@lru_cache(1)
def flower():

    # Three standards and three falls of an iris. Deliberately low-resolution.
    import numpy as np
    rng = np.random.default_rng(431)
    a = Canvas('#111d2f', 204, 185)
    for i in range(3000):
        x = int(rng.integers(204))
        y = int(rng.integers(185))
        a.box(x, y, 1, 1, '#1a3043')
    for j in range(20):
        x = round(100 + 45 * math.sin(j * 7.4))
        a.poly([(x, 185), (x + 9, 185),
            (round(x + math.sin(j * 4.7) * 41), int(rng.integers(89, 183)))], ['#0c4c45', '#186256', '#29835c'][j % 3])
    a.line((101, 185, 104, 90), '#62b677', 4)
    for j in range(6):
        th = j * math.pi / 3

        def xy(x, y):
            return (round(102 + math.cos(th) * x - math.sin(th) * y),
                round(88 + math.sin(th) * x + math.cos(th) * y))
        for i in range(65):
            u = (i - 32) / 32
            h = (78 if j % 2 else 55) * (1 - 0.2 * u * u) + rng.normal(0, 1.2)
            pts = [xy(u * (6 + 16 * math.sin(0.68 * math.pi * f) ** 3) * f ** 0.5,
                h * f) for f in np.linspace(0, 1, 23)]
            a.line(pts,
                (['#253f9d', '#355acc', '#375eda', '#7195ff'] if j % 2 else ['#334fde', '#527cff', '#8fbaff',
                '#6085ff'])[int(rng.integers(4))], 2)
            if abs(u) < 0.45:
                a.line(pts[:int(rng.integers(7, 14))], '#a5d4ff' if abs(u) > 0.16 else '#fbc54a', 1)
    a.dot(102, 88, 7, '#fff5ca')
    return a.im.resize((408, 370), Image.Resampling.NEAREST)

def log(c, t):
    c.window(*raw, 'キー入力.log    —    覚え書き', t < 260)
    c.bevel(489, 420, 1111, 382, white, True)
    for y, s in [(475, '入力元      /dev/desk07'), (540, '予定時刻    09.17   02:20:00'), (620, '入力内容')]:
        c.text(556, y, s, 34, ink, 'j')
    c.text(1004, 619, '青い花', 43, blue, 'b')
    if 255.3 <= t < 260:
        x = cap(pointer(t)[0] - 995, 0, 145)
        part = Canvas(teal, 145, 66)
        part.text(9, 30, '青い花', 43, white, 'b')
        if x:
            c.im.paste(part.im.crop((0, 0, x, 66)), (995, 589))
    if t >= 300:
        c.text(556, 728, '照合完了    02:20:00    一致', 32, teal, 'b')
    c.text(504, 843, '読み取り専用', 26, dim)
    if 260 <= t < 268.55:
        prompt(c, '定期点検',
            ['入力機器の応答を確認します。', '第七端末    /    色覚と文字入力', '点検を延期できません。' if t >= 264.6 else '所要時間    約 30 秒'],
            '開始', 'あとで', t, 268.2, 264.6, 'screen')

def calibration(c, t):
    c.window(*test, '定期点検    /    応答試験')
    c.text(473, 283, '絵に描かれたものを、色も含めて入力してください。', 33, ink, 'b')
    c.bevel(484, 348, 422, 384, paper, True)
    c.im.paste(flower(), (491, 355))
    c.text(987, 392, '第 1 問   /   全 1 問', 29, dim)
    c.text(987, 466, 'ひらがな入力', 30, teal, 'b')
    c.text(987, 531, '変換\u3000\u3000\u3000空白キー', 28)
    c.text(987, 582, '決定\u3000\u3000\u3000改行キー', 28)
    c.bevel(950, 652, 496, 81, white, True)
    v = ''
    if 278 < t < 280:
        v = typed(t, 278)
    if 280 <= t < 289:
        v = '赤い花'
    if 289 <= t < 289.44:
        v = '赤い花'[:max(0, 2 - int((t - 289) / 0.22))]
    if 295 <= t < 297.3:
        v = typed(t, 295)
    if t >= 297.3:
        v = '青い花'
    if 288.6 <= t < 289:
        c.box(972, 664, 126, 58, sel)
    w = c.text(977, 692, v, 39, white if 288.6 <= t < 289 else ink, 'b')
    if 278 <= t < 280.9 or 295 <= t < 298:
        c.box(979, 719, w, 3, teal)
    if 276.3 <= t < 300 and blink(t):
        c.box(980 + w, 669, 3, 51, ink)
    c.sep(466, 771, 987)
    c.button(1212, 811, 227, '決定', pressed(t, 283.7) or pressed(t, 300), True)
    if 284 <= t < 289:
        c.text(484, 840, '予測と一致しません。もう一度。', 32, red, 'b')
    elif t >= 300:
        c.text(484, 840, '一致しました。  02:20:00', 32, teal, 'b')
    else:
        c.text(484, 840, '入力待ち', 28, dim)

def processes(c, t):
    c.window(*proc, 'プロセス    /    第七端末', t < 321.4)
    c.text(285, 265, '実行中   6 件', 29, ink, 'b')
    c.text(985, 266, 'CPU', 26, dim, 'M')
    c.meter(1055, 249, 520, 33, 0.27 + 0.11 * math.sin(t * 3) + 0.08 * math.sin(9 * t), cyan)
    c.bevel(259, 318, 1370, 414, white, True)
    for i, row in enumerate([['PID', '名前', '所有者', '状態'], ['01', '汀 カーネル', 'system', '実行中'],
        ['08', '画面管理', 'system', '待機'], ['17', '先読み', 'system', '採取中'], ['21', '音盤', 'guest', '待機'],
        ['33', '引き継ぎ', '夜勤', 'ロック中'], ['37', 'プロセス', 'guest', '実行中']]):
        y = 360 + 58 * i
        active = t >= 316.2 and i == 3
        if active or i == 0:
            c.box(265, y - 29, 1357, 57, teal if active else grey)
        for x, s in zip((324, 531, 934, 1332), row):
            c.text(x, y, s, 30, white if active else ink, 'b' if active or not i else 'j')
    c.text(295, 814, 'PID 17    /    常駐' if t >= 316.2 else 'システムを含む', 28, dim)
    c.button(972, 786, 224, '詳細…')
    c.button(1295, 786, 280, '強制終了', pressed(t, 321.1))
    if 321.4 <= t < 326.7:
        prompt(c, 'プロセス 17', ['「先読み」を終了できません。', '入力機器が使用中です。', '先に機器を取り外してください。'], '戻る', '使用状況…', t, 0, 326.4)
    if t >= 326.7:
        c.window(614, 280, 951, 628, '使用状況    /    先読み')
        c.icon(729, 450, 'proc', 3)
        c.text(846, 444, '次の入力を 70 秒前に確保', 34, ink, 'b')
        c.sep(672, 545, 832)
        for j, (s, v) in enumerate([('入力元', '/dev/desk07'), ('区分', '外付け    /    交換式'),
            ('接続時間', clock(t - 8100))]):
            c.text(697, 594 + j * 61, s, 29, dim)
            c.text(996, 594 + j * 61, v, 31, ink, 'b')
        c.button(1092, 766, 392, '接続機器を表示…', pressed(t, 338.8), True)

def devices(c, t):
    selected = t >= 349.3
    out = t >= 535.1
    c.window(*ports, '環境設定    /    接続機器', not (391.3 <= t < 404.8 or 410.3 <= t < 510 or 517.6 <= t < 551.4))
    c.text(246, 228, 'ローカルバス', 30, dim, 'b')
    c.bevel(236, 279, 351, 534, lt, True)
    for j, (s, k) in enumerate([('画面', 'screen'), ('キーボード', 'prefs'), ('マウス', 'ports'),
        ('音声出力', 'audio'), ('机 07', 'human')]):
        y = 333 + 86 * j
        on = j == (4 if selected else 0)
        if on:
            c.box(242, y - 41, 338, 82, teal if not out else dim)
        c.icon(288, y, k, 1)
        c.text(346, y, s, 29, white if on else ink, 'b' if on else 'j')
    c.text(253, 875, '4 / 5   接続中' if out else '5 / 5   接続中', 27, dim)
    if not selected:
        c.icon(847, 479, 'screen', 6)
        c.text(1110, 375, '汀  高精細表示装置', 37, ink, 'b')
        c.text(1110, 465, '1920 × 1080   RGB', 31, teal, 'M')
        c.text(1110, 537, '状態\u3000\u3000正常', 30)
        if t < 343.45:
            c.meter(719, 737, 786, 36, cap((t - 339.5) / 3.8), cyan)
        return
    c.text(644, 230, '/dev/desk07', 32, teal, 'M')
    c.text(1642, 228, '未接続' if out else '入力専用    /    外付け', 28, dim, 'b', 'r')
    c.bevel(632, 281, 510, 490, dark, True)
    if not out:
        scope(c, 640, 289, t, pointer(t - 0.21))
    else:
        c.center(886, 533, 'NO SIGNAL', 35, grey, 'm')
    if t >= 353.3:
        for j, (s, v) in enumerate([('種別', '人間'), ('識別番号', '07'), ('所有者', '第七端末'),
            ('接続方式', '椅子'), ('応答', 'なし' if out else '正常' if t < 366.6 or t > 391.3 else '視線追跡')]):
            y = 322 + 67 * j
            c.text(1194, y, s, 27, dim)
            if t > 353.4 + j * 0.48:
                c.text(1425, y, v, 37 if j == 0 else 31, red if j == 0 else ink, 'b')
        c.sep(1193, 641, 444)
        c.text(1194, 688, '入力負荷', 25, dim)
        v = 0.16 + 0.09 * math.sin(5 * t) + 0.76 * sum((cap(1 - abs(t - u) * 1.8) for u in (385.15, 387.49, 381.1, 514)))
        c.meter(1194, 722, 438, 37, 0 if out else v, cyan)
    if 366.6 <= t < 391.3:
        c.text(641, 871, '追跡中' if t < 381 else '追跡  /  一致', 28, teal, 'b')
    c.button(1103, 838, 224, '追跡', pressed(t, 366.6))
    c.button(1360, 838, 288, '取り外す' if t < 366.6 or t >= 404.8 else '応答を診断',
        pressed(t, 391.3) or pressed(t, 410.3) or pressed(t, 517.6))
    if 391.3 <= t < 404.8:
        c.window(501, 212, 970, 667, '応答診断    /    機器 07')
        c.text(558, 332, '自発入力と先読みの照合', 34, ink, 'b')
        c.bevel(552, 385, 868, 272, dark, True)
        for j in range(2):
            y = 464 + j * 113
            c.text(582, y, ['予測', '実測'][j], 27, mint)
            for k in range(13):
                c.box(703 + 54 * k, y - 46, 1, 93, teal)
            c.line([(703 + i,
                y - round(6 * math.sin(0.065 * i) + math.sin(0.4 * i) * 4 + 37 * math.exp(-((i % 115 - 51) / 6) ** 2) - 20 * math.exp(-((i % 115 - 60) / 7) ** 2))) for i in range(2 + int(650 * cap((t - 391.5 - j * 0.8) / 3.9)))], mint if not j else amber, 3)
        if t >= 396.4:
            c.text(561, 708, '一致率    100 %       操作権    なし', 33, red, 'b')
        c.button(1072, 768, 267, '閉じる', pressed(t, 404.5), True)
    if 410.3 <= t < 420:
        prompt(c, '機器を取り外せません', ['「引き継ぎ」が開いています。', '次の当直へのメモが未記入です。', '記入が終わるまで接続を維持します。'],
            '取消', '引き継ぎへ…', t, 0, 419.5)
    if 420 <= t < 429.5:
        prompt(c, '夜勤    /    交代手続き',
            ['引き継ぎを一件残してください。', '差出人    07   （現在の当直）', '宛先       08   （次の当直）'], '戻る', '便箋を開く', t, 0, 429.2, 'note')
    if 510 <= t < 517.6:
        tip(c, '引き継ぎが完了しました', '機器を取り外せます。', 'note')
    if 517.6 <= t < 530.4:
        prompt(c, '機器を取り外す', ['「人間 07」を取り外しますか？', 'この操作を行うと、マウスとキーは', '応答しなくなります。'], '取消',
            '取り外す', t, 0, 530.1, 'human')
    if 530.4 <= t < 535.1:
        c.wait(592, 454, 736, '未確定の入力を破棄中', cap((t - 530.4) / 4.55))
    if 540.3 <= t < 551.4:
        prompt(c, '取り外し完了', ['人間を安全に取り外せます。', '識別番号    07', '次の機器を接続してください。'], '', '了解', t, 0, 551.35, 'human')

def letter(c, t):
    c.window(*writer, '引き継ぎ    —    新規作成')
    c.text(393, 327, '宛先', 28, dim)
    c.text(520, 327, '08\u3000次の当直', 31, ink, 'b')
    c.text(1498, 327, '便箋  1 / 1', 26, dim, 'j', 'r')
    c.bevel(378, 390, 1140, 370, '#fff6d7', True)
    for j in range(5):
        c.box(388, 481 + j * 60, 1120, 2, '#d6d6ba')
    c.box(460, 399, 2, 348, '#e3ab8d')
    for j in range(5):
        c.dot(424, 450 + 60 * j, 8, grey, shade)
    cx, cy = (499, 449)
    if t < 479.4:
        first = typed(t, 437) if t < 439 else '次の人へ'
        second = typed(t, 442) if t < 445 else 'この端末を使うな'
        if 463.5 <= t < 463.72:
            second = 'に'
        if 463.72 <= t < 466:
            second = ''
        if t >= 466:
            second = typed(t, 466) if t < 467.3 else '逃げろ'
        if 462 <= t < 463.5:
            c.box(491, 482, 334, 55, teal)
        for j, s in enumerate([first, second]):
            if j and t < 441:
                break
            cy = 449 + 60 * j
            w = c.text(499, cy, s, 36, white if j and 462 <= t < 463.5 else ink, 's')
            cx = 502 + w
            if j == 0 and 437 <= t < 440 or (j == 1 and (442 <= t < 446 or 466 <= t < 468)):
                c.box(499, cy + 25, w, 2, teal)
    else:
        for j, tm in enumerate([481, 483.3, 487.3]):
            if t < tm:
                break
            cy = 449 + [0, 120, 180][j]
            cx = 502 + c.text(499, cy, typed(t, tm), 36, ink, 's')
        if t >= 491:
            c.text(1452, 689, '端末室\u3000夜勤', 30, ink, 's', 'r')
    if 435.3 <= t < 491 and blink(t):
        c.box(cx, cy - 21, 3, 45, ink)
    c.text(405, 831, '前回の文面を復元中…' if 479.4 <= t < 491 else '前回の文面と一致' if t >= 491 else '日本語\u3000／\u3000かな漢字', 27, dim)
    c.button(1215, 799, 288, '保存', pressed(t, 449.9) or pressed(t, 469.8) or pressed(t, 498.1), True)
    if 450.2 <= t < 458.35 or 470 <= t < 479.4:
        prompt(c, '書き込みエラー', ['前回の文面と一致しません。', '変更された行    2 行', '前回の文面を復元しますか？'], '書き直す', '復元', t, 458, 479)
    if 498.35 <= t < 500.5:
        c.wait(561, 460, 800, '引き継ぎを保存中', cap((t - 498.4) / 2))
    if t >= 500.5:
        prompt(c, '引き継ぎ    /    保存完了',
            ['次の当直に配布します。', '作成    09.17   02:23:18', '開封    09.18   02:15:29   （予定）'], '', '完了', t, 0, 509.3, 'note')

def scene(t):
    c = Canvas()
    if t >= 596.6:
        return c.im
    if t < 34.2 or 562 <= t < 577.3:
        startup(c, t)
        return c.im
    c.im.paste(wallpaper())
    desk(c, t)
    if 38.65 <= t < 60.3 or t >= 580.65:
        handover(c, t)
    if 66.65 <= t < 83.5:
        volume(c, t)
    if 95.85 <= t < 172.4 or 237.95 <= t < 308.4:
        trash(c, t)
    if 109.65 <= t < 170.6:
        audio_player(c, t)
    if 174.75 <= t < 206.85:
        shell(c, t)
    if 206.85 <= t < 235.6:
        topology(c, t)
    if 242.15 <= t < 307.1:
        log(c, t)
    if 268.55 <= t < 303.95:
        calibration(c, t)
    if 311.35 <= t < 339.25:
        processes(c, t)
    if 339.25 <= t < 551.65:
        devices(c, t)
    if 429.5 <= t < 510:
        letter(c, t)
    if 593 <= t < 596.6:
        c.box(1554, 0, 117, 56, teal)
        c.icon(1613, 28, 'mute', 1)
        c.window(1416, 58, 490, 151)
        c.check(1454, 130, True, 'すべての音を消す')
        if t >= 594.35:
            w = mix(1920, 2, smooth((t - 595.1) / 0.9))
            h = mix(1080, 4, smooth((t - 594.35) / 0.82))
            small = c.im.resize((w, h), Image.Resampling.BILINEAR) if h > 6 else Image.new('RGB', (w, h), mint)
            c.box(0, 0, W, H, black)
            c.im.paste(small, ((W - w) // 2, (H - h) // 2))
            if t >= 596:
                c.dot(960, 540, round(6 * cap((596.6 - t) / 0.6)), mint)
    return c.im

def arrow(c, x, y, computer=False):
    pts = [(0, 0), (0, 35), (9, 26), (16, 42), (23, 39), (16, 23), (29, 23)]
    c.poly([(x + a + 2, y + b + 3) for a, b in pts], black)
    c.poly([(x + a, y + b) for a, b in pts], amber if computer else white, black, 2)
    if computer:
        c.box(x + 4, y + 9, 4, 9, red)

def overlay(c, t):
    if t < 21.5 or 31.6 <= t < 34.2 or 557.5 <= t < 568 or (575.7 <= t < 577.3) or (t >= 594.35):
        return
    for st, x, y, (a, b, w, h) in opens:
        if 0 <= t - st < 0.25:
            for lag in [0, 0.07, 0.135]:
                f = smooth((t - st - lag) / 0.25)
                if f <= 0:
                    continue
                u, v = (mix(x - 16, a, f), mix(y - 12, b, f))
                wi, he = (mix(32, w, f), mix(24, h, f))
                c.box(u, v, wi, he, None, ink, 4)
                c.box(u + 1, v + 1, wi - 2, he - 2, None, white, 2)
    if 535.1 <= t < 551.65:
        arrow(c, 1339, 749)
        if t < 547.75:
            return
    x, y = pointer(t)
    if any((0 <= t - k < 0.13 for k in clicks)):
        x += 2
        y += 2
    arrow(c, x, y, 547.75 <= t < 557.5)

def frame(t):
    c = Canvas(scene(t))
    overlay(c, t)
    return c.im
