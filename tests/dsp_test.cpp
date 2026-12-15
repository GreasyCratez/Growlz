// dsp_test.cpp - Growlz engine tests. Built by tools/run_tests.py.
//
// SPDX-License-Identifier: MIT

#include "growlz_engine.h"
#include "growlz_map.h"
#include "growlz_params.h"

#include <chrono>
#include <cmath>
#include <cstdio>
#include <memory>
#include <random>
#include <vector>

using namespace grz;

static int gFail = 0;
static void check(bool ok, const char* what)
{
    std::printf("%s  %s\n", ok ? "PASS" : "FAIL", what);
    if (!ok) ++gFail;
}

constexpr float FS = 48000.0f;

static void sineIn(std::vector<float>& L, std::vector<float>& R, int n, float f, float amp)
{
    L.resize((size_t)n); R.resize((size_t)n);
    for (int i = 0; i < n; ++i)
        L[(size_t)i] = R[(size_t)i] = amp * std::sin(2.f * 3.14159265f * f * (float)i / FS);
}

static void render(const std::vector<float>& v, const std::vector<float>& inL, const std::vector<float>& inR,
                   std::vector<float>& oL, std::vector<float>& oR, int block = 128)
{
    auto e = std::make_unique<Engine>();
    e->prepare(FS);
    const int n = (int)inL.size();
    oL.assign((size_t)n, 0.f); oR.assign((size_t)n, 0.f);
    const Settings s = toSettings(v.data());
    for (int i = 0; i < n; i += block)
    {
        const int m = std::min(block, n - i);
        e->set(s);
        e->process(inL.data() + i, inR.data() + i, oL.data() + i, oR.data() + i, m);
    }
}

static bool same(const std::vector<float>& a, const std::vector<float>& b)
{
    if (a.size() != b.size()) return false;
    for (size_t i = 0; i < a.size(); ++i)
        if (a[i] != b[i]) return false;
    return true;
}

static double rms(const std::vector<float>& x, size_t a, size_t b)
{
    double s = 0.0;
    for (size_t i = a; i < b && i < x.size(); ++i) s += (double)x[i] * x[i];
    return std::sqrt(s / (double)std::max<size_t>(1, b - a));
}

static double peak(const std::vector<float>& x)
{
    double p = 0.0;
    for (float s : x) p = std::max(p, (double)std::fabs(s));
    return p;
}

static double goertzel(const std::vector<float>& x, size_t a, size_t b, float f)
{
    const double w = 2.0 * 3.14159265358979 * (double)f / (double)FS;
    const double coeff = 2.0 * std::cos(w);
    double s0 = 0, s1 = 0, s2 = 0;
    for (size_t i = a; i < b && i < x.size(); ++i)
    {
        s0 = (double)x[i] + coeff * s1 - s2;
        s2 = s1; s1 = s0;
    }
    const double n = (double)(b - a);
    return std::sqrt(s1 * s1 + s2 * s2 - coeff * s1 * s2) / n;
}

int main()
{
    const int N = (int)(FS * 1.2f);
    std::vector<float> inL, inR, aL, aR, bL, bR;
    sineIn(inL, inR, N, 110.f, 0.25f);
    const size_t A = (size_t)(0.35f * FS), B = (size_t)N;

    std::vector<float> def(kNumParams);
    for (int i = 0; i < kNumParams; ++i) def[(size_t)i] = kDef[i];

    // Footswitch up: the input, sample for sample, whatever the knobs say.
    {
        auto v = def;
        v[kEngage] = 0.f; v[kDrive] = 127.f; v[kLevel] = 0.f; v[kBlend] = 127.f;
        v[kBend] = 1.f; v[kBLeak] = 127.f; v[kBRasp] = 127.f; v[kBass] = 127.f;
        render(v, inL, inR, aL, aR);
        check(same(aL, inL) && same(aR, inR), "bypass is the input, bit for bit");
    }

    // Blend at the bottom, EQ flat: Drive and Presence drop out of the path.
    {
        auto lo = def; lo[kBlend] = 0.f; lo[kDrive] = 0.f; lo[kPresence] = 0.f;
        auto hi = lo; hi[kDrive] = 127.f; hi[kPresence] = 127.f;
        render(lo, inL, inR, aL, aR);
        render(hi, inL, inR, bL, bR);
        check(same(aL, bL) && same(aR, bR), "blend at 0 ignores Drive and Presence");
        check(same(aL, inL), "blend at 0, EQ flat, unity level, is the input");
    }

    // Bend down: the bend knobs and Route do nothing.
    {
        auto stock = def;
        auto twisted = def;
        twisted[kBBias] = 127.f; twisted[kBSag] = 127.f; twisted[kBBark] = 127.f;
        twisted[kBLeak] = 127.f; twisted[kBWow] = 127.f; twisted[kBRasp] = 127.f; twisted[kBRoute] = 2.f;
        render(stock, inL, inR, aL, aR);
        render(twisted, inL, inR, bL, bR);
        check(same(aL, bL) && same(aR, bR), "Bend down is bit-identical");
    }

    // Treble on the direct path is linear: a sine stays a sine.
    {
        auto v = def;
        v[kBlend] = 0.f; v[kTreble] = 127.f; v[kDrive] = 127.f;
        std::vector<float> sL, sR;
        sineIn(sL, sR, N, 180.f, 0.2f);
        render(v, sL, sR, aL, aR);
        const double f0 = goertzel(aL, A, B, 180.f);
        const double h2 = goertzel(aL, A, B, 360.f);
        const double h3 = goertzel(aL, A, B, 540.f);
        check(f0 > 1e-3 && h2 / f0 < 0.01 && h3 / f0 < 0.01, "treble on the direct path adds no harmonics");
    }

    // Presence, with the amp voice in, grows the harmonics. Treble at the same corner does not, by itself,
    // once the clipper is already working: we compare presence 0 vs presence full at a fixed drive.
    {
        auto dark = def; dark[kPresence] = 0.f; dark[kTreble] = 64.f; dark[kDrive] = 80.f;
        auto bite = dark; bite[kPresence] = 127.f;
        std::vector<float> sL((size_t)N), sR((size_t)N);
        for (int i = 0; i < N; ++i)
        {
            const float p = std::fmod(140.f * (float)i / FS, 1.f);
            sL[(size_t)i] = sR[(size_t)i] = 0.16f * (2.f * p - 1.f);
        }
        render(dark, sL, sR, aL, aR);
        render(bite, sL, sR, bL, bR);
        double dH = 0, bH = 0;
        for (int k = 6; k <= 16; ++k)
        {
            dH += goertzel(aL, A, B, 140.f * (float)k);
            bH += goertzel(bL, A, B, 140.f * (float)k);
        }
        std::printf("      presence harmonics  dark %.5f  bite %.5f\n", dH, bH);
        check(bH > dH * 1.2, "presence brings up the upper harmonics");
    }

    // Mid shift and bass shift move the EQ, they don't just relabel it.
    {
        auto m5 = def; m5[kBlend] = 0.f; m5[kMid] = 127.f; m5[kMidShift] = 0.f;
        auto m1 = m5; m1[kMidShift] = 1.f;
        std::vector<float> s5L, s5R, s1L, s1R;
        sineIn(s5L, s5R, N, 500.f, 0.15f);
        sineIn(s1L, s1R, N, 1000.f, 0.15f);
        render(m5, s5L, s5R, aL, aR);
        render(m1, s5L, s5R, bL, bR);
        const double g500 = rms(aL, A, B) / std::max(1e-9, rms(bL, A, B));
        render(m5, s1L, s1R, aL, aR);
        render(m1, s1L, s1R, bL, bR);
        const double g1k = rms(bL, A, B) / std::max(1e-9, rms(aL, A, B));
        check(g500 > 1.4 && g1k > 1.4, "mid shift: 500 Hz boosts 500, 1 kHz boosts 1 kHz");
    }
    {
        auto b40 = def; b40[kBlend] = 0.f; b40[kBass] = 127.f; b40[kBassShift] = 0.f;
        auto b80 = b40; b80[kBassShift] = 1.f;
        std::vector<float> sL, sR;
        sineIn(sL, sR, N, 90.f, 0.15f);
        render(b40, sL, sR, aL, aR);
        render(b80, sL, sR, bL, bR);
        check(rms(bL, A, B) > rms(aL, A, B) * 1.15, "bass at 80 Hz reaches 90 Hz more than bass at 40 Hz");
    }

    // Every program: finite, not silent, not slamming the ceiling. A bass-like saw.
    {
        std::vector<float> sL, sR;
        sL.resize((size_t)N); sR.resize((size_t)N);
        for (int i = 0; i < N; ++i)
        {
            const double t = i / (double)FS;
            double s = 0.0;
            for (double f : { 55.0, 110.0, 165.0, 220.0 }) s += 2.0 * std::fmod(t * f, 1.0) - 1.0;
            sL[(size_t)i] = sR[(size_t)i] = (float)(0.16 * s);
        }
        int count = 0;
        const ProgDef* list = programs(count);
        bool ok = true;
        double worst = 0, quiet = 1e9;
        for (int p = 0; p < count; ++p)
        {
            float v[kNumParams];
            programValues(list[p], v);
            render(std::vector<float>(v, v + kNumParams), sL, sR, aL, aR, 96);
            const double pk = std::max(peak(aL), peak(aR));
            const double r = rms(aL, A, B);
            worst = std::max(worst, pk);
            quiet = std::min(quiet, r);
            if (!(pk < 1.05) || !(r > 1e-3) || !std::isfinite(pk)) ok = false;
        }
        std::printf("      programs: quietest rms %.4f, hottest peak %.3f\n", quiet, worst);
        check(ok, "every program is finite, audible, peak under 1.05");
    }

    // Block sizes the MPC actually uses, and a random walk, stay finite.
    {
        std::mt19937 rng(21);
        std::uniform_real_distribution<float> u(0.f, 127.f);
        std::uniform_int_distribution<int> blocks(32, 512);
        auto e = std::make_unique<Engine>();
        e->prepare(FS);
        bool ok = true;
        int left = (int)(FS * 3.f);
        int i0 = 0;
        std::vector<float> sL((size_t)left), sR((size_t)left);
        for (int i = 0; i < left; ++i)
        {
            const float x = 0.3f * std::sin(2.f * 3.14159265f * 73.f * (float)i / FS);
            sL[(size_t)i] = x; sR[(size_t)i] = x * 0.8f;
        }
        while (left > 0)
        {
            float v[kNumParams];
            for (int k = 0; k < kNumParams; ++k) v[k] = u(rng);
            e->set(toSettings(v));
            const int m = std::min(left, blocks(rng));
            std::vector<float> oL((size_t)m), oR((size_t)m);
            e->process(sL.data() + i0, sR.data() + i0, oL.data(), oR.data(), m);
            for (int i = 0; i < m; ++i)
                if (!std::isfinite(oL[(size_t)i]) || !std::isfinite(oR[(size_t)i]) || std::fabs(oL[(size_t)i]) > 4.f)
                    ok = false;
            i0 += m; left -= m;
        }
        check(ok, "random knobs, mixed block sizes, 3 s, stay finite");
    }

    // CPU on this PC. Not the MPC's number.
    {
        auto e = std::make_unique<Engine>();
        e->prepare(FS);
        e->set(toSettings(def.data()));
        const int n = (int)(FS * 8.f);
        std::vector<float> sL((size_t)n), sR((size_t)n), oL((size_t)n), oR((size_t)n);
        for (int i = 0; i < n; ++i)
        {
            const float x = 0.2f * std::sin(2.f * 3.14159265f * 82.f * (float)i / FS);
            sL[(size_t)i] = x; sR[(size_t)i] = x;
        }
        const auto t0 = std::chrono::steady_clock::now();
        for (int i = 0; i < n; i += 128)
            e->process(sL.data() + i, sR.data() + i, oL.data() + i, oR.data() + i, 128);
        const double sec = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        const double audio = n / (double)FS;
        std::printf("      CPU  %.2f x realtime, about %.2f %% of one core on this PC (8 s, 128-frame blocks)\n",
                    audio / sec, 100.0 * sec / audio);
        check(sec < audio, "faster than realtime on this PC");
    }

    // Loudness of the stock voice against the input, so a level pass has a number to start from.
    {
        render(def, inL, inR, aL, aR);
        const double inRms = rms(inL, A, B);
        const double outRms = rms(aL, A, B);
        const double db = 20.0 * std::log10(outRms / inRms);
        std::printf("      init 110 Hz sine  %+.2f dB vs input, peak %.3f\n", db, peak(aL));
        check(std::fabs(db) < 6.0, "init sine is within 6 dB of the input (voicing ballpark)");
    }

    std::printf(gFail ? "\n%d FAILED\n" : "\nall passed\n", gFail);
    return gFail;
}
