# Growlz — design notes

A GreasyCratez bass preamp. The face is drawn from the straight-on photo in `briefs/Growlz-ref/photo_front.png`. The sound is our reading of the version-2 owner's manual for that pedal (BSDR v2, OM4, November 2023, read 2026-12-13):

https://www.tech21nyc.com/wp-content/uploads/2023/11/BSDR_v2_OM4.pdf

The manual is the source. The circuit was not traced. The plugin does not contain the original's name, logo, or manual text.

## What the manual is specific about

- Blend at the bottom takes the amp out. Bass, mid, treble and level stay. Drive and presence do not. Full blend is the usual setting.
- Treble, mid and bass are active, ±12 dB, flat at noon. Mid shift selects 500 Hz or 1 kHz. Bass shift selects 40 Hz or 80 Hz. 40 Hz was added on this version for 5- and 6-string basses. 80 Hz is the original, and it is our default.
- Presence is upper harmonic content and attack definition. It is not a second treble. More presence and less treble is the grind. More treble and less presence is a cleaner top.
- Drive is input sensitivity. The manual says the unit is touch-sensitive: a harder hit drives it harder.
- The speaker simulation is part of the amp voice, always, and the manual asks for it to be smooth. No cabinet impulse, no deep notches.
- The +10 switch is the 1/4 inch output law: engaged is 0 dB, disengaged is −10 dB. The −20 switch is the XLR pad only. On the pedal they feed different jacks. We have one output, so the two laws add.
- The footswitch, disengaged, is a transparent DI.

Phantom power and the ground connect are electrical. They are printed on our face, in the same place, and they are not parameters.

## The signal

```
input trim
  -> optional pre-EQ, only when Bend is up and Route is Pre or Both
  -> split (Tight, stock about 124 Hz): the fundamental goes around the clipper
       highs: Drive, a fixed mid push, Presence as a parallel exciter,
              the tube, then part of the mid push and the presence are undone
  -> sum -> speaker voice (a low bump, a soft top, a darkening shelf)
  -> Air
  -> blend with the direct string
  -> bass, mid, treble, unless Route already placed them
  -> Level, the +10 law, the -20 pad
  -> Width (0 is exact dual mono)
  -> Engage crossfades to the raw input. Settled in or out is exact.
```

Bend down ignores every bend, including Route. That was tested bit-identical.

Presence is a high-passed copy of the high path, run through the same tube curve and mixed back. A post shelf only trims the very top, so the harmonics the exciter added are not immediately cut away. Treble is a shelf after that, which is why it does not create harmonics of its own.

## Tone3000, searched 2026-12-13, not downloaded

Captures of this pedal exist. They were not downloaded and they are not in the plugin. A neural net of that size is the wrong thing to ship on the MPC's ARM, and it would not be our code.

Noted so the next person does not search again and assume nobody looked:

- kiki, "SansAmp Bass Driver DI V2 Pedal" — https://www.tone3000.com/tones/sansamp-bass-driver-di-pedal-51214
- carlosalvgonz, a v2 capture — https://www.tone3000.com/tones/tech-21-sansamp-driver-v2-34206
- Older v1 captures also turn up under other accounts.

The carlosalvgonz note says "less blend" means less clean, more of the driven amp. That matches the manual: blend toward 0 is the string.

## The face

| On the photograph | On Growlz |
|---|---|
| Five knobs, then mid under blend and bass under presence | The same seven knobs, black, one yellow line |
| Yellow trace from the mid and bass knobs down to the shift buttons | The same bus: three drops, one horizontal |
| Pink lamp | Engage. It glows when the pedal is on |
| Chrome footswitch | Engage, again |
| +10, −20, two shift buttons, phantom | The first four are controls. Phantom is art |
| Input, and a parallel output | Jacks labelled IN, THRU, OUT. THRU is the parallel out |
| The big wordmark | GROWLZ. The O is a speaker, and the dust cap is a 45, in the same yellow as the traces |

The deck on the right is ours. It says so. The Q-Link frames are on the deck, so they do not cut the wordmark.

## What is still our guess

The manual describes the behaviour. It does not give the clipper's curve, the speaker's exact corners, or the presence mix. Those are chosen so the tests match the manual's claims (blend at zero is clean, presence adds harmonics, treble does not, the shifts move the right frequencies) and so a bass note stays a bass note. It has not been heard next to the hardware.

## 0.2.0 face: the 3D pedal (2026-12-14)

Skin only. The pedal is a path-traced Blender render (`tools/render_pedal.py`, checked in under `tools/chassis/`:
`pedal.png`, `anchors.json`, `face.png`), the same route as Howlz and Junkz (handbook `pedal-3d-process.md`).
`tools/face_paint.py` prints the flat artwork (speckled black enamel, yellow legends, trace diagram, the speaker O,
the Greasy.wtf mark). `make_skin.py` draws the live parts on the plate from `anchors.json`: yellow knob pointers,
lit rings on the four live buttons, the lamp, a clear footswitch button. The Q-Link columns moved to a deck beside the
pedal; `Q-Links.json` is byte-identical to 0.1.0. Rebuild the plate with
`blender -b -P tools/render_pedal.py` (add `-- --draft` to look).
