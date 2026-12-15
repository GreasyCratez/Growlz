"""bent_spec.py - Growlz's BENT page. The bass-preamp board after a circuit bender got to it.

Drawn by tools/bent_board.py (the family's shared board). This file only says what is on Growlz's board.

The board: a 9 V battery (BT1), the input buffer (U1), the drive stage (U2) with its clip diodes, the tone stack (U4),
the speaker-voice stage (U5), the output amp (U6) and the coupling cap the low end leans on. The bends:
  BIAS    a pot across the grid resistor                         -> the tube's idle point walks
  SAG     a tired battery clipped across the rail               -> the rail droops after a hard hit
  BARK    a cap bodged across the speaker stage                 -> the cone rings
  LEAK    a resistor from the clipper back to its input         -> it feeds on itself
  WOW     a finger on the coupling cap                          -> the low corner wanders
  RASP    a diode bodged on the presence node                   -> the top grits up
  ROUTE   three jumpers on the tone stack                       -> Stock / Pre / Both
  BEND    the toggle that switches all of it in (down = the stock preamp)
Charcoal solder mask, a speaker whose dust cap is a record, REV GC-77.

Q-Links in columns: Bias, Sag, Bark, Leak | Wow, Rasp, Route, BEND.
"""

import bent_board as bb

bb.MASKS.setdefault("charcoal", dict(
    sub=(22, 20, 16), pour=(92, 74, 28), hi=(140, 112, 42), hi2=(176, 146, 64),
    hatch=(120, 96, 36), panel=(14, 12, 10), line=(236, 214, 150),
    dim=(190, 170, 120), edge=(8, 7, 6), bevel=(70, 56, 24)))


def _speaker_mask(kind, x, y, s=1.0):
    """A speaker cabinet whose cone is a record, knocked out of the copper."""
    if kind != "speaker record":
        return _mascot_mask(kind, x, y, s)
    from PIL import Image, ImageDraw
    m = Image.new("L", (bb.W * bb.K, bb.H * bb.K), 0)
    d = ImageDraw.Draw(m)

    def T(px, py):
        return (x + px * s, y + py * s)

    def ell(cx, cy, rx, ry, fill=255):
        a, b = T(cx - rx, cy - ry), T(cx + rx, cy + ry)
        d.ellipse([bb.P(a[0]), bb.P(a[1]), bb.P(b[0]), bb.P(b[1])], fill=fill)

    def poly(points, fill=255):
        d.polygon(bb.pts([T(*q) for q in points]), fill=fill)

    poly([(-20, -10), (250, -10), (250, 210), (-20, 210)])          # the cab
    for k in range(4):                                               # grille slats, knocked back out
        poly([(-8, 8 + k * 48), (238, 8 + k * 48), (238, 22 + k * 48), (-8, 22 + k * 48)], 0)
    ell(110, 96, 78, 78)                                             # the cone
    ell(110, 96, 62, 62, 0)
    ell(110, 96, 46, 46)
    ell(110, 96, 34, 34, 0)
    ell(110, 96, 22, 22)                                             # the record label
    ell(110, 96, 5, 5, 0)                                            # the spindle
    poly([(168, 150), (214, 150), (214, 196), (168, 196)])           # a crate beside the cab
    for k in range(3):
        poly([(174, 160 + k * 12), (208, 160 + k * 12), (208, 164 + k * 12), (174, 164 + k * 12)], 0)
    return m, [], []


_mascot_mask = bb.mascot_mask
bb.mascot_mask = _speaker_mask

COL_X = (40, 962)
ROW_Y = (44, 186, 328, 470)


def _slot_box(row, col):
    return COL_X[row], ROW_Y[col], bb.SLOT_W, bb.SLOT_H


def _qlink_rects():
    return ["%d %d %d %d" % (x - 6, ROW_Y[0] - 6, bb.SLOT_W + 12, ROW_Y[3] + bb.SLOT_H - ROW_Y[0] + 12) for x in COL_X]


bb.slot_box = _slot_box
bb.qlink_rects = _qlink_rects
bb.SLOT_X = list(COL_X)


def qlink_columns(spec):
    return [[c["param"] for c in spec["top"]], [c["param"] for c in spec["bottom"]]]


LPAD = bb.SLOT_W + 14
RPAD = -14


def lpad(k):
    return (COL_X[0] + LPAD, ROW_Y[k] + bb.SLOT_H + 14)


def rpad(k):
    return (COL_X[1] + RPAD, ROW_Y[k] - 14)


BT1 = (430, 70)
U1 = (700, 108)
U2 = (690, 250)
D12 = (860, 250)
U4 = (560, 390)
U5 = (780, 430)
C9 = (700, 520)
U6 = (900, 130)
JMP = (860, 500)


def parts(d, lyr):
    _ = lyr
    bb.battery_9v(d, BT1[0], BT1[1], 150, 84)
    bb.silk_text(d, (BT1[0], BT1[1] - 30), "BT1", 13)
    bb.dip(d, U1[0], U1[1], 8, 100, 42, ["BUFFER", "IN"], print_size=13)
    bb.silk_text(d, (U1[0] - 78, U1[1] - 36), "U1", 14)
    bb.dip(d, U2[0], U2[1], 8, 110, 44, ["DRIVE", "TUBE"], print_size=13)
    bb.silk_text(d, (U2[0] - 86, U2[1] - 40), "U2", 14)
    bb.glass_diode(d, D12[0], D12[1] - 14, (214, 176, 64), (20, 16, 8))
    bb.glass_diode(d, D12[0], D12[1] + 14, (214, 176, 64), (20, 16, 8))
    bb.silk_text(d, (D12[0] + 36, D12[1] - 22), "D1", 13)
    bb.silk_text(d, (D12[0] + 36, D12[1] + 6), "D2", 13)
    bb.dip(d, U4[0], U4[1], 8, 100, 42, ["TONE", "STACK"], print_size=13)
    bb.silk_text(d, (U4[0] - 74, U4[1] - 36), "U4", 14)
    bb.dip(d, U5[0], U5[1], 8, 110, 44, ["SPEAKER", "VOICE"], print_size=12)
    bb.silk_text(d, (U5[0] - 86, U5[1] - 40), "U5", 14)
    bb.electrolytic(d, C9[0], C9[1], 20, "")
    bb.silk_text(d, (C9[0] + 40, C9[1] - 8), "C9", 13)
    bb.dip(d, U6[0], U6[1], 8, 90, 38, ["OUT", "DI"], print_size=13)
    bb.silk_text(d, (U6[0] + 54, U6[1] - 6), "U6", 14)
    for k in range(3):
        bb.silk_rect(d, (JMP[0] - 30 + k * 34 - 12, JMP[1] - 10, JMP[0] - 30 + k * 34 + 12, JMP[1] + 10), r=3)
    bb.silk_text(d, (JMP[0] - 56, JMP[1] + 16), "JP1  STOCK PRE BOTH", 12)
    bb.led(d, 960, 360, 9, (230, 48, 64))
    bb.silk_text(d, (940, 378), "LED", 12)


SPEC = dict(
    mask="charcoal",
    title="GROWLZ",
    rev="REV GC-77",
    mascot=("speaker record", 300, 300, 0.46),
    seed=76,
    top=[
        dict(kind="knob", param="Bias", name="Bias", pad_dx=LPAD, to=(U2[0] - 20, U2[1] - 10),
             path=bb.route_hv(lpad(0), (U2[0] - 20, U2[1] - 10))),
        dict(kind="knob", param="Sag", name="Sag", pad_dx=LPAD, to=(BT1[0] + 20, BT1[1] + 90),
             path=bb.route_hv(lpad(1), (BT1[0] + 20, BT1[1] + 90))),
        dict(kind="knob", param="Bark", name="Bark", pad_dx=LPAD, to=(U5[0] - 10, U5[1] - 8),
             path=bb.route_hv(lpad(2), (U5[0] - 10, U5[1] - 8))),
        dict(kind="knob", param="Leak", name="Leak", pad_dx=LPAD, to=(D12[0] - 30, D12[1] + 8),
             path=bb.route_hv(lpad(3), (D12[0] - 30, D12[1] + 8))),
    ],
    bottom=[
        dict(kind="knob", param="Wow", name="Wow", pad_dx=RPAD, to=(C9[0] + 16, C9[1]),
             path=bb.route_hv(rpad(0), (C9[0] + 16, C9[1]))),
        dict(kind="knob", param="Rasp", name="Rasp", pad_dx=RPAD, to=(U6[0] - 20, U6[1] + 10),
             path=bb.route_hv(rpad(1), (U6[0] - 20, U6[1] + 10))),
        dict(kind="seg", param="Route", name="Route", options=["Stock", "Pre", "Both"]),
        dict(kind="toggle", param="Bend", name="BEND"),
    ],
    traces=[
        [(BT1[0] + 150, BT1[1] + 40), (U1[0] - 56, U1[1])],
        [(U1[0] + 56, U1[1] + 8), (U2[0] - 56, U2[1] - 8)],
        [(U2[0] + 56, U2[1]), (D12[0] - 40, D12[1])],
        [(D12[0] + 20, D12[1] + 20), (U4[0] + 40, U4[1] - 16)],
        [(U4[0] + 50, U4[1] + 10), (U5[0] - 56, U5[1])],
        [(U5[0] + 56, U5[1]), (U6[0] - 46, U6[1] + 16)],
        [(U4[0] + 20, U4[1] + 24), (C9[0] - 16, C9[1])],
    ],
    parts=parts,
    tape=[(620, 300, 64, 18, -6, 76)],
    wires=[
        ((BT1[0] + 70, BT1[1] + 84), (520, 180), (600, 150), (U1[0] - 40, U1[1] + 16), (230, 190, 40)),
        ((D12[0] + 8, D12[1] - 8), (820, 180), (760, 160), (U2[0] + 30, U2[1] - 20), (210, 50, 40)),
        ((U5[0] + 20, U5[1] + 24), (860, 500), (900, 470), (U6[0] - 10, U6[1] + 20), (60, 150, 220)),
    ],
    leads=[((C9[0] - 10, C9[1] + 8), (U4[0] + 10, U4[1] + 20), 18, 150, (210, 40, 40), 76)],
    glue=[(C9[0], C9[1], 34, 26)],
    kapton=[(U5[0] + 8, U5[1] + 28, 64, 14, 4, 76)],
    sticker=(1188, 400),
    notes=[
        (560, 48, "grid pot", 16, -2),
        (500, 188, "tired battery", 16, 1),
        (470, 455, "cone cry", 16, -2),
        (800, 188, "feeds itself", 16, 1),
        (860, 58, "grit the top", 16, 2),
    ],
    arrows=[[(980, 540), (1020, 530), (1060, 520)]],
    skulls=[(1140, 100, 9)],
    stars=[(360, 140), (420, 420)],
    tag=(500, 300),
    legend=(360, 548),
)
