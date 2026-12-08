# Five-step control check

[Control-check lesson](../../fixtures/01-control-check.md) · [Emulator test](../../experiments/five_step_emulator.py)

![Five numbered cards and the completion card](steps.png)

Captured on 2026-12-07 Pacific time from fit `cdf4097`, build run `47980003152`.

The tests use fm1-live 0.4.0 with the pinned SLOOP 2.8.5 build as the stock control. The local lesson boots from a flash image with an installed course and blank progress. The observed run enables stock MIDI clock output to see playback start and reads the current card and revision. Unplugged runs use the same panel inputs and take a fresh flash copy for each LCD checkpoint. The unplugged run with timed LCD transfers also reaches the completion card.

[Local state trace](local-states.tsv) · [Computer-led event trace](host-events.tsv)

| Action | What the emulator checks |
| --- | --- |
| Start with [OCT+] | The start press opens step 1. Its release and an unrelated turn leave step 1 in place. |
| Press and release [OCT+] | The new press keeps step 1 visible until release. |
| Press and release [PLAY] | USB MIDI Start confirms that stock playback starts on the press. The lesson advances on release. |
| Hold [FX] through one right detent of [KNOB 1] | Turning without [FX], holding [FX] alone, turning after release and turning the wrong way leave step 3 in place. The right detent completes the step while [FX] is still held. Its release carries the earlier revision. |
| Turn [KNOB 2] left two detents | One detent leaves step 4 in place. The second opens step 5. |
| Tap the first white key, F3 | An earlier F3 reaches stock and its release sends Note Off after step 5 opens. Tapping another key leaves step 5 in place. A fresh F3 tap completes the lesson without a MIDI note or an audio signal. |

The computer reads real panel events and decides when to send each card. A tap of [OCT+] after the claim and before the first presentation leaves the welcome card and revision in place. [OCT-] still chooses Just play. The emulator keeps each lesson prompt and revision until the next presentation command. Each checkpoint replays the fixed schedule from a fresh flash copy because `--shot` takes a prewritten timeline. The final full replay verifies the same events and revisions. The public `ComputerLesson` entry point reads the final USB transcript through an exchange adapter and reproduces each request.

With the course font mounted, the local and computer-led renders match at every LCD pixel on the five numbered cards and the completion card. A fresh virtual FM-1 with no mounted course also accepts the computer's first card and renders it using SLOOP's fallback font.

The completion title leaves at least four pixels of background at each side. The edge check caught clipping in the original one-line version.

In the final half-second of the isolated audio checks, the emulator reported an audio peak of 0 for the captured F3, 0 with the key omitted, and 5,459 for the same key in plain SLOOP.

| Card | Local | Computer-led |
| --- | --- | --- |
| Welcome | [LCD](local-welcome.png) | [LCD](host-claimed.png) |
| Step 1 | [LCD](local-step-1.png) | [LCD](host-step-1.png) · [Fallback font](host-empty-step-1.png) |
| Step 2 | [LCD](local-step-2.png) | [LCD](host-step-2.png) |
| Step 3 | [LCD](local-step-3.png) | [LCD](host-step-3.png) |
| Step 4 | [LCD](local-step-4.png) | [LCD](host-step-4.png) |
| Step 5 | [LCD](local-step-5.png) | [LCD](host-step-5.png) |
| Complete | [LCD](local-complete.png) | [LCD](host-complete.png) |

Run from the fit root. Use a fresh output directory and a flash image made by installing the course on the same fitted firmware. The suite uses the virtual panel and virtual USB MIDI.

```sh
python3 port/experiments/five_step_emulator.py \
  "$TATER_FM1_LIVE" "$TATER_STOCK_FWSC" "$TATER_FITTED_FWSC" \
  "$TATER_COURSE_FLASH" build/five-step-repeat port/evidence/five-step
```
