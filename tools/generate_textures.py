"""Generate every texture used by the Webots world (signs, labels, belt, floor...).

Run:  py -3 tools/generate_textures.py
Output: protos/textures/*.png

All artwork is drawn from scratch here (no downloaded images), in the style of
ISO 7010 / ANSI Z535 industrial safety signs and EV battery labels.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'protos', 'textures')
os.makedirs(OUT, exist_ok=True)

FONT_DIR = 'C:/Windows/Fonts'
random.seed(4600)
np.random.seed(4600)


def font(size, bold=True):
    for name in (['arialbd.ttf', 'segoeuib.ttf'] if bold else ['arial.ttf', 'segoeui.ttf']):
        path = os.path.join(FONT_DIR, name)
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def pow2(n):
    p = 1
    while p < n:
        p *= 2
    return p if (p - n) <= n * 0.35 else p // 2   # nearest power of two (prefer up-scaling)


def save(img, name):
    # Webots wants power-of-two texture sizes (else it rescales with a warning)
    w, h = img.size
    size = (pow2(w), pow2(h))
    if size != img.size:
        img = img.resize(size, Image.LANCZOS)
    img.save(os.path.join(OUT, name), optimize=True)
    print('  ', name, img.size)


def text_center(d, box, txt, f, fill):
    x0, y0, x1, y1 = box
    bb = d.textbbox((0, 0), txt, font=f)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    d.text((x0 + (x1 - x0 - w) / 2 - bb[0], y0 + (y1 - y0 - h) / 2 - bb[1]), txt, font=f, fill=fill)


def fit_font(d, txt, max_w, size, bold=True):
    while size > 8:
        f = font(size, bold)
        bb = d.textbbox((0, 0), txt, font=f)
        if bb[2] - bb[0] <= max_w:
            return f
        size -= 2
    return font(size, bold)


def lines_center(d, box, lines, size, fill, bold=True, spacing=1.25):
    x0, y0, x1, y1 = box
    while True:
        fonts = [fit_font(d, t, (x1 - x0) * 0.94, size, bold) for t in lines]
        hs = [f.size * spacing for f in fonts]
        if sum(hs) <= (y1 - y0) or size <= 10:
            break
        size -= 2
    y = y0 + ((y1 - y0) - sum(hs)) / 2
    for t, f, h in zip(lines, fonts, hs):
        text_center(d, (x0, y, x1, y + h), t, f, fill)
        y += h


# ---------------------------------------------------------------- pictograms
def warning_triangle(d, cx, cy, size, symbol='!'):
    h = size * math.sqrt(3) / 2
    pts = [(cx, cy - h * 0.62), (cx - size / 2, cy + h * 0.38), (cx + size / 2, cy + h * 0.38)]
    d.polygon(pts, fill=(0, 0, 0))
    s = 0.80
    inner = [(cx + (x - cx) * s, cy + (y - cy) * s + size * 0.02) for x, y in pts]
    d.polygon(inner, fill=(255, 205, 0))
    if symbol == '!':
        f = font(int(size * 0.42))
        text_center(d, (cx - size / 2, cy - h * 0.25, cx + size / 2, cy + h * 0.33), '!', f, (0, 0, 0))
    elif symbol == 'bolt':
        k = size / 100.0
        bolt = [(cx + 6 * k, cy - 34 * k), (cx - 14 * k, cy + 4 * k), (cx - 1 * k, cy + 4 * k),
                (cx - 9 * k, cy + 30 * k), (cx + 15 * k, cy - 8 * k), (cx + 2 * k, cy - 8 * k)]
        d.polygon(bolt, fill=(0, 0, 0))
    elif symbol == 'robot':
        k = size / 100.0
        d.rectangle([cx - 20 * k, cy + 18 * k, cx + 4 * k, cy + 26 * k], fill=(0, 0, 0))
        d.line([(cx - 8 * k, cy + 18 * k), (cx - 8 * k, cy - 6 * k), (cx + 14 * k, cy - 18 * k)], fill=(0, 0, 0), width=int(7 * k))
        d.line([(cx + 14 * k, cy - 18 * k), (cx + 20 * k, cy - 2 * k)], fill=(0, 0, 0), width=int(6 * k))
        d.ellipse([cx - 13 * k, cy - 11 * k, cx - 3 * k, cy - 1 * k], fill=(0, 0, 0))
        d.polygon([(cx + 16 * k, cy - 2 * k), (cx + 25 * k, cy - 2 * k), (cx + 20 * k, cy + 6 * k)], fill=(0, 0, 0))
    elif symbol == 'battery':
        k = size / 100.0
        d.rectangle([cx - 16 * k, cy - 20 * k, cx + 16 * k, cy + 26 * k], outline=(0, 0, 0), width=int(5 * k))
        d.rectangle([cx - 6 * k, cy - 27 * k, cx + 6 * k, cy - 20 * k], fill=(0, 0, 0))
        for i in range(3):
            d.rectangle([cx - 10 * k, cy + (14 - i * 12) * k, cx + 10 * k, cy + (20 - i * 12) * k], fill=(0, 0, 0))


def mandatory_circle(d, cx, cy, r, kind):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 82, 160))
    w = (255, 255, 255)
    k = r / 50.0
    if kind == 'glasses':
        d.ellipse([cx - 32 * k, cy - 12 * k, cx - 4 * k, cy + 12 * k], outline=w, width=int(6 * k))
        d.ellipse([cx + 4 * k, cy - 12 * k, cx + 32 * k, cy + 12 * k], outline=w, width=int(6 * k))
        d.line([(cx - 4 * k, cy - 2 * k), (cx + 4 * k, cy - 2 * k)], fill=w, width=int(5 * k))
        d.line([(cx - 32 * k, cy - 4 * k), (cx - 42 * k, cy - 10 * k)], fill=w, width=int(5 * k))
        d.line([(cx + 32 * k, cy - 4 * k), (cx + 42 * k, cy - 10 * k)], fill=w, width=int(5 * k))
    elif kind == 'boot':
        d.polygon([(cx - 18 * k, cy - 30 * k), (cx + 2 * k, cy - 30 * k), (cx + 2 * k, cy + 4 * k),
                   (cx + 30 * k, cy + 12 * k), (cx + 30 * k, cy + 26 * k), (cx - 18 * k, cy + 26 * k)], fill=w)
    elif kind == 'glove':
        d.rounded_rectangle([cx - 18 * k, cy - 6 * k, cx + 16 * k, cy + 34 * k], radius=int(8 * k), fill=w)
        for i in range(4):
            x = cx - 16 * k + i * 8.5 * k
            d.rounded_rectangle([x, cy - 32 * k + (i % 3) * 3 * k, x + 7 * k, cy], radius=int(3 * k), fill=w)
        d.rounded_rectangle([cx + 12 * k, cy - 4 * k, cx + 30 * k, cy + 6 * k], radius=int(4 * k), fill=w)
    elif kind == 'helmet':
        d.chord([cx - 30 * k, cy - 26 * k, cx + 30 * k, cy + 26 * k], 180, 360, fill=w)
        d.rectangle([cx - 36 * k, cy, cx + 36 * k, cy + 7 * k], fill=w)


# ------------------------------------------------------------------- signs
def sign_header(kind, size, lines, symbol, sub=None):
    """ANSI Z535 style: header bar (DANGER red / WARNING orange / CAUTION yellow)."""
    W, H = size
    img = Image.new('RGB', size, (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=(0, 0, 0), width=8)
    col = {'DANGER': (200, 16, 46), 'WARNING': (255, 121, 0), 'CAUTION': (255, 205, 0),
           'NOTICE': (0, 82, 160)}[kind]
    hh = int(H * 0.2)
    d.rectangle([8, 8, W - 9, hh], fill=(0, 0, 0))
    if kind == 'DANGER':
        d.rounded_rectangle([W * 0.18, 20, W * 0.82, hh - 12], radius=int(hh * 0.25), fill=col)
        text_center(d, (W * 0.18, 20, W * 0.82, hh - 12), 'DANGER', font(int(hh * 0.55)), (255, 255, 255))
    else:
        d.rectangle([8, 8, W - 9, hh], fill=col)
        text_center(d, (W * 0.24, 8, W - 20, hh), kind, fit_font(d, kind, W * 0.72, int(hh * 0.55)), (0, 0, 0) if kind != 'NOTICE' else (255, 255, 255))
        if kind != 'NOTICE':
            warning_triangle(d, W * 0.13, hh * 0.56, hh * 0.75)
    if symbol:
        warning_triangle(d, W / 2, hh + (H - hh) * 0.27, (H - hh) * 0.40, symbol)
        lines_center(d, (30, hh + (H - hh) * 0.50, W - 30, H - (75 if sub else 30)), lines, int(H * 0.075), (0, 0, 0))
    else:
        lines_center(d, (30, hh + 20, W - 30, H - 40), lines, int(H * 0.09), (0, 0, 0))
    if sub:
        text_center(d, (20, H - 60, W - 20, H - 18), sub, font(int(H * 0.028), False), (60, 60, 60))
    return img


def main():
    print('Writing textures to', os.path.normpath(OUT))

    # ---- station banner ----------------------------------------------------
    img = Image.new('RGB', (2400, 600), (12, 44, 84))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 2399, 599], outline=(255, 255, 255), width=10)
    d.rectangle([0, 470, 2399, 600], fill=(0, 160, 120))
    d.rounded_rectangle([60, 70, 560, 400], radius=30, fill=(255, 205, 0))
    text_center(d, (60, 70, 560, 250), 'ST-050', font(130), (12, 44, 84))
    text_center(d, (60, 240, 560, 400), 'STATION', font(70), (12, 44, 84))
    t1, t2 = 'MODULE-TO-PACK LOADING', 'Robot cell R05  |  ABB IRB 4600-40/2.55  |  4 modules per pack'
    d.text((640, 80), t1, font=fit_font(d, t1, 1700, 150), fill=(255, 255, 255))
    d.text((645, 290), t2, font=fit_font(d, t2, 1700, 64, False), fill=(200, 220, 240))
    text_center(d, (0, 470, 2400, 600), 'LINE 2  -  EV BATTERY PACK ASSEMBLY  -  HV AREA', font(76), (255, 255, 255))
    save(img, 'sign_station_banner.png')

    save(sign_header('DANGER', (800, 1000),
                     ['ROBOT OPERATING AREA', 'Keep out while', 'robot is in AUTO', 'Robot may start', 'without warning'],
                     'robot', 'ISO 10218-2 | Lock out before entry'), 'sign_danger_robot.png')
    save(sign_header('WARNING', (800, 1000),
                     ['HIGH VOLTAGE', 'Li-ion modules 44 V DC', 'Pack up to 178 V DC', 'Qualified HV staff only'],
                     'bolt', 'Wear Class 0 insulating gloves'), 'sign_high_voltage.png')
    save(sign_header('CAUTION', (800, 1000),
                     ['HEAVY LOAD', 'Battery modules 26 kg', 'Do not lift by hand', 'Use the lift assist'],
                     'battery', 'Manual handling > 23 kg prohibited'), 'sign_heavy_load.png')
    save(sign_header('NOTICE', (1000, 500),
                     ['AUTHORIZED PERSONNEL ONLY', 'Cell access by trained operators'], None), 'sign_authorized.png')
    save(sign_header('WARNING', (900, 600),
                     ['INTERLOCKED GATE', 'Opening stops the robot', 'Take your personal lock'], None), 'sign_gate.png')

    # ---- PPE sign -----------------------------------------------------------
    img = Image.new('RGB', (1200, 800), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1199, 799], outline=(0, 82, 160), width=14)
    d.rectangle([14, 14, 1185, 170], fill=(0, 82, 160))
    text_center(d, (14, 14, 1185, 170), 'PPE REQUIRED IN THIS AREA', font(80), (255, 255, 255))
    kinds = [('glasses', 'SAFETY GLASSES'), ('boot', 'SAFETY SHOES'), ('glove', 'HV GLOVES'), ('helmet', 'BUMP CAP')]
    for i, (k, t) in enumerate(kinds):
        cx = 150 + i * 300
        mandatory_circle(d, cx, 380, 115, k)
        text_center(d, (cx - 145, 520, cx + 145, 590), t, fit_font(d, t, 280, 40), (0, 0, 0))
    text_center(d, (30, 640, 1170, 760), 'ESD-safe clothing  |  No metal jewellery near HV parts', font(44, False), (40, 40, 40))
    save(img, 'sign_ppe.png')

    # ---- lithium fire sign --------------------------------------------------
    img = Image.new('RGB', (800, 1000), (200, 16, 46))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 799, 999], outline=(255, 255, 255), width=16)
    d.polygon([(400, 150), (330, 330), (370, 310), (340, 450), (470, 270), (420, 290), (470, 150)], fill=(255, 255, 255))
    d.rounded_rectangle([250, 470, 550, 640], radius=18, outline=(255, 255, 255), width=14)
    d.rectangle([360, 440, 440, 470], fill=(255, 255, 255))
    lines_center(d, (30, 660, 770, 960), ['LITHIUM BATTERY', 'FIRE EQUIPMENT', 'AVD extinguisher + fire blanket'], 70, (255, 255, 255))
    save(img, 'sign_fire_lithium.png')

    # ---- emergency stop label ------------------------------------------------
    img = Image.new('RGB', (600, 200), (255, 205, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 599, 199], outline=(0, 0, 0), width=8)
    text_center(d, (0, 0, 600, 200), 'EMERGENCY STOP', font(70), (0, 0, 0))
    save(img, 'label_estop.png')

    # ---- quarantine bin --------------------------------------------------
    img = Image.new('RGB', (900, 500), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 899, 499], outline=(200, 16, 46), width=20)
    lines_center(d, (30, 30, 870, 470), ['BATTERY QUARANTINE', 'Damaged / hot modules only', 'Close lid  -  call ERT 2222'], 72, (200, 16, 46))
    save(img, 'sign_quarantine.png')

    # ---- flow direction signs ------------------------------------------------
    for name, txt, sub, left in [('sign_upstream.png', 'FROM ST-040', 'Pack housing preparation & leak test', True),
                                 ('sign_downstream.png', 'TO ST-060', 'Module bolting & HV busbar welding', False),
                                 ('sign_infeed.png', 'MODULE INFEED', 'From module line M2 - EOL tested OK', True)]:
        img = Image.new('RGB', (1400, 400), (0, 120, 70))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 1399, 399], outline=(255, 255, 255), width=12)
        ax = 170 if left else 1230
        sgn = 1 if not left else -1
        d.polygon([(ax - 90 * sgn, 130), (ax + 10 * sgn, 130), (ax + 10 * sgn, 70), (ax + 110 * sgn, 200),
                   (ax + 10 * sgn, 330), (ax + 10 * sgn, 270), (ax - 90 * sgn, 270)], fill=(255, 255, 255))
        x0, x1 = (330, 1370) if left else (30, 1080)
        text_center(d, (x0, 40, x1, 220), txt, fit_font(d, txt, x1 - x0, 130), (255, 255, 255))
        text_center(d, (x0, 220, x1, 360), sub, fit_font(d, sub, x1 - x0, 56, False), (220, 255, 235))
        save(img, name)

    # ---- KPI board ---------------------------------------------------------
    img = Image.new('RGB', (1600, 1000), (245, 247, 250))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1599, 129], fill=(12, 44, 84))
    d.text((40, 28), 'LINE 2 - SHIFT BOARD', font=font(70), fill=(255, 255, 255))
    d.text((1150, 45), 'Shift B  14-12-2026', font=font(40, False), fill=(200, 220, 240))
    tiles = [('PACKS / SHIFT', '58 / 60', (0, 150, 90)), ('OEE', '87.4 %', (0, 150, 90)),
             ('FIRST PASS YIELD', '99.2 %', (0, 150, 90)), ('DAYS WITHOUT LTI', '412', (0, 82, 160))]
    for i, (t, v, c) in enumerate(tiles):
        x = 40 + i * 385
        d.rounded_rectangle([x, 170, x + 355, 450], radius=20, fill=(255, 255, 255), outline=(200, 205, 215), width=3)
        text_center(d, (x, 185, x + 355, 250), t, fit_font(d, t, 330, 36), (90, 90, 90))
        text_center(d, (x, 260, x + 355, 420), v, fit_font(d, v, 330, 96), c)
    d.text((40, 490), 'Hourly output (packs)', font=font(40), fill=(30, 30, 30))
    vals = [7, 8, 7, 8, 6, 8, 7, 7]
    for i, v in enumerate(vals):
        x = 60 + i * 180
        d.rectangle([x, 940 - v * 45, x + 120, 940], fill=(0, 120, 200) if v >= 7 else (255, 121, 0))
        text_center(d, (x, 940 - v * 45 - 50, x + 120, 940 - v * 45), str(v), font(36), (30, 30, 30))
    d.line([(40, 940 - 7 * 45), (1560, 940 - 7 * 45)], fill=(200, 16, 46), width=4)
    d.text((1380, 940 - 7 * 45 - 45), 'target 7', font=font(30), fill=(200, 16, 46))
    save(img, 'board_kpi.png')

    img = Image.new('RGB', (1600, 900), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1599, 160], fill=(0, 150, 90))
    text_center(d, (0, 0, 1600, 160), 'SAFETY FIRST  -  QUALITY ALWAYS', font(90), (255, 255, 255))
    rules = ['1. Never enter the robot cell without LOTO',
             '2. Treat every module as live (44 V DC)',
             '3. Report dropped or dented modules - quarantine',
             '4. Keep walkways and fire exits clear',
             '5. Torque and scan every joint - full traceability']
    for i, r in enumerate(rules):
        d.text((70, 220 + i * 128), r, font=font(58, False), fill=(20, 20, 20))
    save(img, 'board_safety.png')

    # ---- HMI screen ------------------------------------------------------------
    img = Image.new('RGB', (1280, 800), (28, 32, 38))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1279, 70], fill=(12, 44, 84))
    d.text((24, 14), 'ST-050  MODULE-TO-PACK LOADING', font=font(38), fill=(255, 255, 255))
    d.rounded_rectangle([1000, 14, 1260, 58], radius=10, fill=(0, 160, 90))
    text_center(d, (1000, 14, 1260, 58), 'AUTO', font(32), (255, 255, 255))
    d.text((30, 100), 'Pack ID  PK-2612-00458', font=font(34, False), fill=(220, 220, 220))
    d.text((30, 150), 'Recipe   4S-MOD590  (4 x 44.4 V, 17.8 kWh)', font=font(34, False), fill=(220, 220, 220))
    for i in range(4):
        x = 60 + (i % 2) * 300
        y = 240 + (i // 2) * 190
        d.rounded_rectangle([x, y, x + 260, y + 160], radius=12, outline=(120, 130, 140), width=4, fill=(40, 46, 54))
        text_center(d, (x, y, x + 260, y + 160), f'SLOT {i + 1}', font(40), (200, 210, 220))
    labels = [('Vacuum', '-0.78 bar', (0, 200, 110)), ('Robot speed', '60 %', (230, 230, 230)),
              ('Safety', 'Fence closed', (0, 200, 110)), ('Light curtains', 'Muted - pallet', (255, 190, 0)),
              ('Cycle target', '15.0 s', (230, 230, 230)), ('Torque check', 'n/a ST-060', (150, 150, 150))]
    for i, (k, v, c) in enumerate(labels):
        y = 250 + i * 70
        d.text((720, y), k, font=font(32, False), fill=(170, 180, 190))
        d.text((990, y), v, font=font(32), fill=c)
    btns = [('START', (0, 150, 80)), ('STOP', (200, 30, 40)), ('RESET', (60, 90, 140)), ('MANUAL', (90, 90, 90))]
    for i, (t, c) in enumerate(btns):
        x = 40 + i * 310
        d.rounded_rectangle([x, 690, x + 280, 770], radius=12, fill=c)
        text_center(d, (x, 690, x + 280, 770), t, font(38), (255, 255, 255))
    save(img, 'hmi_screen.png')

    # ---- controller cabinet front label ------------------------------------
    img = Image.new('RGB', (800, 300), (235, 235, 235))
    d = ImageDraw.Draw(img)
    d.text((30, 30), 'ROBOT CONTROLLER R05', font=font(56), fill=(20, 20, 20))
    d.text((30, 120), 'IRB 4600-40/2.55  |  400 V 3~  |  SafeMove', font=font(34, False), fill=(40, 40, 40))
    warning_triangle(d, 700, 220, 110, 'bolt')
    d.text((30, 200), 'Isolate before opening', font=font(34), fill=(200, 16, 46))
    save(img, 'label_controller.png')

    # ---- module labels (one per module, unique serial) ---------------------------
    for i in range(1, 5):
        img = Image.new('RGB', (720, 360), (250, 250, 250))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 719, 359], outline=(30, 30, 30), width=6)
        # data matrix look-alike
        n, cell, x0, y0 = 18, 14, 28, 60
        for r in range(n):
            for c in range(n):
                on = (c == 0) or (r == n - 1) or (r == 0 and c % 2 == 0) or (c == n - 1 and r % 2 == 1) \
                     or random.random() < 0.48
                if on:
                    d.rectangle([x0 + c * cell, y0 + r * cell, x0 + (c + 1) * cell - 1, y0 + (r + 1) * cell - 1], fill=(0, 0, 0))
        d.text((300, 30), 'EV MODULE  M590-12S2P', font=font(30), fill=(0, 0, 0))
        d.text((300, 82), f'S/N  MOD-2612-0{i:04d}', font=font(32, False), fill=(0, 0, 0))
        d.text((300, 128), '44.4 V   100 Ah   4.44 kWh', font=font(30, False), fill=(0, 0, 0))
        d.text((300, 172), 'Mass 26 kg   NMC 811', font=font(30, False), fill=(0, 0, 0))
        d.text((300, 216), 'EOL test: PASS  14-12-26', font=font(30, False), fill=(0, 130, 60))
        warning_triangle(d, 640, 300, 100, 'bolt')
        d.text((300, 290), 'UN3480 Class 9', font=font(30), fill=(0, 0, 0))
        save(img, f'module_label_{i}.png')

    img = Image.new('RGB', (900, 360), (250, 250, 250))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 899, 359], outline=(30, 30, 30), width=6)
    d.text((30, 25), 'HV BATTERY PACK  PK-4S-M590', font=font(46), fill=(0, 0, 0))
    d.text((30, 100), '177.6 V nominal   100 Ah   17.8 kWh', font=font(38, False), fill=(0, 0, 0))
    d.text((30, 160), 'Housing: Al extrusion + cooling plate', font=font(34, False), fill=(0, 0, 0))
    d.text((30, 215), 'S/N  PK-2612-00458', font=font(34, False), fill=(0, 0, 0))
    warning_triangle(d, 790, 270, 150, 'bolt')
    save(img, 'pack_label.png')

    # Class 9 diamond for crates
    img = Image.new('RGB', (400, 400), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.polygon([(200, 6), (394, 200), (200, 394), (6, 200)], outline=(0, 0, 0), width=8)
    for k in range(7):
        x = 110 + k * 26
        d.rectangle([x, 70 + abs(3 - k) * 12, x + 13, 200], fill=(0, 0, 0))
    text_center(d, (100, 260, 300, 330), '9', font(80), (0, 0, 0))
    text_center(d, (100, 205, 300, 255), 'UN3480', font(34), (0, 0, 0))
    save(img, 'label_class9.png')

    # ---- hazard stripes, belt, chain, floor, wall ---------------------------------
    img = Image.new('RGB', (256, 256), (255, 205, 0))
    d = ImageDraw.Draw(img)
    for k in range(-4, 8):
        x = k * 64
        d.polygon([(x, 0), (x + 32, 0), (x + 32 + 256, 256), (x + 256, 256)], fill=(20, 20, 20))
    save(img, 'hazard_stripes.png')

    a = np.full((256, 512, 3), 38, np.float32)
    a += np.random.normal(0, 4, a.shape[:2])[..., None]
    for x in range(0, 512, 32):              # transverse ribs
        a[:, x:x + 6] -= 14
        a[:, x + 6:x + 8] += 10
    a[:, :, 2] += 2
    save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 'belt_rubber.png')

    img = Image.new('RGB', (512, 64), (70, 74, 80))
    d = ImageDraw.Draw(img)
    for x in range(0, 512, 32):
        d.rounded_rectangle([x + 2, 6, x + 30, 58], radius=8, fill=(105, 110, 118), outline=(40, 42, 46), width=2)
        d.ellipse([x + 11, 27, x + 21, 37], fill=(150, 155, 160))
    save(img, 'chain_strand.png')

    # epoxy concrete floor with subtle 2m expansion joints & industrial sheen
    n = 1024
    base = np.random.normal(0, 1, (n // 8, n // 8))
    big = np.array(Image.fromarray(((base - base.min()) / np.ptp(base) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32)
    fine = np.random.normal(0, 1, (n, n)) * 3.5
    g = 158 + (big - 128) * 0.12 + fine
    rgb = np.stack([g * 0.94, g * 0.97, g * 1.01], -1)
    for _ in range(25):                      # subtle tyre marks / scuffs
        y = random.randint(0, n - 1); x = random.randint(0, n - 200); ln = random.randint(80, 300)
        rgb[max(0, y - 1):y + 2, x:x + ln] -= 9
    # crisp expansion-joint control seams (tile is 4m x 4m -> 2m x 2m slabs)
    for pos in (0, 512):
        rgb[max(0, pos - 2):pos + 3, :] -= 28
        rgb[:, max(0, pos - 2):pos + 3] -= 28
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    save(img, 'floor_epoxy.png')

    # corrugated wall cladding
    a = np.zeros((256, 512, 3), np.float32)
    xs = np.arange(512)
    shade = 200 + 25 * np.sin(xs / 512 * 2 * math.pi * 8)
    a[:, :, 0] = shade[None, :] * 0.86
    a[:, :, 1] = shade[None, :] * 0.90
    a[:, :, 2] = shade[None, :] * 0.94
    a += np.random.normal(0, 2, a.shape[:2])[..., None]
    save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 'wall_cladding.png')

    # fence mesh (alpha)
    img = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for k in range(0, 256, 16):
        d.line([(k, 0), (k, 255)], fill=(25, 25, 25, 255), width=3)
    for k in range(0, 256, 64):
        d.line([(0, k), (255, k)], fill=(25, 25, 25, 255), width=3)
    save(img, 'fence_mesh.png')

    # walkway marking (green with white pedestrian + arrows)
    img = Image.new('RGB', (1024, 256), (0, 140, 80))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1023, 18], fill=(255, 255, 255)); d.rectangle([0, 237, 1023, 255], fill=(255, 255, 255))
    for cx in (256, 768):
        d.ellipse([cx - 16, 50, cx + 16, 82], fill=(255, 255, 255))
        d.line([(cx, 82), (cx, 150)], fill=(255, 255, 255), width=14)
        d.line([(cx, 150), (cx - 24, 205)], fill=(255, 255, 255), width=12)
        d.line([(cx, 150), (cx + 24, 205)], fill=(255, 255, 255), width=12)
        d.line([(cx - 30, 115), (cx + 30, 100)], fill=(255, 255, 255), width=11)
    for ax in (100, 512, 924):
        d.polygon([(ax - 40, 100), (ax + 10, 100), (ax + 10, 80), (ax + 50, 128), (ax + 10, 176), (ax + 10, 156), (ax - 40, 156)], fill=(255, 255, 255))
    save(img, 'walkway.png')

    # ================= props added in the layout review =====================
    # pallet rack load notice
    img = Image.new('RGB', (800, 1000), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 799, 999], outline=(0, 82, 160), width=16)
    d.rectangle([16, 16, 783, 200], fill=(0, 82, 160))
    text_center(d, (16, 16, 783, 200), 'RACK LOAD NOTICE', font(80), (255, 255, 255))
    lines_center(d, (40, 220, 760, 700), ['MAX 1000 kg', 'per beam level (UDL)', 'MAX 3000 kg per bay', '3 levels  |  pallet 1200 x 800'], 80, (0, 0, 0))
    warning_triangle(d, 400, 830, 190, '!')
    save(img, 'sign_rack_load.png')

    # fire exit (ISO 7010 E001 style, green)
    img = Image.new('RGB', (1200, 400), (0, 140, 70))
    d = ImageDraw.Draw(img)
    cx, cy = 200, 200
    d.rectangle([60, 40, 340, 360], outline=(255, 255, 255), width=14)
    d.ellipse([cx - 18, 80, cx + 18, 116], fill=(255, 255, 255))
    d.line([(cx, 120), (cx - 20, 210)], fill=(255, 255, 255), width=22)
    d.line([(cx - 20, 210), (cx + 30, 300)], fill=(255, 255, 255), width=18)
    d.line([(cx - 20, 210), (cx - 70, 290)], fill=(255, 255, 255), width=18)
    d.line([(cx - 5, 150), (cx + 50, 180)], fill=(255, 255, 255), width=16)
    d.line([(cx - 10, 150), (cx - 60, 190)], fill=(255, 255, 255), width=16)
    d.polygon([(900, 150), (1010, 150), (1010, 100), (1120, 200), (1010, 300), (1010, 250), (900, 250)], fill=(255, 255, 255))
    text_center(d, (360, 60, 890, 340), 'FIRE EXIT', font(130), (255, 255, 255))
    save(img, 'sign_fire_exit.png')

    # forklift traffic warning
    save(sign_header('WARNING', (800, 1000), ['FORKLIFT TRAFFIC', 'Use the green walkway', 'Make eye contact', 'Speed limit 6 km/h'], '!', 'Pedestrians have priority on crossings'), 'sign_forklift.png')

    # forklift charging bay floor text
    img = Image.new('RGB', (1024, 256), (0, 82, 160))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1023, 255], outline=(255, 255, 255), width=10)
    text_center(d, (0, 20, 1024, 150), 'FORKLIFT PARKING', font(96), (255, 255, 255))
    text_center(d, (0, 150, 1024, 240), 'CHARGING BAY 2  -  NO SMOKING', font(56), (255, 255, 255))
    save(img, 'floor_forklift_bay.png')

    # rework / MRB area sign
    img = Image.new('RGB', (1400, 400), (255, 205, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1399, 399], outline=(0, 0, 0), width=14)
    text_center(d, (0, 30, 1400, 230), 'REWORK / MRB AREA', font(130), (0, 0, 0))
    text_center(d, (0, 230, 1400, 370), 'Module inspection - ESD protected - HV trained staff only', fit_font(d, 'Module inspection - ESD protected - HV trained staff only', 1300, 56, False), (0, 0, 0))
    save(img, 'sign_rework.png')

    # aisle / rack location labels
    for name, txt in [('label_aisle_a.png', 'AISLE A'), ('label_aisle_b.png', 'AISLE B')]:
        img = Image.new('RGB', (512, 256), (20, 40, 80))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 511, 255], outline=(255, 255, 255), width=10)
        text_center(d, (0, 0, 512, 256), txt, font(120), (255, 255, 255))
        save(img, name)

    # waste bin labels
    for name, txt, col in [('bin_general.png', 'GENERAL', (60, 60, 60)), ('bin_metal.png', 'METAL', (0, 82, 160)),
                           ('bin_liion.png', 'Li-ION WASTE', (200, 16, 46))]:
        img = Image.new('RGB', (512, 256), (255, 255, 255))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 511, 255], fill=col)
        text_center(d, (10, 10, 502, 246), txt, fit_font(d, txt, 480, 100), (255, 255, 255))
        save(img, name)

    # forklift capacity / brand-free plate
    img = Image.new('RGB', (512, 256), (30, 30, 30))
    d = ImageDraw.Draw(img)
    text_center(d, (0, 10, 512, 150), '2.5 t', font(120), (255, 205, 0))
    text_center(d, (0, 150, 512, 240), 'LOAD CENTRE 500 mm', font(40), (255, 255, 255))
    save(img, 'label_forklift.png')

    # ESD area floor marking + first aid / eyewash
    img = Image.new('RGB', (512, 512), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 511, 511], fill=(0, 140, 70))
    d.rectangle([206, 96, 306, 416], fill=(255, 255, 255))
    d.rectangle([96, 206, 416, 306], fill=(255, 255, 255))
    save(img, 'sign_first_aid.png')

    # ---- rework bench diagnostic monitor UI ---------------------------------
    img = Image.new('RGB', (1024, 512), (18, 24, 32))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1023, 56], fill=(12, 52, 96))
    d.text((20, 12), 'EV MODULE QC / BMS DIAGNOSTICS  -  MRB BENCH', font=font(28), fill=(255, 255, 255))
    d.rounded_rectangle([850, 10, 1005, 46], radius=8, fill=(0, 165, 95))
    text_center(d, (850, 10, 1005, 46), 'EOL PASS', font(24), (255, 255, 255))
    d.text((24, 72), 'S/N: MOD-2612-00003   |   12S2P NMC 811   |   44.42 V   |   IR: 1.82 mOhm', font=font(22, False), fill=(185, 210, 235))
    # 12S cell voltage bar chart
    d.rounded_rectangle([24, 112, 650, 485], radius=10, fill=(26, 33, 44), outline=(55, 70, 90), width=2)
    d.text((40, 124), 'CELL VOLTAGES (3.68 - 3.72 V)', font=font(20), fill=(160, 185, 210))
    vs = [3.70, 3.71, 3.69, 3.70, 3.71, 3.70, 3.69, 3.70, 3.71, 3.70, 3.69, 3.70]
    for i, v in enumerate(vs):
        bx = 44 + i * 49
        bh = int((v - 3.55) * 1400)
        d.rectangle([bx, 430 - bh, bx + 34, 430], fill=(0, 195, 130))
        text_center(d, (bx - 2, 438, bx + 36, 468), f'C{i+1}', font(16, False), (170, 185, 200))
    # right panel: thermal & checklist
    d.rounded_rectangle([672, 112, 1000, 310], radius=10, fill=(26, 33, 44), outline=(55, 70, 90), width=2)
    d.text((688, 124), 'THERMAL SCAN  (24.6 C)', font=font(20), fill=(160, 185, 210))
    for r in range(4):
        for c in range(8):
            t_col = (30 + (r * 12 + c * 6) % 40, 120 + (c * 10) % 60, 190 - (r * 15) % 60)
            d.rectangle([690 + c * 36, 162 + r * 32, 722 + c * 36, 190 + r * 32], fill=t_col)
    d.rounded_rectangle([672, 326, 1000, 485], radius=10, fill=(26, 33, 44), outline=(55, 70, 90), width=2)
    checks = [('Insulation > 500 MOhm', 'OK', (0, 210, 120)),
              ('Busbar weld visual', 'OK', (0, 210, 120)),
              ('CSC harness lock', 'OK', (0, 210, 120)),
              ('Delta-V < 15 mV', '12 mV', (0, 210, 120))]
    for i, (k, v, col) in enumerate(checks):
        yy = 340 + i * 34
        d.text((688, yy), k, font=font(18, False), fill=(200, 210, 220))
        d.text((925, yy), v, font=font(18), fill=col)
    save(img, 'rework_monitor.png')

    # ---- perforated steel pegboard texture ----------------------------------
    img = Image.new('RGB', (512, 256), (92, 98, 106))
    d = ImageDraw.Draw(img)
    for y in range(12, 256, 16):
        for x in range(12, 512, 16):
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(42, 46, 52))
    d.rectangle([0, 0, 511, 255], outline=(60, 64, 70), width=6)
    save(img, 'rework_pegboard.png')

    # ---- pallet rack carton & stretch-wrap textures -------------------------
    img = Image.new('RGB', (512, 512), (178, 140, 92))
    d = ImageDraw.Draw(img)
    # subtle cardboard grain
    arr = np.array(img, np.float32) + np.random.normal(0, 4, (512, 512, 3))
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 511, 511], outline=(135, 102, 62), width=10)
    # packing tape & strapping bands
    d.rectangle([0, 236, 511, 276], fill=(155, 118, 72))
    for sx in (110, 392):
        d.rectangle([sx, 0, sx + 12, 511], fill=(35, 38, 44))
    # shipping label
    d.rectangle([300, 60, 460, 195], fill=(248, 248, 245), outline=(40, 40, 40), width=3)
    d.text((314, 72), 'EV-CELL PART', font=font(20), fill=(15, 15, 15))
    d.text((314, 100), 'LOT 2612-B4', font=font(18, False), fill=(40, 40, 40))
    for bx in range(314, 446, 7):
        d.rectangle([bx, 134, bx + (3 if bx % 14 else 5), 182], fill=(15, 15, 15))
    # handling arrows
    d.rectangle([42, 62, 132, 142], outline=(40, 32, 24), width=4)
    for ax in (68, 106):
        d.polygon([(ax, 74), (ax - 12, 98), (ax + 12, 98)], fill=(40, 32, 24))
        d.rectangle([ax - 4, 98, ax + 4, 128], fill=(40, 32, 24))
    save(img, 'rack_carton.png')

    img = Image.new('RGB', (512, 512), (206, 212, 220))
    d = ImageDraw.Draw(img)
    # stacked inner boxes seen faintly through stretch wrap
    for y in (10, 174, 338):
        d.rectangle([16, y, 496, y + 156], fill=(186, 194, 204), outline=(140, 148, 158), width=4)
    # diagonal film highlights
    for k in range(-2, 6):
        x0 = k * 120
        d.line([(x0, 0), (x0 + 260, 512)], fill=(235, 240, 248), width=10)
        d.line([(x0 + 18, 0), (x0 + 278, 512)], fill=(175, 184, 196), width=4)
    # white pallet manifest label
    d.rectangle([45, 55, 215, 175], fill=(252, 252, 252), outline=(60, 60, 60), width=3)
    d.text((58, 68), 'PALLET ID', font=font(20), fill=(20, 20, 20))
    d.text((58, 96), 'PLT-050-884', font=font(22, False), fill=(20, 20, 20))
    for bx in range(58, 200, 6):
        d.rectangle([bx, 130, bx + 3, 165], fill=(15, 15, 15))
    save(img, 'rack_wrap.png')

    # ---- overhead digital LED Andon scoreboard ------------------------------
    img = Image.new('RGB', (2048, 512), (16, 18, 22))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 2047, 511], outline=(70, 76, 86), width=12)
    d.rectangle([16, 16, 2031, 128], fill=(14, 48, 92))
    d.text((48, 36), 'LINE 2  |  ST-050 MODULE LOADING', font=font(64), fill=(255, 255, 255))
    d.rounded_rectangle([1630, 28, 2005, 116], radius=14, fill=(0, 175, 85))
    text_center(d, (1630, 28, 2005, 116), 'AUTO RUN', font(56), (255, 255, 255))
    cols = [('MODULES / PACK', '4', (255, 200, 30)),
            ('ROBOT CYCLE', '13.7 s', (40, 235, 125)),
            ('PAYLOAD', '37.5 kg', (90, 205, 255)),
            ('PACK ENERGY', '17.8 kWh', (40, 235, 125))]
    for i, (lbl, val, col) in enumerate(cols):
        x0 = 36 + i * 498
        d.rounded_rectangle([x0, 156, x0 + 474, 476], radius=16, fill=(24, 28, 34), outline=(58, 64, 76), width=4)
        text_center(d, (x0, 176, x0 + 474, 250), lbl, font(44), (165, 178, 195))
        text_center(d, (x0, 260, x0 + 474, 455), val, fit_font(d, val, 440, 132), col)
    save(img, 'andon_overhead.png')

    # ---- cell interior painted floor with R05 stencil -----------------------
    img = Image.new('RGB', (1024, 1024), (112, 122, 134))
    arr = np.array(img, np.float32) + np.random.normal(0, 2.5, (1024, 1024, 3))
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    # subtle inner perimeter line
    d.rectangle([28, 28, 995, 995], outline=(235, 190, 30), width=10)
    # robot reach warning ring around pedestal center
    d.ellipse([260, 260, 764, 764], outline=(225, 175, 25), width=8)
    d.ellipse([360, 360, 664, 664], outline=(165, 175, 186), width=4)
    text_center(d, (40, 860, 480, 960), 'CELL R05  |  ST-050', font(44), (225, 232, 240))
    save(img, 'cell_floor_zone.png')

    # ---- emergency eyewash & shower sign (ISO 7010 E011 / E012) -------------
    img = Image.new('RGB', (800, 1000), (0, 138, 68))
    d = ImageDraw.Draw(img)
    d.rectangle([16, 16, 783, 983], outline=(255, 255, 255), width=14)
    # white cross
    d.rectangle([570, 56, 630, 216], fill=(255, 255, 255))
    d.rectangle([520, 106, 680, 166], fill=(255, 255, 255))
    # shower head + spray drops
    d.polygon([(200, 150), (370, 150), (420, 240), (150, 240)], fill=(255, 255, 255))
    d.rectangle([265, 80, 305, 150], fill=(255, 255, 255))
    for rx in range(180, 400, 42):
        for ry in range(270, 460, 58):
            d.ellipse([rx - 10, ry - 14, rx + 10, ry + 14], fill=(255, 255, 255))
    # eye icon
    d.arc([200, 500, 600, 660], 195, 345, fill=(255, 255, 255), width=16)
    d.arc([200, 460, 600, 620], 15, 165, fill=(255, 255, 255), width=16)
    d.ellipse([355, 520, 445, 610], fill=(255, 255, 255))
    lines_center(d, (40, 690, 760, 945), ['EMERGENCY SHOWER', '& EYEWASH STATION', 'Electrolyte splash - flush 15 min'], 64, (255, 255, 255))
    save(img, 'sign_eyewash.png')
    print('done')


if __name__ == '__main__':
    main()
