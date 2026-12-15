# Growlz — controller map

The pedal this is modelled on has no MIDI. There is no CC chart to follow. Effects on the MPC cannot send MIDI either.

These are our parameter indices, if a controller is mapped by hand. Order is frozen for the life of the plugin. New parameters append.

| Index | Parameter | Notes |
|---|---|---|
| 0 | Level | ±18 dB, 64 is unity. The host nudges this. It only changes loudness. |
| 1 | Blend | 0 is the string, 127 is the amp |
| 2 | Treble | ±12 dB, 64 is flat |
| 3 | Presence | 0 adds nothing |
| 4 | Drive | input into the tube |
| 5 | Mid | ±12 dB, 64 is flat |
| 6 | Bass | ±12 dB, 64 is flat |
| 7 | Mid Shift | 0 = 500 Hz, 1 = 1 kHz |
| 8 | Bass Shift | 0 = 40 Hz, 1 = 80 Hz |
| 9 | Boost | the +10 law. 1 = 0 dB, 0 = −10 dB |
| 10 | Pad | 1 = −20 dB |
| 11 | Engage | 0 is bit-exact dry |
| 12 | Input | ±12 dB, ours |
| 13 | Tight | the split corner, ours |
| 14 | Air | ±6 dB, ours |
| 15 | Width | 0 is exact dual mono, ours |
| 16 | Bias | BENT |
| 17 | Sag | BENT |
| 18 | Bark | BENT |
| 19 | Leak | BENT |
| 20 | Wow | BENT |
| 21 | Rasp | BENT |
| 22 | Route | 0 Stock, 1 Pre, 2 Both. Ignored while Bend is down |
| 23 | Bend | down is the stock preamp |

Q-Link numbers are in the README. They are not MIDI CCs.
