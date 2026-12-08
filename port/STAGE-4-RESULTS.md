# Five-step test on TATER for SLOOP 2.8.5

The simulated FM-1 plays the complete control lesson with its USB cable disconnected. The computer can also lead the same lesson one card at a time. The fit uses the original SLOOP 2.8.5 boot picture, sounds and instrument features. All runs used disposable virtual flash.

![Five consecutive control cards followed by the completion screen](evidence/five-step/steps.png)

| Card | What the learner does | What the test observes |
| --- | --- | --- |
| 1 | Press and release [OCT+]. | Choosing Start opens step 1. It takes a second press and release to advance. |
| 2 | Press and release [PLAY]. | SLOOP starts its transport and emits MIDI Start. The release advances the lesson. |
| 3 | Hold [FX] and turn [KNOB1] one click right. | A turn without the hold, a turn after release, and a turn in the wrong direction each leave the card in place. |
| 4 | Turn [KNOB2] two clicks left. | The card remains on screen after the first click and advances after the second. Releasing [FX] from step 3 does not count. |
| 5 | Tap the first white key, F3. | A fresh F3 tap finishes the lesson silently. A note already sounding before the card receives its release. |

Both modes draw the same pixels on all five cards and the completion screen when the Google Sans pack is mounted. In a separate local run the computer queried the lesson and step without advancing either. In the host-led run it waited for real input events before sending the next prompt. The headless test replays a timed USB transcript and checks the public computer player against the emulator replies. [Screens, state and event traces](evidence/five-step/README.md)

## The instrument and its storage

The welcome card offers Start and Just play. With no pack installed, Start explains that no lessons are loaded. Just play returns to the ordinary instrument from either card. The two-note octave test matched stock sample for sample. With a custom nonblack theme, both exits restored TRACKS exactly. In two of six playback captures after the direct exit, two tracks’ white playhead underlines appeared one column ahead of stock (64 changed pixels). The four other captures matched stock at every pixel. The background and transport matched throughout. [Start card, screen timing and octave checks](evidence/start-card/README.md) · [Panel lights and exits](evidence/panel-lights/README.md)

The sender prefers an empty USR2. The test wrote a paired drum kit into USR3+4 through SLOOP's editor commands, then installed the pack, rebooted, replaced it and removed it. Both kit halves retained identical bytes. The sender used USR1 when USR2 was occupied and stopped after reading the inventory when all four slots were occupied. Interrupting the payload or the final header left a retryable transfer. Starting lesson 2 of a two-lesson fixture and rebooting reopened that lesson at step 1. [Storage observations, commands and hashes](evidence/storage/README.md)

## Build and remaining work

[Actions run 47980003152](https://github.com/davydegravy/tater-sloop2/actions/runs/47980003152) built source `cdf4097` from SLOOP tag `v2.8.5`. Its artifact contains the emulator firmware, the five-step course, their checksums and the font license. [Authored test lesson](fixtures/01-control-check.md) · [Shared TATER kit](https://github.com/davydegravy/tater-fm1/tree/stage4/control-lesson)

| Measurement | Final result |
| --- | ---: |
| Application flash | 579,352 of 581,564 bytes |
| Growth over stock | 7,532 bytes |
| Flash free | 2,212 bytes |
| Available while preserving the 1,024-byte margin | 1,188 bytes |
| Ordinary RAM free | 38,228 bytes |
| Course payload, including its font and progress reserve | 16,224 of 81,408 bytes in one sample slot |

The test lesson is separate from the thirty Teachie Beachie lessons. The 23 steps of “Hello” include HOUSE ONE section C, track selection, playing and stopped checks, a four-bar wait, and melody demonstrations that the learner echoes. Its strips and framed control names also introduce drawing work beyond the five-step test. Lesson 8 needs feedback from the piano roll's NOTE dial. Audio under a busy overlay, the physical display and a real power cycle await the hardware trial after those two emulator demonstrations. [Room measurements](ROOM.md) · [First-test order](../docs/first-test/SLOOP-2.8.5.md)
