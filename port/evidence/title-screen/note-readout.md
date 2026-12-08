# Reading NOTE in the trial pack’s second exercise

Turn the first knob clockwise or counterclockwise until the stock NOTE field reads **2/16**. The prompt leaves the heading and number in view. The lesson ends automatically when the cursor reaches box 2, even when that box has no pitch.

| One click before the target | At the target | After pressing [OCT−] |
| --- | --- | --- |
| ![NOTE reads 3/16 above the knob instruction](note-readout.png) | ![Lesson complete with Just play and Continue](note-readout-complete.png) | ![Stock NOTE reads 2/16 with an empty PITCH field](note-readout-after.png) |

These 240 × 240 LCD captures come from the updated firmware in FM-1 Emulator 0.4.0. Each run started with disposable flash containing both lessons. The test entered the exercise through Hello's completion screen and operated the virtual front panel.

| Firmware | STEP ADVANCE | Approach | Fast turn past 2 |
| --- | --- | --- | --- |
| 3bd33b9 | Off | Held at 3 → 4 → 3, completed at 2 | Completed on return |
| 3bd33b9 | On | Held at 3 → 4 → 3, completed at 2 | Completed on return |
| db5dfde | Off | Held at 3 → 4 → 3, completed at 2 | Completed on return |
| db5dfde | On | Held at 3 → 4 → 3, completed at 2 | Completed on return |

The test read the NOTE heading and fraction from stock LCD pixels. It separately polled the guide state and box 2's pitches over virtual USB. The box stayed empty throughout. In a separate replay with virtual USB disconnected, dismissing the completion screen revealed 2/16 in all four configurations. A two-detent turn from 3 could complete the lesson while passing through 2. When it skipped 2, one clockwise detent from 1 completed the lesson.

The combined pack had SHA-256 `83c807d5e0045fc735de78e2b9bc7134a9d2a150fcd3576ea509ae32bc34dda7`. Physical-device confirmation of the reported stall is pending.
