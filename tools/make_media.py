"""Turns the recorded camera takes into the README media (docs/media).

Record first:  tools\\record_film.ps1 -Out C:\\temp\\film
Then run:      py -3 tools/make_media.py C:\\temp\\film
Needs ffmpeg on PATH and Pillow.

All takes show the same run, so the film can cut between cameras at the same
time stamp without breaking the action.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

TAKES = sys.argv[1]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'docs', 'media')
TMP = os.path.join(TAKES, 'tmp')
os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

NAVY, ORANGE, WHITE, GREY = (14, 27, 44), (255, 110, 20), (255, 255, 255), (170, 184, 200)


def font(size, bold=True):
    return ImageFont.truetype('C:/Windows/Fonts/%s.ttf' % ('segoeuib' if bold else 'segoeui'), size)


def take(n):
    return os.path.join(TAKES, 'cam_%02d.mp4' % n)


def ff(*args):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *args], check=True)


def caption(path, title, sub, size=(1920, 1080)):
    """Transparent lower-third caption."""
    img = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = int(max(d.textlength(title, font(44)), d.textlength(sub, font(28, False)))) + 90
    y = size[1] - 190
    d.rectangle([60, y, 60 + w, y + 130], fill=NAVY + (225,))
    d.rectangle([60, y, 70, y + 130], fill=ORANGE + (255,))
    d.text((100, y + 14), title, font=font(44), fill=WHITE)
    d.text((100, y + 78), sub, font=font(28, False), fill=GREY)
    img.save(path)


def card(path, lines):
    img = Image.new('RGB', (1920, 1080), NAVY)
    d = ImageDraw.Draw(img)
    d.rectangle([160, 330, 172, 750], fill=ORANGE)
    y = 330
    for text, size, bold, col in lines:
        d.text((220, y), text, font=font(size, bold), fill=col)
        y += int(size * 1.5)
    img.save(path)


# (camera, start s, end s, speed, title, subtitle)
SHOTS = [
    (6, 0.5, 4.5, 1.0, 'Station ST-050', 'Fenced robot cell in a battery pack line'),
    (5, 4.0, 9.0, 1.0, 'Arrive', 'An empty pack rolls in, the robot goes to the first module'),
    (2, 8.5, 14.0, 1.0, 'Pick', 'A photo-eye confirms the module, six vacuum cups grip it'),
    (1, 13.5, 18.0, 1.0, 'Transfer', 'Synchronised joint move at 60 % of rated axis speed'),
    (3, 17.5, 23.0, 1.0, 'Place', 'Straight-line insertion, last 40 mm at 0.12 m/s'),
    (4, 23.0, 35.0, 1.5, 'Tool camera', 'Module 2 seen from the gripper'),
    (5, 35.0, 49.0, 2.0, 'Top view', 'Module 3, robot cycle 13.7 s'),
    (3, 53.0, 62.0, 1.5, 'Module 4', 'The last slot is filled'),
    (1, 63.0, 76.0, 2.0, 'Release', 'The full pack leaves for the next station'),
]


def film():
    card(os.path.join(TMP, 'a.png'), [
        ('KKMM4833 Manufacturing Automation  |  Group 5', 34, False, GREY),
        ('EV Battery Module Loading', 92, True, WHITE),
        ('6-DOF ABB IRB 4600 simulation', 56, False, ORANGE),
        ('Webots R2025a  +  MATLAB R2026b', 36, False, GREY)])
    card(os.path.join(TMP, 'z.png'), [
        ('Result of the simulated run', 34, False, GREY),
        ('4 of 4 modules placed', 92, True, WHITE),
        ('13.7 s robot cycle   |   0.29 mm placement error', 52, False, ORANGE),
        ('DH model and simulator agree to 0.0004 mm at rest', 36, False, GREY)])
    enc = ['-r', '30', '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p', '-an']
    parts = []
    for name, dur in (('a', 3), ('z', 4)):
        ff('-loop', '1', '-t', str(dur), '-i', os.path.join(TMP, name + '.png'),
           '-vf', 'fade=in:st=0:d=0.5,fade=out:st=%s:d=0.5' % (dur - 0.5), *enc, os.path.join(TMP, name + '.mp4'))
    for i, (cam, t0, t1, sp, title, sub) in enumerate(SHOTS):
        png, mp4 = os.path.join(TMP, 's%d.png' % i), os.path.join(TMP, 's%d.mp4' % i)
        caption(png, title, sub + ('' if sp == 1 else '   (%gx speed)' % sp))
        ff('-ss', str(t0), '-to', str(t1), '-i', take(cam), '-i', png, '-filter_complex',
           '[0:v]setpts=(PTS-STARTPTS)/%g,fps=30[v];[v][1:v]overlay' % sp, *enc, mp4)
        parts.append(mp4)
    parts = [os.path.join(TMP, 'a.mp4')] + parts + [os.path.join(TMP, 'z.mp4')]
    lst = os.path.join(TMP, 'list.txt')
    with open(lst, 'w') as fh:
        fh.writelines("file '%s'\n" % p.replace('\\', '/') for p in parts)
    ff('-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', os.path.join(OUT, 'film.mp4'))


GRID = [(1, 'ORBIT'), (2, 'PICK'), (3, 'PLACE'), (4, 'TOOL'), (5, 'TOP'), (6, 'STATION')]


def multiview():
    """Six synchronised views of one complete run."""
    ov = Image.new('RGBA', (1920, 720), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i, (_, name) in enumerate(GRID):
        x, y = (i % 3) * 640, (i // 3) * 360
        d.rectangle([x, y, x + 639, y + 359], outline=NAVY + (255,), width=3)
        d.rectangle([x + 14, y + 14, x + 34 + d.textlength(name, font(20)), y + 46], fill=NAVY + (225,))
        d.text((x + 24, y + 16), name, font=font(20), fill=WHITE)
    png = os.path.join(TMP, 'grid.png')
    ov.save(png)
    inp, flt = [], ''
    for i, (cam, _) in enumerate(GRID):
        inp += ['-i', take(cam)]
        flt += '[%d:v]scale=640:360:flags=lanczos,setpts=PTS-STARTPTS[v%d];' % (i, i)
    flt += ''.join('[v%d]' % i for i in range(6))
    flt += 'xstack=inputs=6:layout=0_0|640_0|1280_0|0_360|640_360|1280_360[g];[g][6:v]overlay'
    ff(*inp, '-i', png, '-filter_complex', flt, '-r', '30', '-c:v', 'libx264', '-preset', 'slow', '-crf', '20',
       '-pix_fmt', 'yuv420p', '-an', '-movflags', '+faststart', os.path.join(OUT, 'multiview.mp4'))


def loop(src, dst, t0, t1, speed, width, fps=15, q=72):
    """Animated WebP: GitHub plays it inline, at a fraction of the GIF size."""
    ff('-ss', str(t0), '-to', str(t1), '-i', src, '-vf',
       'setpts=(PTS-STARTPTS)/%g,fps=%d,scale=%d:-2:flags=lanczos' % (speed, fps, width),
       '-c:v', 'libwebp_anim', '-loop', '0', '-q:v', str(q), '-compression_level', '5', os.path.join(OUT, dst))


def web_copy(name, kbps):
    """Two-pass copy below 10 MB, the limit for GitHub's built-in player."""
    src, log = os.path.join(OUT, name + '.mp4'), os.path.join(TMP, name)
    for n, dst in (('1', ['-f', 'null', os.devnull]), ('2', ['-movflags', '+faststart', os.path.join(OUT, name + '_web.mp4')])):
        ff('-i', src, '-c:v', 'libx264', '-preset', 'veryslow', '-b:v', '%dk' % kbps, '-pass', n, '-passlogfile', log,
           '-pix_fmt', 'yuv420p', '-an', *dst)


def still(cam, t, name, size=(1920, 1080)):
    tmp = os.path.join(TMP, 'still.png')
    ff('-ss', str(t), '-i', take(cam), '-frames:v', '1', tmp)
    Image.open(tmp).convert('RGB').resize(size, Image.LANCZOS).save(os.path.join(OUT, name), quality=90, optimize=True)


def station_stills():
    """Views rendered by tools/review_shots.ps1, cropped to 16:9."""
    for view, name in [(8, 'hall'), (7, 'module'), (13, 'signs'), (4, 'control'), (9, 'forklift'), (11, 'rework')]:
        src = os.path.join(ROOT, 'results', 'review', 'view_%02d.png' % view)
        if not os.path.exists(src):
            continue
        im = Image.open(src).convert('RGB')
        if name != 'hall':
            w, h = im.size
            tw = min(w, int(h * 16 / 9))
            im = im.crop(((w - tw) // 2, 0, (w + tw) // 2, h)).resize((960, 540), Image.LANCZOS)
        im.save(os.path.join(OUT, 'station_%s.jpg' % name), quality=90, optimize=True)


def banner(cam, t):
    tmp = os.path.join(TMP, 'banner.png')
    ff('-ss', str(t), '-i', take(cam), '-frames:v', '1', tmp)
    shot = Image.open(tmp).convert('RGB').crop((400, 215, 1680, 935))
    im = Image.new('RGB', (1920, 720), NAVY)
    mask = Image.new('L', (shot.width, 1))
    for x in range(shot.width):
        mask.putpixel((x, 0), min(255, max(0, int((x - 20) * 255 / 130))))
    im.paste(shot, (640, 0), mask.resize(shot.size))
    d = ImageDraw.Draw(im)
    d.rectangle([80, 170, 90, 548], fill=ORANGE)
    d.text((125, 160), 'KKMM4833 MANUFACTURING AUTOMATION  |  GROUP 5', font=font(20), fill=GREY)
    d.text((122, 214), 'EV Battery', font=font(74), fill=WHITE)
    d.text((122, 304), 'Module Loading', font=font(74), fill=WHITE)
    d.text((125, 430), '6-DOF ABB IRB 4600 robot cell', font=font(34, False), fill=ORANGE)
    d.text((125, 494), 'Webots simulation, our own kinematics in MATLAB', font=font(23, False), fill=GREY)
    im.save(os.path.join(OUT, 'banner.jpg'), quality=92, optimize=True)


if __name__ == '__main__':
    film()
    web_copy('film', 1200)
    if '--film-only' in sys.argv:
        sys.exit()
    multiview()
    web_copy('multiview', 900)
    loop(os.path.join(OUT, 'multiview.mp4'), 'multiview.webp', 0, 77, 5, 1200, fps=12, q=60)
    loop(take(2), 'loop_pick.webp', 7, 13.5, 1.5, 640)
    loop(take(3), 'loop_place.webp', 16, 23, 1.5, 640)
    loop(take(4), 'loop_tool.webp', 23, 35, 2.5, 640)
    banner(1, 14.5)
    station_stills()
    for cam, t, name in [(5, 6, 'step1_arrive.jpg'), (2, 10, 'step2_pick.jpg'), (5, 15.2, 'step3_transfer.jpg'),
                         (3, 20, 'step4_place.jpg'), (3, 58, 'step5_full.jpg'), (1, 69, 'step6_leave.jpg')]:
        still(cam, t, name, (960, 540))
    for n in sorted(os.listdir(OUT)):
        print('%-22s %6.2f MB' % (n, os.path.getsize(os.path.join(OUT, n)) / 1e6))
