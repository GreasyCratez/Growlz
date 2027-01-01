#!/usr/bin/env python3
"""Growlz skin (0.2.0). The pedal as a path-traced 3D box (tools/render_pedal.py, checked in under tools/chassis/), plus our deck.

The face: a speckled black die-cast box, seven black knobs with a yellow line, yellow condensed type, the yellow
trace diagram from the mid and bass knobs down to their shift buttons, a pink lamp, a chrome footswitch, jacks on
the sides. The knobs, buttons and lamp are live parts drawn on the rendered plate from tools/chassis/anchors.json. Our spin, one idea: the O in GROWLZ is a speaker whose dust cap is a record, drawn in the same yellow
ink as the traces. No brand, logo or product name of the real pedal anywhere.

The deck on the right is ours (it says so). Four Q-Link columns, top to bottom:
  LEVEL   Level, Blend, Drive, Engage
  TONE    Bass, Mid, Treble, Presence
  SHIFT   Bass Shift, Mid Shift, Boost, Pad
  OURS    Input, Tight, Air, Width
The face knobs and switches are the same parameters, for touch. The lamp is Engage.

0.2.2: the pedal page lies on the butcher-block desk (tools/chassis/desk.png, tools/desk_wood.py) with wood showing
round the deck; the pedal is at 95 %. BENT is untouched.

BENT is the circuit-bent board (tools/bent_board.py, tools/bent_spec.py).

Usage: make_skin.py <build/params.json> <skins dir> [--preview <dir>]
"""
import argparse
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
from gen_ui import (Obj, obj, dump_json, entry, component_definition, action, knob_filmstrip_data,  # noqa: E402
                    button_data, knob_overlay_data, menu_overlay_data, overlay_component)
import bent_board  # noqa: E402
import bent_spec  # noqa: E402

FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
FONT_MED = os.path.join(HERE, "fonts", "BarlowSemiCondensed-Medium.ttf")
FONT_WORD = os.path.join(HERE, "fonts", "Montserrat-VF.ttf")

PARAMS = ["Level", "Blend", "Treble", "Presence", "Drive", "Mid", "Bass", "Mid Shift", "Bass Shift", "Boost", "Pad",
          "Engage", "Input", "Tight", "Air", "Width", "Bias", "Sag", "Bark", "Leak", "Wow", "Rasp", "Route", "Bend"]
P = {n: i for i, n in enumerate(PARAMS)}
CHOICES = {"Route": ["Stock", "Pre", "Both"]}
BOOLS = ["Mid Shift", "Bass Shift", "Boost", "Pad", "Engage", "Bend"]
BOOL_TEXT = {
    "Mid Shift": ["500 Hz", "1 kHz"],
    "Bass Shift": ["40 Hz", "80 Hz"],
    "Boost": ["-10 dB", "0 dB"],
    "Pad": ["0 dB", "-20 dB"],
}

W, HT = 1280, 628
SS = 3
YEL = (224, 198, 72)          # sampled off the photograph, not a generic gold
YEL_HI = (244, 224, 128)
INK = (18, 18, 16)
VAL_COL = (255, 236, 196)
BG = (14, 14, 13)


def H(name):
    return "Parameter %d" % P[name]


CHASSIS = os.path.join(HERE, "chassis")
with open(os.path.join(CHASSIS, "anchors.json"), encoding="utf-8") as _f:
    ANCH = json.load(_f)

FACE_S = 80                             # a face knob's film strip cell (the pointer only)
LIVE_BTNS = ["Boost", "Pad", "Mid Shift", "Bass Shift"]
FACE_KNOBS = ["Level", "Blend", "Treble", "Presence", "Drive", "Mid", "Bass"]

def font(path, size):
    return ImageFont.truetype(path, max(1, int(size)))


def word_font(size):
    f = ImageFont.truetype(FONT_WORD, size)
    f.set_variation_by_axes([900])
    return f


def rgba(rgb, a=255):
    return (rgb[0], rgb[1], rgb[2], a)


def argb(rgb, a=255):
    return "%02x%02x%02x%02x" % (a, rgb[0], rgb[1], rgb[2])


def down(im, w, h):
    return im.resize((int(w), int(h)), Image.Resampling.LANCZOS)


def tracked(d, cx, cy, text, fnt, fill, track=0):
    if not text:
        return
    boxes = [d.textbbox((0, 0), ch, font=fnt) for ch in text]
    widths = [b[2] - b[0] for b in boxes]
    total = sum(widths) + track * max(0, len(text) - 1)
    x = cx - total / 2.0
    for ch, wch, b in zip(text, widths, boxes):
        d.text((x - b[0], cy - (b[1] + b[3]) / 2.0), ch, font=fnt, fill=fill)
        x += wch + track


def label(kind, colour, height, text=None):
    pairs = [("version", 1),
             ("textStyle", obj(("version", 1),
                               ("font", obj(("version", 1), ("name", "Titillium Web"), ("style", "SemiBold"),
                                            ("height", float(height)))),
                               ("colour", colour), ("justification", "horizontallyCentred verticallyCentred"),
                               ("case", "Original"))),
             ("type", kind), ("handleName", "Data")]
    if text is not None:
        pairs.append(("text", text))
    return Obj(pairs)


def focus_child(w, h):
    return entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "00000000"),
                                       ("outlineColour", argb(YEL_HI)), ("backgroundInset", 2.0),
                                       ("outlineThickness", 1.5)),
                 "0 0 %d %d" % (w, h), "No", "Show", "WhenFocussed")


def acts():
    return [action("Mouse Down", "Q-Link", "Data", ""),
            action("Double Click", "Show Overlay", "Data", "knob overlay"),
            action("Enter Pressed", "Show Overlay", "Data", "knob overlay")]



def frame(img, k, frames):
    hh = img.height // frames
    return img.crop((0, k * hh, img.width, (k + 1) * hh))


# ------------------------------------------------------------------------------------------------------------------
# Live parts on the rendered pedal
# ------------------------------------------------------------------------------------------------------------------
def face_origin(name):
    c = ANCH["knobs"][name]["c"]
    return int(round(c[0] - FACE_S / 2.0)), int(round(c[1] - FACE_S / 2.0 + 4))


def face_pointer_strip(name, frames=127, sweep=300.0):
    """The yellow line on a rendered knob's flat top. The knob's plane comes from projected points, so the line turns in
    the plate's own perspective."""
    a_ = ANCH["knobs"][name]
    c = np.array(a_["c"])
    ex, ey = np.array(a_["ex"]) - c, np.array(a_["ey"]) - c
    ox, oy = face_origin(name)
    strip = Image.new("RGBA", (FACE_S, FACE_S * frames), (0, 0, 0, 0))

    def px(rho, ang, dy=0.0):
        v = c + ex * (rho * math.sin(ang)) + ey * (rho * math.cos(ang))
        return ((v[0] - ox) * SS, (v[1] - oy) * SS + dy)

    wd = 3.4 * SS
    for fi in range(frames):
        ang = math.radians(-sweep / 2 + sweep * fi / (frames - 1))
        im = Image.new("RGBA", (FACE_S * SS, FACE_S * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        a, b = px(0.14, ang), px(0.66, ang)
        d.line([(a[0], a[1] + SS * 1.2), (b[0], b[1] + SS * 1.2)], fill=(0, 0, 0, 150), width=int(wd * 1.3))   # a little shade
        d.line([a, b], fill=rgba(YEL), width=int(wd))
        for q in (a, b):
            d.ellipse([q[0] - wd / 2, q[1] - wd / 2, q[0] + wd / 2, q[1] + wd / 2], fill=rgba(YEL))
        strip.paste(down(im, FACE_S, FACE_S), (0, fi * FACE_S))
    return strip


def btn_box(name):
    a_ = ANCH["buttons"][name]
    c, ex, ey = a_["c"], a_["ex"], a_["ey"]
    rx, ry = abs(ex[0] - c[0]), abs(ey[1] - c[1])
    w = max(48, int(2 * rx) + 22)
    h = max(44, int(2 * ry) + 22)
    if name == "Bass Shift":                   # the lamp sits close by: a 48 px cell that leans left, clear of it
        return lamp_box()[0] + 4 - 48, int(round(c[1] - h / 2.0)), 48, h, rx, ry
    return int(round(c[0] - w / 2.0)), int(round(c[1] - h / 2.0)), w, h, rx, ry


def btn_img(name, on):
    """A shift / law button, lit: the printed ring turns bright yellow with a soft glow, the cap gets a warm rim.
    Unlit: nothing is drawn, the plate's own button shows."""
    x0, y0, w, h, rx, ry = btn_box(name)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if not on:
        return im
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    c = ANCH["buttons"][name]["c"]
    cx, cy = (c[0] - x0) * SS, (c[1] - y0) * SS
    ax, ay = rx * SS, ry * SS
    glow = Image.new("RGBA", big.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([cx - ax * 1.12, cy - ay * 1.12, cx + ax * 1.12, cy + ay * 1.12], outline=rgba(YEL, 190), width=int(SS * 5))
    big.alpha_composite(glow.filter(ImageFilter.GaussianBlur(SS * 3.0)))
    d = ImageDraw.Draw(big)
    d.ellipse([cx - ax, cy - ay, cx + ax, cy + ay], outline=rgba(YEL_HI), width=int(SS * 2.6))
    d.ellipse([cx - ax * 0.58, cy - ay * 0.58, cx + ax * 0.58, cy + ay * 0.58], outline=rgba(YEL, 150), width=int(SS * 1.4))
    return down(big, w, h)


def lamp_box():
    cx, cy = ANCH["led"]
    r = ANCH["led_r"]
    s = int(r * 2 + 8)
    return int(round(cx - s / 2.0)), int(round(cy - s / 2.0)), s, s, r


def lamp_img(on):
    x0, y0, w, h, r = lamp_box()
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if not on:
        return im
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    cx, cy = w * SS / 2.0, h * SS / 2.0
    rr = r * SS
    d = ImageDraw.Draw(big)
    d.ellipse([cx - rr, cy - rr * 0.92, cx + rr, cy + rr * 0.92], fill=(255, 52, 78, 255))
    d.ellipse([cx - rr * 0.55, cy - rr * 0.55, cx + rr * 0.55, cy + rr * 0.50], fill=(255, 190, 196, 235))
    d.ellipse([cx - rr * 0.5, cy - rr * 0.62, cx - rr * 0.05, cy - rr * 0.22], fill=(255, 255, 255, 170))
    return down(big, w, h)


def fs_box():
    f = ANCH["footswitch"]
    x0, x1 = int(f["left"][0]) - 2, int(f["right"][0]) + 3
    y0, y1 = int(f["top"][1]) - 2, int(f["bottom"][1]) + 3
    return x0, y0, x1 - x0, y1 - y0


def knob_strip(size, frames=127):
    """A black knob with one yellow line. The strip is one frame per row, frame height = width."""
    big = size * SS
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    for i in range(frames):
        im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        cx = cy = big / 2.0
        R = big * 0.40
        d = ImageDraw.Draw(im, "RGBA")
        d.ellipse([cx - R + 3, cy - R + 8, cx + R + 7, cy + R + 10], fill=(0, 0, 0, 120))
        im = im.filter(ImageFilter.GaussianBlur(SS * 1.3))
        d = ImageDraw.Draw(im, "RGBA")
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(62, 60, 52, 255))
        d.ellipse([cx - R * 0.88, cy - R * 0.88, cx + R * 0.88, cy + R * 0.88], fill=(16, 16, 14, 255))
        d.arc([cx - R * 0.62, cy - R * 0.62, cx + R * 0.62, cy + R * 0.62], 206, 334,
              fill=(255, 255, 255, 55), width=max(2, SS))
        theta = math.radians(-150.0 + 300.0 * (i / (frames - 1)))
        dx, dy = math.sin(theta), -math.cos(theta)
        x1, y1 = cx + dx * R * 0.16, cy + dy * R * 0.16
        x2, y2 = cx + dx * R * 0.78, cy + dy * R * 0.78
        d.line([(x1, y1), (x2, y2)], fill=rgba(YEL), width=max(5, SS * 3))
        cap = SS * 1.7
        d.ellipse([x2 - cap, y2 - cap, x2 + cap, y2 + cap], fill=rgba(YEL))
        strip.paste(down(im, size, size), (0, i * size))
    return strip


def deck_button(title, state, on, w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([2, 2, w - 3, h - 3], radius=8, fill=(22, 20, 14, 255) if on else (16, 16, 14, 255),
                        outline=rgba(YEL) if on else (90, 74, 28, 255), width=2)
    tracked(d, w / 2, 16, title, font(FONT_MED, 12), rgba(YEL), track=0.8)
    tracked(d, w / 2, h / 2 + 6, state, font(FONT_SEMI, 18), rgba(YEL_HI if on else YEL), track=0.4)
    return im


def engage_button(on, w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([4, 8, w - 5, h - 8], radius=10, fill=(28, 24, 16, 255) if on else (18, 18, 16, 255),
                        outline=rgba(YEL) if on else (110, 90, 30, 255), width=2)
    tracked(d, w / 2, h / 2 - 8, "ON" if on else "OFF", font(FONT_SEMI, 22), rgba(YEL_HI if on else YEL), track=2)
    tracked(d, w / 2, h / 2 + 16, "ENGAGED" if on else "BYPASS", font(FONT_MED, 11), rgba(YEL), track=0.8)
    return im



# ------------------------------------------------------------------------------------------------------------------
# The deck: right of the pedal. Four columns, identical cells, so the Q-Link frames share one top, one bottom, one gap.
# ------------------------------------------------------------------------------------------------------------------
MARGIN = 26                               # wood showing round the deck
GAP = 22                                  # wood between the pedal and the deck


def _pedal_right():
    """The pedal's right-most solid pixel on the screen (its side jack), read off the plate."""
    a = np.asarray(Image.open(os.path.join(CHASSIS, "pedal.png")).convert("RGBA"))[..., 3]
    return int(np.where((a > 200).any(axis=0))[0].max())


PX, PY = _pedal_right() + GAP, MARGIN
PW, PH = W - MARGIN - PX, HT - 2 * MARGIN
# Q-Link frames start 20 px inside the deck (6+ inside its printed border), 8 px apart
QPAD = 5
COL_PITCH = (PW - 40 + 8) // 4
COL_X0 = PX + (PW - (4 * COL_PITCH - 8)) // 2
CELL_W, CELL_H = COL_PITCH - 8 - 2 * QPAD, 114
ROW_Y = [PY + 50 + 122 * i for i in range(4)]
DK = 64
COLS = [
    ("LEVEL", ["Level", "Blend", "Drive", "Engage"]),
    ("TONE", ["Bass", "Mid", "Treble", "Presence"]),
    ("SHIFT", ["Bass Shift", "Mid Shift", "Boost", "Pad"]),
    ("OURS", ["Input", "Tight", "Air", "Width"]),
]
KNOB_PARAMS = {"Level", "Blend", "Treble", "Presence", "Drive", "Mid", "Bass", "Input", "Tight", "Air", "Width"}
NAMES = {"Level": "LEVEL", "Blend": "BLEND", "Drive": "DRIVE", "Bass": "BASS", "Mid": "MID", "Treble": "TREBLE",
         "Presence": "PRESENCE", "Input": "INPUT", "Tight": "TIGHT", "Air": "AIR", "Width": "WIDTH"}


def col_x(c):
    return COL_X0 + QPAD + c * COL_PITCH


def cell_box(c, r):
    return col_x(c), ROW_Y[r], CELL_W, CELL_H


def deck_widgets():
    wg = []
    for c, (_title, params) in enumerate(COLS):
        for r, p in enumerate(params):
            x, y, w, h = cell_box(c, r)
            kind = "knob" if p in KNOB_PARAMS else ("engage" if p == "Engage" else "pill")
            wg.append(dict(kind=kind, param=p, x=x, y=y, w=w, h=h, col=c))
    return wg


def face_widgets():
    wg = []
    for p in FACE_KNOBS:
        x, y = face_origin(p)
        wg.append(dict(kind="face", param=p, x=x, y=y, size=FACE_S))
    for p in LIVE_BTNS:
        x, y, w, h, _rx, _ry = btn_box(p)
        wg.append(dict(kind="ring", param=p, x=x, y=y, w=w, h=h))
    x, y, w, h, _r = lamp_box()
    wg.append(dict(kind="lamp", param="Engage", x=x, y=y, w=w, h=h))
    x, y, w, h = fs_box()
    wg.append(dict(kind="fs", param="Engage", x=x, y=y, w=w, h=h))
    return wg


def column_qrect(col):
    x = col_x(col) - QPAD
    y = ROW_Y[0] - QPAD
    return "%d %d %d %d" % (x, y, CELL_W + 2 * QPAD, ROW_Y[-1] + CELL_H + QPAD - y)


# ------------------------------------------------------------------------------------------------------------------
def knob_def(size, frames):
    w, h = CELL_W, CELL_H
    kx = (w - size) // 2
    ky = 22
    children = [focus_child(w, h),
                entry("knob", "Knob", knob_filmstrip_data("deck_knob.png", frames),
                      "%d %d %d %d" % (kx, ky, size, size), "No", "Show", "Always"),
                entry("value", "Label", label("Value", argb(VAL_COL), 16.0),
                      "%d %d %d %d" % (4, h - 24, w - 8, 20), "No", "Show", "Always")]
    return component_definition(acts(), children, "00000000")


def face_knob_def(name):
    size = FACE_S
    children = [focus_child(size, size),
                entry("knob", "Knob", knob_filmstrip_data("face_%s.png" % slug(name), 127),
                      "0 0 %d %d" % (size, size), "No", "Show", "Always")]
    return component_definition(acts(), children, "00000000")


def build_tui(defs):
    ch = []
    for wd in face_widgets():
        p = wd["param"]
        box = "%d %d %d %d" % (wd["x"], wd["y"], wd.get("w", wd.get("size")), wd.get("h", wd.get("size")))
        if wd["kind"] == "face":
            ch.append(entry(p + " face", "face_" + slug(p), obj(("version", 1), ("handleName", "Data")), box,
                            "Yes", "Hide", "Always", remap=[("Data", H(p))]))
        elif wd["kind"] == "ring":
            ch.append(entry(p + " ring", "Button", button_data("ring_%s_on.png" % slug(p), "ring_%s_off.png" % slug(p), 1, 1),
                            box, "No", "Hide", "Always", remap=[("Data", H(p))]))
        elif wd["kind"] == "lamp":
            ch.append(entry("Engage lamp", "Button", button_data("lamp_on.png", "lamp_off.png", 1, 1),
                            box, "No", "Hide", "Always", remap=[("Data", H("Engage"))]))
        elif wd["kind"] == "fs":
            ch.append(entry("Engage stomp", "Button", button_data("stomp_clear.png", "stomp_clear.png", 1, 1),
                            box, "No", "Hide", "Always", remap=[("Data", H("Engage"))]))
    for wd in deck_widgets():
        p = wd["param"]
        box = "%d %d %d %d" % (wd["x"], wd["y"], wd["w"], wd["h"])
        remap = [("Data", H(p))]
        if wd["kind"] == "knob":
            ch.append(entry(p, "deck_knob", obj(("version", 1), ("handleName", "Data")),
                            box, "Yes", "Hide", "Always", remap=remap))
        elif wd["kind"] == "engage":
            ch.append(entry(p + " key", "Button", button_data("engage_on.png", "engage_off.png", 1, 1),
                            box, "No", "Hide", "Always", remap=remap))
        else:
            ch.append(entry(p + " key", "Button", button_data("pill_%s_on.png" % slug(p), "pill_%s_off.png" % slug(p), 1, 1),
                            box, "No", "Hide", "Always", remap=remap))
    bdefs, bchildren, brects = bent_board.tui_page(bent_spec.SPEC, H)
    defs = dict(defs)
    defs.update(bdefs)
    tabs = [obj(("version", 1), ("tabName", "PEDAL"), ("fnKeyIndex", 0), ("fnKeySubIndex", 0),
                ("componentDefinition", component_definition([], ch, "ff5e4330", bg_image="bg_pedal.png")),
                ("qlinkBoundsData", [column_qrect(c) for c in range(4)])),
            obj(("version", 1), ("tabName", "BENT"), ("fnKeyIndex", 1), ("fnKeySubIndex", 0),
                ("componentDefinition", component_definition([], bchildren, "ff0e0e0d", bg_image="bg_bent.png")),
                ("qlinkBoundsData", brects))]
    replacements = [obj(("key", H(n)), ("value", list(c))) for n, c in CHOICES.items()]
    for n in BOOLS:
        replacements.append(obj(("key", H(n)), ("value", BOOL_TEXT.get(n, ["Off", "On"]))))
    page = obj(("version", 1),
               ("componentDefinitions", obj(("version", 2), ("importFiles", []),
                                            ("localComponentDefinitions",
                                             [obj(("key", k), ("value", v)) for k, v in defs.items()]))),
               ("replacementStrings", replacements),
               ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("tabs", tabs))
    return obj(("pageData", page))


def slug(name):
    return name.lower().replace(" ", "")


def qmap(groups):
    m = {}
    for c, params in enumerate(groups):
        for r, p in enumerate(params):
            if p:
                m[13 + c - 4 * r] = P[p]
    return Obj(("Q-Link %d" % q, m.get(q, -1)) for q in range(1, 17))


def build_qlinks():
    cols = [list(ps) for _t, ps in COLS]
    entries = [obj(("Tab", 1), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap(cols))),
               obj(("Tab", 2), ("SubTab", 1), ("Bank Direction", "Column"),
                   ("Q-Links", qmap(bent_spec.qlink_columns(bent_spec.SPEC))))]
    return obj(("version", 4), ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("Screen Mode Q-Links", obj(("version", 4), ("map", entries))),
               ("Program Mode Q-Links", qmap(cols)))



# ------------------------------------------------------------------------------------------------------------------
DEMO = {"Level": 70, "Blend": 108, "Treble": 64, "Presence": 52, "Drive": 58, "Mid": 60, "Bass": 72,
        "Mid Shift": 0, "Bass Shift": 1, "Boost": 1, "Pad": 0, "Engage": 1,
        "Input": 64, "Tight": 52, "Air": 64, "Width": 0}
DEMO_TEXT = {"Level": "+1.7 dB", "Blend": "85 %", "Treble": "+0.0 dB", "Presence": "41 %", "Drive": "46 %",
             "Mid": "-0.8 dB", "Bass": "+1.5 dB", "Input": "+0.0 dB", "Tight": "124 Hz", "Air": "+0.0 dB", "Width": "0 %"}


def norm_of(p):
    v = DEMO.get(p, 0)
    if p in BOOLS or p in CHOICES:
        return float(v)
    return v / 127.0


def value_slot(w, h):
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=5 * SS, fill=(8, 8, 7, 255), outline=(110, 92, 30, 255), width=SS)
    d.line([(6 * SS, 2 * SS), (w * SS - 6 * SS, 2 * SS)], fill=(0, 0, 0, 200), width=SS * 2)
    return down(big, w, h)


def deck_panel(w, h, seed=9):
    """The deck: the same speckled black enamel as the pedal, a double yellow frame, four screws."""
    rng = np.random.RandomState(seed)
    v = np.linspace(-4, 6, h, dtype=np.float32)[:, None]
    base = 22 + v + rng.normal(0, 3.2, (h, w)) + rng.randint(0, 2, (h, w)) * rng.choice([0, 7, -5], (h, w))
    rgb = np.stack([base + 1.2, base + 0.8, base - 0.8], -1)
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=16, fill=255)
    im.putalpha(m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius=15, outline=(70, 66, 50, 255), width=2)
    d.rounded_rectangle([9, 9, w - 10, h - 10], radius=11, outline=rgba(YEL), width=2)
    for sx, sy in ((20, 20), (w - 20, 20), (20, h - 20), (w - 20, h - 20)):
        screw(d, sx, sy)
    return im


def desk():
    """Behind everything: the butcher-block desk, lit like the pedal (tools/chassis/desk.png, render_pedal.py --desk)."""
    im = Image.open(os.path.join(CHASSIS, "desk.png")).convert("RGBA")
    if im.size != (W, HT):
        raise ValueError("tools/chassis/desk.png must be %dx%d" % (W, HT))
    return im


def lay_panel(im, pan, x, y):
    """Lay the deck on the desk: a tight contact shadow and a wider soft one, thrown right and down like the pedal's."""
    a = pan.getchannel("A")
    for dx, dy, blur, alpha in ((2, 3, 2.5, 150), (7, 10, 13, 115)):
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sh.paste((18, 10, 4, alpha), (x + dx, y + dy), a)
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    im.alpha_composite(pan, (x, y))


def draw_pedal_tab():
    plate = Image.open(os.path.join(CHASSIS, "pedal.png")).convert("RGBA")
    if plate.size != (W, HT):
        raise ValueError("tools/chassis/pedal.png must be %dx%d" % (W, HT))
    bg = desk()
    bg.alpha_composite(plate)                    # before the deck: its shadow must not dim the deck's labels
    lay_panel(bg, deck_panel(PW, PH), PX, PY)
    d = ImageDraw.Draw(bg, "RGBA")
    tracked(d, PX + PW / 2, PY + 26, "THE DECK", font(FONT_SEMI, 17), rgba(YEL), track=3)
    d.line([(PX + 22, PY + 39), (PX + PW - 22, PY + 39)], fill=rgba(YEL, 160), width=1)
    for c, (title, _p) in enumerate(COLS):
        pass
    for wd in deck_widgets():
        if wd["kind"] == "knob":
            tracked(d, wd["x"] + CELL_W / 2, wd["y"] + 12, NAMES[wd["param"]], font(FONT_MED, 12), rgba(YEL), track=0.8)
            bg.alpha_composite(value_slot(CELL_W - 16, 20), (wd["x"] + 8, wd["y"] + CELL_H - 24))
    tracked(d, PX + PW / 2, PY + PH - 24, "OURS   \u00b7   NOT ON THE PEDAL", font(FONT_MED, 12), rgba(YEL), track=1.2)
    return bg


def screw(d, cx, cy):
    d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(16, 16, 14, 255), outline=rgba(YEL), width=2)
    d.line([(cx - 3, cy - 3), (cx + 3, cy + 3)], fill=rgba(YEL), width=2)


def render_preview(bg, assets, qrects=None):
    im = bg.copy()
    d = ImageDraw.Draw(im, "RGBA")
    vf = font(FONT_SEMI, 15)
    for wd in face_widgets():
        p, k = wd["param"], wd["kind"]
        if k == "face":
            im.alpha_composite(frame(assets["face_%s.png" % slug(p)], int(round(norm_of(p) * 126)), 127), (wd["x"], wd["y"]))
        elif k == "ring":
            im.alpha_composite(assets["ring_%s_%s.png" % (slug(p), "on" if DEMO.get(p, 0) else "off")], (wd["x"], wd["y"]))
        elif k == "lamp":
            im.alpha_composite(assets["lamp_on.png" if DEMO["Engage"] else "lamp_off.png"], (wd["x"], wd["y"]))
    for wd in deck_widgets():
        p = wd["param"]
        if wd["kind"] == "knob":
            fi = int(round(norm_of(p) * 126))
            im.alpha_composite(frame(assets["deck_knob.png"], fi, 127), (wd["x"] + (CELL_W - DK) // 2, wd["y"] + 22))
            tracked(d, wd["x"] + CELL_W / 2, wd["y"] + CELL_H - 14, DEMO_TEXT.get(p, ""), vf, rgba(VAL_COL))
        elif wd["kind"] == "engage":
            im.alpha_composite(assets["engage_on.png" if DEMO["Engage"] else "engage_off.png"], (wd["x"], wd["y"]))
        else:
            im.alpha_composite(assets["pill_%s_%s.png" % (slug(p), "on" if DEMO.get(p, 0) else "off")], (wd["x"], wd["y"]))
    if qrects:
        for q in qrects:
            x, y, w, h = map(int, q.split())
            d.rounded_rectangle([x, y, x + w, y + h], radius=8, outline=(255, 196, 48, 255), width=2)
    return im


PILL_STATE = {
    "Mid Shift": ("500 Hz", "1 kHz"),
    "Bass Shift": ("40 Hz", "80 Hz"),
    "Boost": ("-10 dB", "0 dB"),
    "Pad": ("0 dB", "-20 dB"),
}
PILL_TITLE = {"Mid Shift": "MID", "Bass Shift": "BASS", "Boost": "+10", "Pad": "PAD"}


def check_params(path):
    with open(path, encoding="utf-8") as f:
        names = [p["name"] for p in json.load(f)["params"]]
    if names != PARAMS:
        sys.exit("make_skin: parameters are %s, expected %s" % (names, PARAMS))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("--preview")
    ap.add_argument("--marker-font", default="sedgwick")
    a = ap.parse_args()
    if a.marker_font != "sedgwick":
        bent_board.set_marker_font("slopdogz", a.marker_font)
    check_params(a.params)
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)

    print("knobs", flush=True)
    for p in FACE_KNOBS:
        save("face_%s.png" % slug(p), face_pointer_strip(p))
    save("deck_knob.png", knob_strip(DK))
    for p in LIVE_BTNS:
        save("ring_%s_on.png" % slug(p), btn_img(p, True))
        save("ring_%s_off.png" % slug(p), btn_img(p, False))
    save("lamp_on.png", lamp_img(True))
    save("lamp_off.png", lamp_img(False))
    x, y, w, h = fs_box()
    save("stomp_clear.png", Image.new("RGBA", (w, h), (0, 0, 0, 0)))
    for p, (off, on) in PILL_STATE.items():
        x, y, w, h = cell_box(0, 0)
        save("pill_%s_off.png" % slug(p), deck_button(PILL_TITLE[p], off, False, w, h))
        save("pill_%s_on.png" % slug(p), deck_button(PILL_TITLE[p], on, True, w, h))
    save("engage_off.png", engage_button(False, CELL_W, CELL_H))
    save("engage_on.png", engage_button(True, CELL_W, CELL_H))

    print("face", flush=True)
    bg = draw_pedal_tab()
    bg.convert("RGB").save(os.path.join(a.out, "bg_pedal.png"), optimize=True)
    bent = bent_board.render_page(bent_spec.SPEC)
    bent.save(os.path.join(a.out, "bg_bent.png"), optimize=True)
    for n, im in bent_board.make_assets(bent_spec.SPEC).items():
        save(n, im)

    defs = {"deck_knob": knob_def(DK, 127)}
    for p in FACE_KNOBS:
        defs["face_" + slug(p)] = face_knob_def(p)
    tui = build_tui(defs)
    with open(os.path.join(a.out, "TUI.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(tui) + "\n")
    with open(os.path.join(a.out, "Q-Links.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_qlinks()) + "\n")

    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        render_preview(bg, assets, [column_qrect(c) for c in range(4)]).convert("RGB").save(
            os.path.join(a.preview, "Growlz - PEDAL.png"))
        render_preview(bg, assets, None).convert("RGB").save(os.path.join(a.preview, "Growlz - PEDAL (clean).png"))
        bb = bent.convert("RGBA") if bent.mode != "RGBA" else bent
        bb.convert("RGB").save(os.path.join(a.preview, "Growlz - BENT (clean).png"))
        print("preview", a.preview, flush=True)
    total = sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), total / 1024))


if __name__ == "__main__":
    main()
