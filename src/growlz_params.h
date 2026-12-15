// growlz_params.h - Growlz parameter order.
//
// SPDX-License-Identifier: MIT
//
// PARAMETER ORDER IS FROZEN once released. Only ever append.
//
// 0 is Level: the host nudges parameter 0 on every load, and Level is only a volume.
// 1..11 are the face, left to right and top to bottom, the way the black box is printed.
// 12..15 are ours (the deck column marked OURS).
// 16..23 are the BENT page. Plugin-only. Inert while Bend is down.

#pragma once

namespace grz {

enum P
{
    kLevel = 0,                                 // output volume. 64 = 0 dB. No side effects.
    // --- the face, top row then the two lower knobs then the switches -----------------------------------------
    kBlend,                                     // 0 = direct (EQ and Level still on), 127 = full amp voice
    kTreble,                                    // active high shelf, 64 = flat, +-12 dB. After the clipper.
    kPresence,                                  // upper harmonics and attack, into the clipper. 0 = smooth.
    kDrive,                                     // input sensitivity and how hard the amp voice is pushed
    kMid,                                       // active mid peak, 64 = flat, +-12 dB
    kBass,                                      // active low shelf, 64 = flat, +-12 dB
    kMidShift,                                  // off = 500 Hz (the up position), on = 1 kHz
    kBassShift,                                 // off = 40 Hz (the up position), on = 80 Hz
    kBoost,                                     // the 1/4" level law: on = 0 dB, off = -10 dB
    kPad,                                       // the XLR pad: on = -20 dB. Stacks with Boost on our one output.
    kEngage,                                    // footswitch. Off = the input, untouched.
    // --- ours, on the deck ------------------------------------------------------------------------------------
    kInput,                                     // trim in front of the whole pedal, 64 = 0 dB
    kTight,                                     // how much of the low end skips the clipper
    kAir,                                       // shelf after the speaker voice, 64 = the pedal
    kWidth,                                     // stereo spread, 0 = the pedal (dual mono)
    // --- BENT -------------------------------------------------------------------------------------------------
    kBBias,                                     // extra DC on the tube grid
    kBSag,                                      // the rail droops after a hard hit
    kBBark,                                     // the speaker cone rings
    kBLeak,                                     // a little of the clipper fed back into itself
    kBWow,                                      // the coupling cap wanders
    kBRasp,                                     // a diode across the presence node
    kBRoute,                                    // Stock / Pre / Both: where the tone stack sits
    kBend,                                      // master. Down = the stock pedal, bit for bit.
    kNumParams
};

}  // namespace grz
