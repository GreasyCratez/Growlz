// growlz_map.h - knob curves, the factory programs, and the block of settings the engine reads.
//
// SPDX-License-Identifier: MIT
//
// Knobs are 0..127, the family's dial. This pedal has no MIDI of its own; the numbers are ours.
// 64 is noon on a bipolar knob (flat EQ, unity level, unity input, the stock speaker air).

#pragma once

#include "growlz_params.h"

#include <array>
#include <cmath>

namespace grz {

struct Settings
{
    float level = 64.f, blend = 127.f, treble = 64.f, presence = 46.f, drive = 52.f;
    float mid = 64.f, bass = 64.f;
    bool mid1k = false, bass80 = true, boost = true, pad = false, engage = true;
    float input = 64.f, tight = 52.f, air = 64.f, width = 0.f;
    float bias = 0.f, sag = 0.f, bark = 0.f, leak = 0.f, wow = 0.f, rasp = 0.f;
    int route = 0;                              // 0 stock (EQ after the blend), 1 pre, 2 both
    bool bend = false;
};

inline float clamp01(float x) { return x < 0.f ? 0.f : (x > 1.f ? 1.f : x); }
inline float u01(float v) { return clamp01(v / 127.f); }

// +-18 dB, 64 = 0. Noon on the Level knob is unity.
inline float levelDb(float v) { return (v - 64.f) * (18.f / 64.f); }
// Active EQ, +-12 dB, 64 = flat. The manual's figure.
inline float eqDb(float v) { return (v - 64.f) * (12.f / 64.f); }
inline float inputDb(float v) { return (v - 64.f) * (12.f / 64.f); }
// Ours: a gentle shelf after the speaker, +-6 dB, 64 = the pedal.
inline float airDb(float v) { return (v - 64.f) * (6.f / 64.f); }

// How much of the fundamental skips the clipper. 52 ≈ 124 Hz, the stock voice.
inline float tightHz(float v) { return 46.f + u01(v) * 190.f; }

// Highs into the tube. 0 on the knob is already a little in, so the bottom of Drive is warm, not a bypass.
inline float driveGain(float v)
{
    return 0.55f * std::exp(u01(v) * 3.05f);
}

inline Settings toSettings(const float* v)
{
    Settings s;
    s.level = v[kLevel]; s.blend = v[kBlend]; s.treble = v[kTreble]; s.presence = v[kPresence];
    s.drive = v[kDrive]; s.mid = v[kMid]; s.bass = v[kBass];
    s.mid1k = v[kMidShift] >= 0.5f; s.bass80 = v[kBassShift] >= 0.5f;
    s.boost = v[kBoost] >= 0.5f; s.pad = v[kPad] >= 0.5f; s.engage = v[kEngage] >= 0.5f;
    s.input = v[kInput]; s.tight = v[kTight]; s.air = v[kAir]; s.width = v[kWidth];
    s.bias = v[kBBias]; s.sag = v[kBSag]; s.bark = v[kBBark]; s.leak = v[kBLeak];
    s.wow = v[kBWow]; s.rasp = v[kBRasp];
    s.route = (int)std::lround(v[kBRoute]);
    if (s.route < 0) s.route = 0;
    if (s.route > 2) s.route = 2;
    s.bend = v[kBend] >= 0.5f;
    return s;
}

// Defaults. Blend at the top (the manual: most of the time you want all of the amp voice), Drive and
// Presence a little under noon, EQ flat, bass shelf at 80 Hz, mid at 500 Hz, the 1/4" boost in, the pad out.
constexpr float kDef[kNumParams] = {
    64.f,                                   // level
    127.f, 64.f, 46.f, 52.f,                // blend, treble, presence, drive
    64.f, 64.f,                             // mid, bass
    0.f, 1.f, 1.f, 0.f, 1.f,                // mid shift, bass shift, boost, pad, engage
    64.f, 52.f, 64.f, 0.f,                  // input, tight, air, width
    0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f // bias sag bark leak wow rasp route bend
};

struct ProgDef
{
    const char* name;
    int n;
    int idx[10];
    float val[10];
};

// eq(dB) helper is not constexpr-friendly enough to bother; the numbers below are 64 + dB * (64/12).
// +1 dB = 69.3, +2 = 74.7, +3 = 80, +4 = 85.3, +5 = 90.7, +6 = 96, -1 = 58.7, -2 = 53.3, -3 = 48, -4 = 42.7, -5 = 37.3, -6 = 32.

inline const ProgDef* programs(int& count)
{
    static const ProgDef kP[] = {
        { "Init", 0, {}, {} },
        // Wide and almost clean. The low shelf reaches down (40 Hz) for a 5-string.
        { "Full Range", 6, { kDrive, kPresence, kBlend, kBassShift, kTreble, kLevel },
          { 26.f, 20.f, 108.f, 0.f, 72.f, 66.f } },
        // The big tube stack: a little bass, a little 500 Hz, drive just past noon.
        { "Vintage Stack", 6, { kDrive, kPresence, kBass, kMid, kTreble, kLevel },
          { 60.f, 40.f, 78.f, 74.f, 58.f, 62.f } },
        // Brighter, less hair, the mid up at 1 kHz and pulled back.
        { "Bright Combo", 7, { kDrive, kPresence, kBass, kMid, kTreble, kMidShift, kLevel },
          { 34.f, 74.f, 70.f, 46.f, 88.f, 1.f, 64.f } },
        // Heavy and round. Bass shelf down at 40 Hz, presence kept low so the top stays smooth.
        { "Fat Tube", 7, { kDrive, kPresence, kBass, kMid, kTreble, kBassShift, kLevel },
          { 70.f, 22.f, 92.f, 80.f, 52.f, 0.f, 58.f } },
        // Tight lows, a scooped 500 Hz, treble and presence up for the click.
        { "Slap", 8, { kDrive, kPresence, kBlend, kBass, kMid, kTreble, kLevel, kAir },
          { 22.f, 84.f, 100.f, 76.f, 40.f, 94.f, 62.f, 74.f } },
        // Mids forward at 1 kHz, a singing top, the fundamental left alone.
        { "Fretless", 6, { kDrive, kPresence, kMid, kMidShift, kTreble, kLevel },
          { 50.f, 64.f, 92.f, 1.f, 76.f, 60.f } },
        // Pushed and mid-forward. The rock setting, without anybody's name on it.
        { "Kings Town", 6, { kDrive, kPresence, kBass, kMid, kMidShift, kLevel },
          { 82.f, 76.f, 76.f, 86.f, 1.f, 54.f } },
        // Low and slow. Bass up at 40 Hz, mids pulled down, blend opened a little toward the string.
        { "Dub Low", 7, { kDrive, kPresence, kBlend, kBass, kMid, kBassShift, kLevel },
          { 32.f, 16.f, 78.f, 100.f, 36.f, 0.f, 66.f } },
        // Mostly the string, a little of the amp. What the manual suggests for a piezo.
        { "Piezo", 6, { kBlend, kDrive, kPresence, kMid, kMidShift, kLevel },
          { 36.f, 18.f, 14.f, 74.f, 1.f, 66.f } },
        // Clean, glassy, a hint of 1 kHz and air. For a hot active bass, so Drive stays low.
        { "Active Glass", 7, { kDrive, kPresence, kBass, kMid, kMidShift, kTreble, kLevel },
          { 16.f, 56.f, 54.f, 76.f, 1.f, 86.f, 64.f } },
        // The other end of the knob.
        { "Gnarly", 6, { kDrive, kPresence, kBass, kTreble, kMid, kLevel },
          { 112.f, 96.f, 76.f, 44.f, 70.f, 54.f } },
        { "Bent: Starved", 5, { kBend, kBSag, kBBias, kDrive, kLevel },
          { 1.f, 96.f, 48.f, 72.f, 70.f } },
        { "Bent: Cab Cry", 4, { kBend, kBBark, kDrive, kLevel },
          { 1.f, 88.f, 64.f, 56.f } },
        { "Bent: Leaky", 5, { kBend, kBLeak, kBRasp, kDrive, kLevel },
          { 1.f, 72.f, 40.f, 84.f, 50.f } },
        { "Bent: Pre Stack", 5, { kBend, kBRoute, kBass, kDrive, kLevel },
          { 1.f, 1.f, 100.f, 66.f, 52.f } },
    };
    count = (int)(sizeof kP / sizeof kP[0]);
    return kP;
}

inline void programValues(const ProgDef& p, float* v)
{
    for (int i = 0; i < kNumParams; ++i) v[i] = kDef[i];
    for (int i = 0; i < p.n; ++i) v[p.idx[i]] = p.val[i];
}

}  // namespace grz
