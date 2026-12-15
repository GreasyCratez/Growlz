"""The Growlz face print (0.2.0): the flat artwork that tools/render_pedal.py lays on the 3D box.

    python tools/face_paint.py            writes tools/chassis/face.png (the texture, 4 px per face unit)

A speckled black die-cast top printed in yellow, laid out like the straight-on photo in briefs/Growlz-ref (never
shipped): five knob names across the top, MID and BASS under them, the yellow trace diagram from the mid, bass and
pad drops to the shift buttons, OUT legend, the lamp, the wordmark with its speaker O (a cone whose dust cap is a
record, our spin), and the Greasy.wtf mark. The knobs, buttons, lamp, footswitch and jacks are 3D parts, so only
their legends and rings are printed here. No brand, logo or product name of the original anywhere.
Everything is drawn from code with fixed seeds. Nothing is traced or copied. MIT, (c) 2026 GreasyCratez.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_geom as G  # noqa: E402
import gc_mark  # noqa: E402

K = 4                                                # texture pixels per face unit
FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
FONT_MED = os.path.join(HERE, "fonts", "BarlowSemiCondensed-Medium.ttf")
FONT_WORD = os.path.join(HERE, "fonts", "Montserrat-VF.ttf")
YEL = (224, 198, 72)                                 # sampled off the photograph, not a generic gold
YEL_DIM = (120, 102, 36)


def font(path, size):
    return ImageFont.truetype(path, int(round(size * K)))


def word_font(size):
    f = ImageFont.truetype(FONT_WORD, int(round(size * K)))
    f.set_variation_by_axes([900])
    return f


def ground():
    """The speckled black enamel: fine grit, a few bright flecks, a soft light-to-dark falloff."""
    w, h = G.FW * K, G.FH * K
    rng = np.random.RandomState(21)
    yy = np.linspace(-5, 7, h, dtype=np.float32)[:, None]
    fine = rng.normal(0, 3.2, (h, w)).astype(np.float32)
    grit = (rng.randint(0, 2, (h, w)) * rng.choice([0, 7, -5], (h, w))).astype(np.float32)
    # a coarser hammer-texture layer: two scales of blurred noise
    coarse = np.asarray(Image.fromarray((rng.random((h // 6 + 2, w // 6 + 2)) * 255).astype(np.uint8), "L")
                        .resize((w, h), Image.BICUBIC), np.float32) / 255.0 - 0.5
    base = 26 + yy + fine + grit + 7 * coarse
    flecks = (rng.random((h, w)) > 0.9985).astype(np.float32) * rng.uniform(20, 55, (h, w)).astype(np.float32)
    base = base + flecks
    rgb = np.stack([base + 1.5, base + 1.0, base - 1.0], -1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def tracked(d, cx, cy, text, fnt, fill, track=0.0):
    boxes = [d.textbbox((0, 0), ch, font=fnt) for ch in text]
    widths = [b[2] - b[0] for b in boxes]
    total = sum(widths) + track * K * max(0, len(text) - 1)
    x = cx * K - total / 2.0
    for ch, wch, b in zip(text, widths, boxes):
        d.text((x - b[0], cy * K - (b[1] + b[3]) / 2.0), ch, font=fnt, fill=fill)
        x += wch + track * K


def text_at(d, x, cy, text, fnt, fill):
    box = d.textbbox((0, 0), text, font=fnt)
    d.text((x * K - box[0], cy * K - (box[1] + box[3]) / 2.0), text, font=fnt, fill=fill)
    return (box[2] - box[0]) / K


def trace(d, pts, width=4.0):
    d.line([(x * K, y * K) for x, y in pts], fill=YEL + (255,), width=int(width * K), joint="curve")


def ring(d, cx, cy, r, col, width=2.0):
    d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], outline=col, width=int(width * K))


def speaker_o(d, cx, cy, r):
    """The O: a speaker cone whose dust cap is a 45. Same yellow as the traces, nothing else."""
    y = YEL + (255,)
    d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], outline=y, width=int(max(3, r / 7) * K))
    for frac in (0.74, 0.52):
        rr = r * frac
        d.ellipse([(cx - rr) * K, (cy - rr) * K, (cx + rr) * K, (cy + rr) * K], outline=y, width=int(max(2, r / 12) * K))
    d.ellipse([(cx - r * 0.30) * K, (cy - r * 0.30) * K, (cx + r * 0.30) * K, (cy + r * 0.30) * K], fill=y)
    d.ellipse([(cx - r * 0.07) * K, (cy - r * 0.07) * K, (cx + r * 0.07) * K, (cy + r * 0.07) * K], fill=(18, 16, 10, 255))


def main():
    im = ground()
    d = ImageDraw.Draw(im, "RGBA")
    f_lab = font(FONT_SEMI, 19)
    f_small = font(FONT_MED, 13.5)
    y = YEL + (255,)
    G_ = G
    names = ["LEVEL", "BLEND", "TREBLE", "PRESENCE", "DRIVE"]
    LAB = 60                                           # knob names sit above each knob, clear of its standing top
    for x, name in zip(G_.XS, names):
        tracked(d, x, G_.TOP_Y - LAB, name, f_lab, y, 1.6)
    tracked(d, G_.XS[1], G_.MID_Y - LAB, "MID", f_lab, y, 1.8)
    tracked(d, G_.XS[3], G_.MID_Y - LAB, "BASS", f_lab, y, 1.8)

    # Three drops and one bus, the way the photograph is printed.
    mid_x, bass_x, pad_x = G_.XS[1], G_.XS[3], G_.BUTTONS["Pad"][0]
    stop = G_.SW_Y - 22
    bus = 314
    trace(d, [(mid_x, G_.MID_Y + 44), (mid_x, stop)])
    trace(d, [(bass_x, G_.MID_Y + 44), (bass_x, stop)])
    trace(d, [(pad_x, G_.BUTTONS["Boost"][1] + 22), (pad_x, stop)])
    trace(d, [(pad_x, bus), (bass_x, bus)])

    # OUT legend: the 1/4" law. The Boost button is 3D; its ring is printed.
    bx, by = G_.BUTTONS["Boost"]
    tracked(d, 86, 236, "OUT", f_lab, y, 1.4)
    tracked(d, 86, 258, "+10", f_small, y, 0.4)
    tracked(d, 86, 274, "1/4", f_small, y, 0.6)
    for nm, (u, v) in G_.BUTTONS.items():
        ring(d, u, v, G_.BTN_R + 6, YEL + (170,), 1.6)
    # Phantom is electrical. It is printed, and it does nothing here.
    pu, pv = G_.BUTTONS["Phantom"]
    tracked(d, pu, pv + 30, "PHANTOM", f_small, y, 0.3)
    tracked(d, pu, pv + 45, "GROUND", f_small, y, 0.3)
    for x, a, b in ((pad_x, "-20 dB", "XLR"), (mid_x, "SHIFT", "500 / 1k"), (bass_x, "SHIFT", "40 / 80")):
        tracked(d, x, G_.SW_Y + 30, a, f_small, y, 0.4)
        tracked(d, x, G_.SW_Y + 45, b, f_small, y, 0.3)

    # the lamp (Engage)
    ring(d, G_.LED[0], G_.LED[1], G_.LED_R + 6, YEL + (170,), 1.6)

    # footswitch ring
    ring(d, G_.FS[0], G_.FS[1], 62, YEL + (200,), 2.0)

    # Wordmark: Montserrat Black, the O drawn as the speaker. Left-aligned, clear of the footswitch.
    wy = 478
    f_word = word_font(108)
    x = 36.0
    x += text_at(d, x, wy, "GR", f_word, y)
    ob = d.textbbox((0, 0), "O", font=f_word)
    ow, oh = (ob[2] - ob[0]) / K, (ob[3] - ob[1]) / K
    speaker_o(d, x + ow / 2.0, wy + 2, oh * 0.50)
    x += ow
    text_at(d, x, wy, "WLZ", f_word, y)
    text_at(d, 40, wy + 58, "BASS PREAMP", word_font(22), y)
    # the Greasy.wtf mark, in the foot
    gc_mark.stamp(im, 300 * K, 526 * K, 140 * K, YEL)

    # side-jack legends
    for nm, (side, v) in G_.JACKS.items():
        cx = 62 if side < 0 else G_.FW - 62
        tracked(d, cx, v + 0, "XLR" if nm == "OUT" else nm, f_lab, y, 1.2)

    # a thin printed border, like a stencilled edge
    d.rounded_rectangle([14 * K, 14 * K, (G_.FW - 14) * K, (G_.FH - 14) * K], radius=14 * K, outline=YEL_DIM + (140,), width=int(1.4 * K))

    out = os.path.join(HERE, "chassis")
    os.makedirs(out, exist_ok=True)
    im.convert("RGB").save(os.path.join(out, "face.png"), optimize=True)
    print("face_paint: face.png", im.size)


if __name__ == "__main__":
    main()
