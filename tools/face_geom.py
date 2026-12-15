"""Growlz face geometry, shared by the painter (face_paint.py) and the 3D bake (render_pedal.py). No dependencies.

Face units: 832 wide x 600 tall, origin top left (the same numbers the flat 0.1.0 plate used, laid out from the
reference photo in briefs/Growlz-ref, never shipped): the black die-cast bass preamp seen straight down.
Model space (Blender): inches, x to the right, y to the back (top of the pedal), z up, origin under the box's centre.
"""
FW, FH = 832, 600
PED_W = 4.80                         # inches across
PED_L = PED_W * FH / FW              # 3.46 long
PED_H = 1.45                         # box height
UNIT = PED_W / FW                    # inches per face unit

XS = [116, 258, 399, 541, 682]
TOP_Y, MID_Y = 122, 252
KNOBS = {"Level": (XS[0], TOP_Y), "Blend": (XS[1], TOP_Y), "Treble": (XS[2], TOP_Y), "Presence": (XS[3], TOP_Y),
         "Drive": (XS[4], TOP_Y), "Mid": (XS[1], MID_Y), "Bass": (XS[3], MID_Y)}
KNOB_R = 33                          # the knob's foot radius, face units
SW_Y = 356
BUTTONS = {"Boost": (172, 268), "Pad": (172, SW_Y), "Mid Shift": (XS[1], SW_Y), "Bass Shift": (XS[3], SW_Y),
           "Phantom": (76, SW_Y)}  # Phantom is printed hardware, not a control
BTN_R = 15
LED = (574, 326)
LED_R = 11
FS = (724, 508)                      # footswitch
SCREWS = [(28, 28), (FW - 28, 28), (28, FH - 28), (FW - 28, FH - 28)]
JACKS = {"IN": (1, 150), "THRU": (1, 330), "OUT": (-1, 168)}      # side (+1 right wall), face units from the top


def model_xy(u, v):
    """Face units -> model x, y."""
    return (u - FW / 2.0) * UNIT, (FH / 2.0 - v) * UNIT
