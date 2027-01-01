# Growlz

![Growlz](docs/screenshots/growlz.png)

A bass preamp and direct box for Akai MPC standalones, modelled on the black-and-yellow bass driver DI (a GreasyCratez
recreation: our own code and our own face, no brand, logo or product name of the original anywhere in the plugin).

Tube-amp grit with the fundamental steered around the clipper, a blend back to the clean string, active bass, mid and
treble, and a presence control that adds the attack on its own. The speaker voice is part of the amp. Ours, on the
deck: input trim, a tight corner, air, and a width that is exact dual-mono at zero.

- uid `GYv8`, version 0.2.2 (desk skin; 0.2.1 was the Width fix; 0.2.0 was the 3D pedal skin), effect (stereo in / stereo out), BENT rev GC-77 (charcoal board, a speaker whose dust
  cap is a record).
- Needs MPC OS 3.10.1 or later, with External Plugin Support on (Preferences → Enhancements (Beta) → Enable
  Enhancements and External Plugin Support). On the MPC Sample it runs as Knob FX (firmware 1.4.0 or later; MIDI
  Config → Dev Enhancements (Beta), then Custom Plug-In Support). It does not load as an instrument. There is no
  MIDI in or out.

## Controls

The pedal's own, on the face. The knobs and the live switches are touchable. The lamp and the chrome footswitch are
Engage.

- **Level** master volume, parameter 0, ±18 dB, noon is unity. The host nudges this on load. It only changes loudness.
- **Blend** 0 is the string with the amp out of the path (bass, mid, treble and level stay). 100 % is the amp. The usual setting is all the way up.
- **Treble, Mid, Bass** active shelves and a mid peak, ±12 dB, noon is flat. Treble changes how much top you hear. It does not add harmonics.
- **Presence** adds upper harmonics and attack. More presence and less treble is the grind. More treble and less presence is a cleaner top.
- **Drive** how hard the tube is pushed. A harder note grinds more. A quiet note stays cleaner.
- **Mid Shift** down is 500 Hz, up is 1 kHz.
- **Bass Shift** down is 40 Hz (the later low corner, for a 5- or 6-string), up is 80 Hz. Up is the original, and it is the default.
- **+10** the 1/4 inch output law. In is 0 dB. Out is −10 dB. The real pedal applies this only to the 1/4 inch jack.
- **−20 dB** the XLR pad. In is −20 dB. The real pedal applies this only to the XLR. We have one output, so +10 and −20 stack. Both at their defaults ( +10 in, pad out) is unity.
- **Engage** the footswitch. Out is the input, bit for bit.

Printed on the face and not controls: phantom power and the ground lift. Those are electrical. They do nothing here.

The deck is ours (it says so). **Input** ±12 dB into the pedal. **Tight** the corner where the fundamental splits off around the clipper, about 46 to 236 Hz, stock near 124 Hz. **Air** a last high shelf, ±6 dB, noon is flat. **Width** a short Haas widen. 0 is exact dual mono.

## Pages and Q-Links

Function keys: **PEDAL**, **BENT**. Q-Links are vertical columns of four, read top to bottom. The face is the picture, so the columns live on the deck, where a frame cannot cut the wordmark.

| Column | Q-Links | Controls |
|---|---|---|
| LEVEL | 13, 9, 5, 1 | Level, Blend, Drive, Engage |
| TONE | 14, 10, 6, 2 | Bass, Mid, Treble, Presence |
| SHIFT | 15, 11, 7, 3 | Bass Shift, Mid Shift, +10, Pad |
| OURS | 16, 12, 8, 4 | Input, Tight, Air, Width |

Program Mode uses the same four columns. BENT is Bias, Sag, Bark, Leak on 13 / 9 / 5 / 1 and Wow, Rasp, Route, Bend on 14 / 10 / 6 / 2.

## BENT (REV GC-77)

All of it is inert while Bend is down, including Route. That path is bit-identical to the stock preamp (tested).

- **Bias** the tube's idle point.
- **Sag** the rail droops after a hard hit.
- **Bark** the speaker stage rings.
- **Leak** a bit of the clipper fed back to its input.
- **Wow** the low corner wanders.
- **Rasp** extra grit on the presence node.
- **Route** Stock (the tone stack after the amp), Pre (the tone stack before the split), or Both (half in each place).

## Programs (16)

Init, Full Range, Vintage Stack, Bright Combo, Fat Tube, Slap, Fretless, Kings Town, Dub Low, Piezo, Active Glass, Gnarly, and four Bent programs: Starved, Cab Cry, Leaky, Pre Stack.

Init is the pedal as it ships: engaged, blend full, drive and presence in the lower half, EQ at noon, bass shift at 80 Hz, mid shift at 500 Hz, the +10 law in, the pad out, width at mono, Bend down.

## MPC Sample (Knob FX)

shortName `GROWLZ`. On the MPC Sample there is no screen. These six knobs are the whole plugin. Everything else stays at program 0.

| Knob | Normal | SHIFT |
|---|---|---|
| 1 | Drive | Bass |
| 2 | Presence | Mid |
| 3 | Blend | Treble |

Level is not on a knob. The host still owns parameter 0.

## How it works, and what is measured

See `docs/DESIGN.md`. The reading is the v2 owner's manual, not a traced circuit and not a neural capture.

Measured offline by `tests/dsp_test.cpp` (all pass): bypass is bit-exact; blend at zero with the EQ flat is the input, and drive and presence do nothing on that path; Bend down is bit-identical with the bends up; treble adds no harmonics and presence does; the mid and bass shifts move the measured gain the right way; every program stays finite; 3 seconds of random settings stay finite.

CPU on this PC: about 0.55 % of one core, roughly 180 times realtime, at 48 kHz and 128-frame blocks. That is not an MPC measurement.

Levels (the house check, a plucked saw and a pad, against bypass): Init +0.2 / 0.0 dB, peak 0.53. All 16 programs sit between −3.2 and +0.8 dB. The hottest peak is 0.69.

## Install

Copy `build/GreasyCratez - VST - Growlz` into a `VST2 Plugins` folder on a drive the MPC can see. MPC OS 3.10.1 or later, and External Plugin Support has to be on. On an MPC Sample, the same folder goes on the microSD card in SD Card Access mode (firmware 1.4.0 or later) and the six knobs above are the UI.

Built and tested offline on 2026-12-13: the DSP tests pass, the validator reports 0 errors and 0 warnings, host_sim passes 20 of 20, and the preset report passes. Tested on an MPC Key 61 (MPC OS 3.10.1.12) on 2026-12-14. Not run on an MPC Sample.

## Changes

- 0.2.2: skin only: the pedal and deck lie on a butcher-block desk. Sound and Q-Link map unchanged.
- 0.2.1: Width now makes real stereo from a mono source (opposite-polarity side from the 6.5 ms delayed mid; mono sum and level kept). Tested on an MPC Key 61 (2026-12-17).
- 0.2.0: new 3D pedal skin. Sound and Q-Link map unchanged.
- 0.1.0: first build.

## Not in this version

- Phantom power and the ground lift. Drawn, because they are on the box. They are not audio.
- Separate 1/4 inch and XLR outputs. One output, so the +10 law and the −20 pad add together.
- A neural capture. Some exist. None were downloaded, and none ship in the plugin.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).
