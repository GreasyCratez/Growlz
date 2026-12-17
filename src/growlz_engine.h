// growlz_engine.h - the bass preamp.
//
// SPDX-License-Identifier: MIT
//
// Our reading of the v2 owner's manual (the black box with the yellow trace diagram), not a trace of its circuit.
// The manual is specific about three things, and the signal follows them:
//
//   * Blend at the bottom bypasses the amp voice. Bass, Mid, Treble and Level stay in the path. Drive and
//     Presence do not. Presence clips the top of the note on its own and mixes that back in (upper harmonics
//     and attack). Treble is a shelf after the clipper, so it changes the amount of highs, not the harmonics.
//   * The speaker voice is part of the amp, not a switch. The manual asks for a smooth multiply-miked cabinet:
//     no deep notches. Ours is a gentle low bump, a soft top roll-off, and a high shelf that darkens the fizz.
//   * A harder hit drives it harder. The clipper is a soft tube, not a gate. Loud notes grind, quiet notes stay.
//
// Inside the amp voice the fundamental takes a side road around the clipper (Tight sets the corner, stock is
// about 124 Hz) so a low note stays a low note while the harmonics pick up the growl. That is the whole trick.
//
//   input trim
//     -> (bend Route Pre / Both: the tone stack, or half of it)
//     -> split: lows around the clipper, highs through it
//          highs: Drive -> a fixed mid push -> Presence (a parallel exciter) -> tube (bias) -> tube compress
//                 -> undo part of the mid push -> undo part of Presence
//     -> speaker voice -> Air (ours, flat at noon)
//     -> Blend with the direct signal
//     -> Bass, Mid, Treble (unless Route already used them)
//     -> Level, the +10 law, the -20 pad
//     -> Width (ours, 0 = dual mono)
//     -> footswitch crossfade back to the untouched input
//
// Bend down ignores every bend, including Route. The stock path does not read those knobs.

#pragma once

#include "growlz_map.h"

#include "dsp/biquad.h"
#include "dsp/math.h"
#include "dsp/smoother.h"

#include <algorithm>
#include <cmath>

namespace grz {

inline float tubeGrid(float x, float bias)
{
    // Soft, asymmetric, unity gain for a small wiggle around the bias. Even harmonics, then a ceiling.
    const float b = bias;
    const float v = x + b;
    const float y = v / (1.f + std::fabs(v));
    const float y0 = b / (1.f + std::fabs(b));
    const float denom = (1.f + std::fabs(b)) * (1.f + std::fabs(b));
    return (y - y0) * denom;
}

inline float tubePower(float x)
{
    return x / (1.f + 0.42f * std::fabs(x));
}

inline float guard(float x)
{
    const float a = std::fabs(x);
    if (a <= 1.08f) return x;
    const float o = a - 1.08f;
    return std::copysign(1.08f + 0.14f * o / (1.f + o), x);
}

struct Pole
{
    float z = 0.f, a = 0.f;
    void setHz(float sr, float hz)
    {
        if (hz < 8.f) hz = 8.f;
        float c = 1.f - std::exp(-2.f * 3.14159265f * hz / sr);
        if (c < 0.f) c = 0.f;
        if (c > 1.f) c = 1.f;
        a = c;
    }
    float lp(float x) { z += a * (x - z); return z; }
    void reset() { z = 0.f; }
};

class Engine
{
public:
    void prepare(float sampleRate)
    {
        sr_ = sampleRate > 1000.f ? sampleRate : 48000.f;
        driveSm_.setTime(12.f, sr_);
        blendSm_.setTime(10.f, sr_);
        inSm_.setTime(15.f, sr_);
        outSm_.setTime(15.f, sr_);
        engageSm_.setTime(6.f, sr_);
        widthSm_.setTime(20.f, sr_);
        delayN_ = (int)(0.0065f * sr_);
        if (delayN_ < 8) delayN_ = 8;
        if (delayN_ > kCap - 2) delayN_ = kCap - 2;
        const float sr = sr_;
        for (Chan& c : ch_)
        {
            c.preMid.setCoeffs(mpc::dsp::BiquadCoeffs::peak(sr, 760.f, 0.62f, 4.2f));
            c.deMid.setCoeffs(mpc::dsp::BiquadCoeffs::peak(sr, 760.f, 0.62f, -2.0f));
            c.presIn.setCoeffs(mpc::dsp::BiquadCoeffs::highpass(sr, 1500.f, 0.70f));
            c.dc.setCoeffs(mpc::dsp::BiquadCoeffs::highpass(sr, 18.f, 0.707f));
            c.cabHp.setCoeffs(mpc::dsp::BiquadCoeffs::highpass(sr, 28.f, 0.70f));
            c.cabLow.setCoeffs(mpc::dsp::BiquadCoeffs::peak(sr, 102.f, 0.90f, 1.6f));
            c.cabDark.setCoeffs(mpc::dsp::BiquadCoeffs::highShelf(sr, 3400.f, 0.70f, -2.2f));
            c.cabLp.setCoeffs(mpc::dsp::BiquadCoeffs::lowpass(sr, 5400.f, 0.58f));
        }
        reset();
    }

    void reset()
    {
        for (Chan& c : ch_) c.reset();
        for (int i = 0; i < kCap; ++i) dL_[i] = dR_[i] = 0.f;
        dw_ = 0;
        wowPhase_ = 0.f;
        envL_ = envR_ = 0.f;
        presSm_ = -99.f;
        bassSm_ = midSm_ = trebSm_ = airSm_ = tightSm_ = -99.f;
        needSnap_ = true;
    }

    void set(const Settings& s) { s_ = s; }

    void process(const float* inL, const float* inR, float* outL, float* outR, int n)
    {
        if (inL == nullptr || outL == nullptr || n <= 0) return;
        if (inR == nullptr) inR = inL;
        if (outR == nullptr) outR = outL;

        const bool bend = s_.bend;
        const int route = bend ? s_.route : 0;
        const bool preEq = route != 0;
        const bool postEq = route != 1;
        const float eqScale = route == 2 ? 0.5f : 1.f;

        const float driveT = driveGain(s_.drive);
        const float makeup = 1.f / (1.f + 0.20f * (driveT - 0.55f));
        const float pres = u01(s_.presence);
        const float blendT = u01(s_.blend);
        const float inG = mpc::dsp::dbToGain(inputDb(s_.input));
        float outDb = levelDb(s_.level);
        if (!s_.boost) outDb -= 10.f;
        if (s_.pad) outDb -= 20.f;
        const float outG = mpc::dsp::dbToGain(outDb);
        const float widthT = u01(s_.width);
        const float engageT = s_.engage ? 1.f : 0.f;

        driveSm_.setTarget(driveT);
        blendSm_.setTarget(blendT);
        inSm_.setTarget(inG);
        outSm_.setTarget(outG);
        widthSm_.setTarget(widthT);
        engageSm_.setTarget(engageT);
        if (needSnap_)
        {
            driveSm_.snap(driveT); blendSm_.snap(blendT); inSm_.snap(inG); outSm_.snap(outG);
            widthSm_.snap(widthT); engageSm_.snap(engageT);
            presSm_ = pres; bassSm_ = eqDb(s_.bass); midSm_ = eqDb(s_.mid); trebSm_ = eqDb(s_.treble);
            airSm_ = airDb(s_.air); tightSm_ = tightHz(s_.tight);
            needSnap_ = false;
        }

        // Block-rate glide for the filters. A knob lands over a few blocks; the shelves do not zipper.
        const float g = 0.45f;
        presSm_ += (pres - presSm_) * g;
        bassSm_ += (eqDb(s_.bass) - bassSm_) * g;
        midSm_ += (eqDb(s_.mid) - midSm_) * g;
        trebSm_ += (eqDb(s_.treble) - trebSm_) * g;
        airSm_ += (airDb(s_.air) - airSm_) * g;
        tightSm_ += (tightHz(s_.tight) - tightSm_) * g;

        float splitHz = tightSm_;
        if (bend && s_.wow > 0.5f)
        {
            wowPhase_ += (0.42f / sr_) * (float)n;
            if (wowPhase_ >= 1.f) wowPhase_ -= 1.f;
            const float tri = wowPhase_ < 0.5f ? (wowPhase_ * 4.f - 1.f) : (3.f - wowPhase_ * 4.f);
            splitHz *= 1.f + u01(s_.wow) * 0.42f * tri;
        }
        if (splitHz < 20.f) splitHz = 20.f;
        if (splitHz > 400.f) splitHz = 400.f;

        const float bassHz = s_.bass80 ? 80.f : 40.f;
        const float midHz = s_.mid1k ? 1000.f : 500.f;
        const float bDb = bassSm_ * eqScale;
        const float mDb = midSm_ * eqScale;
        const float tDb = trebSm_ * eqScale;
        const float postDb = -presSm_ * 2.4f;
        const float barkDb = bend ? u01(s_.bark) * 11.f : 0.f;
        const float bias = 0.10f + (bend ? u01(s_.bias) * 0.62f : 0.f);
        const float leak = bend ? u01(s_.leak) * 0.28f : 0.f;
        const float rasp = bend ? u01(s_.rasp) : 0.f;
        const float sagK = bend ? u01(s_.sag) : 0.f;

        auto shelf = [&](bool low, float hz, float db) {
            if (std::fabs(db) < 0.04f) return mpc::dsp::BiquadCoeffs::identity();
            return low ? mpc::dsp::BiquadCoeffs::lowShelf(sr_, hz, 0.70f, db)
                       : mpc::dsp::BiquadCoeffs::highShelf(sr_, hz, 0.70f, db);
        };
        auto peak = [&](float hz, float q, float db) {
            if (std::fabs(db) < 0.04f) return mpc::dsp::BiquadCoeffs::identity();
            return mpc::dsp::BiquadCoeffs::peak(sr_, hz, q, db);
        };

        const mpc::dsp::BiquadCoeffs cBass = shelf(true, bassHz, postEq ? bDb : 0.f);
        const mpc::dsp::BiquadCoeffs cMid = peak(midHz, 0.85f, postEq ? mDb : 0.f);
        const mpc::dsp::BiquadCoeffs cTre = shelf(false, 3200.f, postEq ? tDb : 0.f);
        const mpc::dsp::BiquadCoeffs pBass = shelf(true, bassHz, preEq ? bDb : 0.f);
        const mpc::dsp::BiquadCoeffs pMid = peak(midHz, 0.85f, preEq ? mDb : 0.f);
        const mpc::dsp::BiquadCoeffs pTre = shelf(false, 3200.f, preEq ? tDb : 0.f);
        const mpc::dsp::BiquadCoeffs cPresOut = shelf(false, 5200.f, postDb);
        const mpc::dsp::BiquadCoeffs cAir = shelf(false, 4200.f, airSm_);
        const mpc::dsp::BiquadCoeffs cBark = peak(1900.f, 2.4f, barkDb);

        for (Chan& c : ch_)
        {
            c.split.setHz(sr_, splitHz);
            c.presOut.setCoeffs(cPresOut);
            c.air.setCoeffs(cAir); c.bark.setCoeffs(cBark);
            c.preBass.setCoeffs(pBass); c.preMidEq.setCoeffs(pMid); c.preTreble.setCoeffs(pTre);
            c.postBass.setCoeffs(cBass); c.postMidEq.setCoeffs(cMid); c.postTreble.setCoeffs(cTre);
        }

        for (int i = 0; i < n; ++i)
        {
            const float drive = driveSm_.process();
            const float blend = blendSm_.process();
            const float inGNow = inSm_.process();
            const float outGNow = outSm_.process();
            const float width = widthSm_.process();
            const float engage = engageSm_.process();
            const float mk = makeup;

            const float rawL = inL[i], rawR = inR[i];
            const float wetL = voice(ch_[0], envL_, rawL * inGNow, drive, mk, blend, presSm_, bias, leak, rasp, sagK, preEq, postEq, barkDb);
            const float wetR = voice(ch_[1], envR_, rawR * inGNow, drive, mk, blend, presSm_, bias, leak, rasp, sagK, preEq, postEq, barkDb);

            int rd = dw_ - delayN_;
            if (rd < 0) rd += kCap;
            const float delL = dL_[rd], delR = dR_[rd];
            dL_[dw_] = wetL; dR_[dw_] = wetR;
            dw_ = dw_ + 1;
            if (dw_ >= kCap) dw_ = 0;

            const float w = width * 0.40f;
            // Cross-feed (stereo input) plus an opposite-polarity side signal built from the 6.5 ms
            // delayed mid (works on a mono input too: L gets +side, R gets -side, so L+R is unchanged
            // and the pedal stays mono compatible). 1/sqrt(1+k^2) keeps the level.
            const float k = width * 0.65f;
            const float side = 0.5f * (delL + delR) * k;
            const float nrm = 1.f / std::sqrt(1.f + k * k);
            const float wideL = (wetL * (1.f - w) + delR * w + side) * nrm;
            const float wideR = (wetR * (1.f - w) + delL * w - side) * nrm;
            const float oL = wideL * outGNow;
            const float oR = wideR * outGNow;

            if (engage <= 0.f)
            {
                outL[i] = rawL;
                outR[i] = rawR;
            }
            else if (engage >= 1.f)
            {
                outL[i] = guard(oL);
                outR[i] = guard(oR);
            }
            else
            {
                outL[i] = guard(rawL + (oL - rawL) * engage);
                outR[i] = guard(rawR + (oR - rawR) * engage);
            }
        }
    }

private:
    struct Chan
    {
        Pole split;
        mpc::dsp::Biquad preMid, deMid, presIn, presOut, dc;
        mpc::dsp::Biquad cabHp, cabLow, cabDark, cabLp, air, bark;
        mpc::dsp::Biquad preBass, preMidEq, preTreble;
        mpc::dsp::Biquad postBass, postMidEq, postTreble;
        float leakZ = 0.f;
        void reset()
        {
            split.reset(); leakZ = 0.f;
            preMid.reset(); deMid.reset(); presIn.reset(); presOut.reset(); dc.reset();
            cabHp.reset(); cabLow.reset(); cabDark.reset(); cabLp.reset(); air.reset(); bark.reset();
            preBass.reset(); preMidEq.reset(); preTreble.reset();
            postBass.reset(); postMidEq.reset(); postTreble.reset();
        }
    };

    float voice(Chan& c, float& env, float x, float drive, float makeup, float blend, float pres,
                float bias, float leak, float rasp, float sagK, bool preEq, bool postEq, float barkDb)
    {
        float dry = x;
        if (preEq)
        {
            dry = c.preBass.process(dry);
            dry = c.preMidEq.process(dry);
            dry = c.preTreble.process(dry);
        }

        const float hit = std::fabs(dry);
        const float coef = hit > env ? 0.012f : 0.00040f;
        env += (hit - env) * coef;
        float sag = sagK * env * 3.2f;
        if (sag > 0.82f) sag = 0.82f;
        const float g = drive * (1.f - sag);

        const float low = c.split.lp(dry);
        float high = (dry - low) * g;
        high = c.preMid.process(high);
        // Presence: the top of the note is clipped on its own and mixed back. That is the "upper harmonics
        // and attack". Treble, later, only turns the volume of the highs. At 0 this adds nothing.
        {
            const float band = c.presIn.process(high);
            const float ex = tubePower(band * (1.f + pres * 8.f));
            high += pres * 0.85f * ex;
        }
        high += leak * c.leakZ;
        high = tubeGrid(high, bias);
        high = c.dc.process(high);
        high = tubePower(high);
        high *= makeup;
        if (rasp > 0.f)
        {
            const float ax = std::fabs(high);
            if (ax > 0.28f)
            {
                const float o = ax - 0.28f;
                high = std::copysign(0.28f + o / (1.f + rasp * 5.5f * o), high);
            }
        }
        c.leakZ = high;
        high = c.deMid.process(high);
        high = c.presOut.process(high);

        float amp = low + high;
        amp = c.cabHp.process(amp);
        amp = c.cabLow.process(amp);
        amp = c.cabDark.process(amp);
        amp = c.cabLp.process(amp);
        amp = c.air.process(amp);
        if (barkDb > 0.05f) amp = c.bark.process(amp);

        float y = dry * (1.f - blend) + amp * blend;
        if (postEq)
        {
            y = c.postBass.process(y);
            y = c.postMidEq.process(y);
            y = c.postTreble.process(y);
        }
        return y;
    }

    float sr_ = 48000.f;
    Settings s_;
    Chan ch_[2];
    mpc::dsp::Smoother driveSm_, blendSm_, inSm_, outSm_, engageSm_, widthSm_;
    float presSm_ = 0.f, bassSm_ = 0.f, midSm_ = 0.f, trebSm_ = 0.f, airSm_ = 0.f, tightSm_ = 120.f;
    float envL_ = 0.f, envR_ = 0.f, wowPhase_ = 0.f;
    bool needSnap_ = true;

    static constexpr int kCap = 1024;
    float dL_[kCap]{};
    float dR_[kCap]{};
    int dw_ = 0, delayN_ = 320;
};

}  // namespace grz
