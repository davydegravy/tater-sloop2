# The piano-roll NOTE dial on SLOOP 2.8.5

Turning KNOB1 to NOTE 4 filled the frame. The learner could pause, turn past 4, and come back while the instruction stayed on screen. Playing the third white key wrote the bass note and revealed the final instruction. Turning to NOTE 2 then completed the diagnostic without writing another note.

![Six standalone emulator screens showing the approach, overshoot, return and bass note](overview.png)

The sheet shows STEP ADVANCE OFF. Each panel preserves all 240 × 240 pixels of the display. A1 is the pitch SLOOP actually put on this MONO BASS track, MIDI note 33. Its physical control is the third white key, called A3 in the panel map. [Native stock comparison](stock.tsv) · [Original lesson and strip pixels](presentation.md)

On both preference settings, setup produced the same 16-step working project, with no bass notes, four muted lead starts, five muted chord starts and 16 drum steps. All four saved sections held the complete HOUSE ONE projects, and unrelated instrument settings matched their initial bytes. The working project SHA-256 was `eebe8f06b62ac154e6bb4075addc9685492bd2fee31ae76f010ddc59ce7bca79`. [Native project and settings checks](../../experiments/note_dial_setup_check.py)

## What the controls did

| Physical action | Native SLOOP readout | Learner feedback |
| --- | --- | --- |
| Turn through the two pitches of box 2 | NOTE 2 both times, PITCH C4 then E4 | The same 28 of 84 columns filled from the left. |
| Move one step closer | NOTE 3 | 56 columns filled from the left. |
| Reach 4 and wait | NOTE 4, PITCH `--` | All 84 columns filled. The third white key pulsed. Box 4 stayed empty. |
| Pass 4 | NOTE 5, then NOTE 6 | 56 columns filled from the right at 5. At 6 the right fill shrank to 28. The key cue went dark. |
| Turn back | NOTE 5 then NOTE 4 | Right fill returned to 56, then all 84 columns filled again. |
| Play the third white key | Native bass project gained A1 in box 4 | The compound instruction ended. STEP ADVANCE OFF kept NOTE at 4 after release. ON moved to 5. |
| Turn to 2 | Native NOTE reached 2 | The numeric-only instruction ended with the pattern intact. |

Both standalone walks also completed from boot with the virtual USB cable unplugged and timed LCD transfers enabled. After dismissing the completion card, both unplugged performances exposed the same native screen with NOTE 2 and an empty PITCH cell. [Stock screen after completion](stock-after.png)

A second performance on each preference added the C4/E4 chord through the ordinary stock editor. It queried the project and recorded the current lesson step. Each screenshot came from a timed replay of the same physical input. The NOTE and PITCH columns were read independently by matching SLOOP’s Terminus glyphs on the LCD. The LED column in each local trace is the measured on-fraction of physical key 18 over the last 40 ms. The adjacent `stock` column is the native SEQ button light. TRACKS showed the stock HOME indicator, reset the dial frame to empty, and ignored progress toward the NOTES instruction. [Standalone OFF](local-off.tsv) · [Standalone ON](local-on.tsv)

On the computer-led path, the learner also played the third white key on box 5 after overshooting. The real editor showed that note in box 5 while the box-4 instruction remained visible. Both players accepted the written box-4 note with either release preference. [Computer-led test and backup](host.md) · [Computer-led OFF](host-off-gates.tsv) · [Computer-led ON](host-on-gates.tsv)

## A held note passing through box 4

A separate performance used the stock LEN dial on a polyphonic bass track to extend box 1 under an E4 starting on box 3. The stock editor returned an ordinary tie in box 2, a new E4 plus a continued A1 in box 3, and a continued A1 alone in box 4. The guide reported note starts in boxes 1 and 3. It stayed on the compound instruction until a fresh note was written to box 4. Selecting the lead track while the bass had those same notes made the bass dial unavailable. [Step data, flags and observed note starts](continuations.tsv)

## Reproduce

GitHub Actions run 47991394371 built source `3bd33b9`. Its firmware SHA-256 is `b03673e73f103a12aaf46a59c8cc34d5f133ccdd4b155a74e1c3325aadc13317` and `hello-and-note-dial.tater` is `23598c212687bd6502fac3bf9f4e55632da15822738880943d4a287d8aacbaff`. The production course sender installed that file on fresh emulator flash. Pressing [OCT+] on Hello’s final completion screen selected the diagnostic as lesson 2. We rebooted, recreated five distinguishable stock projects, and wrote and reread the real STEP ADVANCE preference in the stock editor before each test. [Hello on this package](hello-prerequisite.tsv) · [Diagnostic lesson](../../fixtures/02-note-dial.md)

From the fit root, supply the path to `fm1-live`, the downloaded artifact directory and a new writable scratch directory.

```sh
python3 -B port/experiments/note_dial_emulator.py prepare "$emulator" "$artifact/tater-sloop-2.8.5.fwsc" "$scratch" --pack "$artifact/hello-and-note-dial.tater"
python3 -B port/experiments/note_dial_emulator.py local "$emulator" "$artifact/tater-sloop-2.8.5.fwsc" "$scratch" --arm off
python3 -B port/experiments/note_dial_emulator.py local "$emulator" "$artifact/tater-sloop-2.8.5.fwsc" "$scratch" --arm on
python3 -B port/experiments/note_dial_emulator.py continuations "$emulator" "$artifact/tater-sloop-2.8.5.fwsc" "$scratch"
```
