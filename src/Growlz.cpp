// Growlz.cpp - a bass preamp and direct box for the MPC.
//
// SPDX-License-Identifier: MIT
//
// The sound is in src/growlz_engine.h. This file is the plug: parameters, the screen's value text,
// the factory programs, and the rule that prepare() / reset() only raise a flag (they can arrive on the
// UI thread while process() is running). No threads. No host calls except the short report after a
// preset pick (gc_preset_report.h). Effects get no MIDI on the MPC.

#include "mpc_plugin.h"
#include "gc_preset_report.h"
#include "growlz_engine.h"
#include "growlz_map.h"
#include "growlz_params.h"

#include <atomic>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace grz;

class Growlz : public mpc::Plugin
{
public:
    Growlz() : mpc::Plugin(makeInfo())
    {
        using namespace mpc;
        auto knob = [&](const char* id, const char* name, int idx) {
            addParam(floatParam(id, name, 0.0f, 127.0f, kDef[idx], "", 0));
        };
        auto sw = [&](const char* id, const char* name, int idx) {
            addParam(boolParam(id, name, kDef[idx] >= 0.5f));
        };
        knob("level", "Level", kLevel);
        knob("blend", "Blend", kBlend);
        knob("treble", "Treble", kTreble);
        knob("presence", "Presence", kPresence);
        knob("drive", "Drive", kDrive);
        knob("mid", "Mid", kMid);
        knob("bass", "Bass", kBass);
        sw("midshift", "Mid Shift", kMidShift);
        sw("bassshift", "Bass Shift", kBassShift);
        sw("boost", "Boost", kBoost);
        sw("pad", "Pad", kPad);
        sw("engage", "Engage", kEngage);
        knob("input", "Input", kInput);
        knob("tight", "Tight", kTight);
        knob("air", "Air", kAir);
        knob("width", "Width", kWidth);
        knob("b_bias", "Bias", kBBias);
        knob("b_sag", "Sag", kBSag);
        knob("b_bark", "Bark", kBBark);
        knob("b_leak", "Leak", kBLeak);
        knob("b_wow", "Wow", kBWow);
        knob("b_rasp", "Rasp", kBRasp);
        addParam(choiceParam("b_route", "Route", { "Stock", "Pre", "Both" }, (int)kDef[kBRoute]));
        addParam(boolParam("b_bend", "Bend", false));
        if (numParams() != kNumParams) mpc::log("Growlz: parameter count mismatch");
        addPrograms();
    }

    void prepare(double sampleRate, int /*maxBlockSize*/) override
    {
        pendingFs_.store(sampleRate > 1000.0 ? sampleRate : 48000.0, std::memory_order_release);
        resetPending_.store(true, std::memory_order_release);
    }

    void reset() override { resetPending_.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override
    {
        const double newFs = pendingFs_.exchange(0.0, std::memory_order_acq_rel);
        if (newFs > 0.0) { engine_.prepare((float)newFs); resetPending_.store(false); }
        if (resetPending_.exchange(false, std::memory_order_acq_rel)) engine_.reset();

        float v[kNumParams];
        for (int i = 0; i < kNumParams; ++i) v[i] = param(i).toPlain(getNormalised(i));
        engine_.set(toSettings(v));

        const int n = ctx.numFrames;
        const float* inL = ctx.inputs[0];
        const float* inR = ctx.numInputs > 1 ? ctx.inputs[1] : ctx.inputs[0];
        float* outL = ctx.outputs[0];
        float* outR = ctx.numOutputs > 1 ? ctx.outputs[1] : ctx.outputs[0];
        engine_.process(inL, inR, outL, outR, n);
    }

    bool formatValue(int index, float v, std::string& out) override
    {
        char buf[48];
        switch (index)
        {
            case kLevel:
                std::snprintf(buf, sizeof buf, "%+.1f dB", (double)levelDb(v)); out = buf; return true;
            case kTreble: case kMid: case kBass:
                std::snprintf(buf, sizeof buf, "%+.1f dB", (double)eqDb(v)); out = buf; return true;
            case kInput:
                std::snprintf(buf, sizeof buf, "%+.1f dB", (double)inputDb(v)); out = buf; return true;
            case kAir:
                std::snprintf(buf, sizeof buf, "%+.1f dB", (double)airDb(v)); out = buf; return true;
            case kBlend: case kPresence: case kDrive: case kWidth:
            case kBBias: case kBSag: case kBBark: case kBLeak: case kBWow: case kBRasp:
                if ((index >= kBBias && index <= kBRasp) && v < 0.5f) { out = "Off"; return true; }
                std::snprintf(buf, sizeof buf, "%d %%", (int)std::lround(v / 127.0f * 100.0f));
                out = buf; return true;
            case kTight:
                std::snprintf(buf, sizeof buf, "%.0f Hz", (double)tightHz(v)); out = buf; return true;
            case kBoost:
                out = v >= 0.5f ? "0 dB" : "-10 dB"; return true;
            case kPad:
                out = v >= 0.5f ? "-20 dB" : "0 dB"; return true;
            default: break;
        }
        return false;
    }

private:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "Growlz";
        i.vendor = "GreasyCratez";
        i.uniqueId = MPC_FOURCC('G', 'Y', 'v', '8');   // == "uid" in plugin.json
        i.version = 1000;
        i.isInstrument = false;
        i.numInputs = 2;
        i.numOutputs = 2;
        i.sendsMidi = false;
        i.wantsMidi = false;
        i.tailSamples = 0;
        return i;
    }

    void addPrograms()
    {
        int count = 0;
        const ProgDef* list = programs(count);
        for (int p = 0; p < count; ++p)
        {
            std::vector<float> v((size_t)numParams());
            programValues(list[p], v.data());
            addProgram(list[p].name, v);
        }
    }

    Engine engine_;
    std::atomic<double> pendingFs_{ 48000.0 };
    std::atomic<bool> resetPending_{ true };
};

GC_PLUGIN_ENTRY(Growlz)
