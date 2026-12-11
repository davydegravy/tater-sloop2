# The first card and controls on SLOOP 2.8.5

Design and host checks, 2026-12-07. The target is **TATER for SLOOP 2.8.5**, pinned to SLOOP `bac9c05`.
This design covered the first start card, its **Just play** exit and returning to the ordinary SLOOP startup page. The unchanged firmware is the emulator baseline.
[Stock build and margins](ROOM.md) · [Source locations for each hook](SEAMS.md) · [Shared player contract](../docs/HOOKS.md)

## A press keeps its owner until release

A card may take a press for itself, or watch a press that SLOOP also needs. On a silent-key question, the
learner must see their answer without sounding the note. When “Hello” asks them to start playback, SLOOP must
receive [PLAY]. If a key was already sounding as either card opened, SLOOP must receive its eventual release.

| Where | What to implement |
| --- | --- |
| Panel scan | Debounce the actual source level, including SLOOP’s MIDI REMOTE buttons. Keep it separately from the level forwarded to SLOOP. At the accepted down edge, latch the current ownership through the accepted up. Update SLOOP’s existing held masks and edge latches for forwarded moves. Its early HOME/layer checks and audio key dispatcher then see the same result. For a REMOTE tap, acknowledge the down from the debounced source so the sender’s waiting up can finish even when the lesson captured the button. |
| Printed controls | Map the 14 buttons, 27 keys and seven detented encoders using SLOOP’s calibrated panel mapping and the printed roles. Record the encoder identity and signed direction at a completed detent, before opposite turns can cancel in SLOOP’s accumulator. [MASTER] remains a separate absolute input. |
| Card becomes visible | Prepare the next capture masks in the main loop and publish a consistent snapshot under a short interrupt guard. Accept answers for the new prompt only after it has been presented. Give each prompt an input revision. A blink or frame redraw keeps the same revision. Keep releases to the original owner working throughout the change. |
| Between display frames | The scan records bounded events with their time, direction or edge, and revision. The main loop consumes them in order and checks the revision again after each event that changes the prompt. If the queue fills, continue forwarding normal controls and releases, discard incomplete lesson evidence, and re-arm after the affected controls are up. |
| Demonstrations | Track SLOOP-visible learner holds and demonstration holds independently. A control stays down for as long as either source holds it. Deliver a demonstration through the particular stock consumer it exercises, holding it long enough for that consumer to act. A demonstrated note releases on its starting track. Only the learner path, including the robot acting as learner, may earn credit. |

The stock scanner runs independently of the lesson’s once-per-frame tick. Keep timestamps and capture decisions
small at the scan. Match gestures, handle timeout and change the screen in the main loop.
[Panel scan](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/hal/fm1_input.h) · [MIDI REMOTE and button handling](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_input.c) · [Audio-block key handling](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c)

**The two octave buttons already have a job.** In plain SLOOP, holding both while stopped shows the update
countdown after two seconds and enters update mode after five. Teachie Beachie uses the same pair to reopen START
after about two seconds and to leave an active lesson after about 1.5 seconds. For the first build, enter TATER
at normal startup. **Just play** restores SLOOP’s ordinary controls, including the update chord. Inside a lesson
that uses the exit gesture, keep both keys away from the stock countdown through their releases. Reopening TATER
from plain play needs a separate choice of gesture after the first card works.
[Stock startup and update chord](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/main.c) · [Reference lesson gestures](../reference/teachie-beachie-sloop3/fw/course.inc)

## How to paint and remove a card

SLOOP writes rectangles to the LCD, and some pages return early from their draw routines. Wrap the outer
`ui_draw()` call. Run SLOOP’s normal drawing and timers even underneath a card. During that pass, observe the
windows sent to the LCD, including solid fills and canvas transfers. A write intersecting the card, or a change
to the card’s contents, requires repainting the lesson after SLOOP finishes. A write outside the card costs
no extra paint.

When an overlay moves, shrinks or closes, clear its old bounds to the active theme background, set `ui.force`,
and let SLOOP redraw the current page before painting any new card. Some space between stock widgets stays
untouched even in a forced redraw. The explicit clear restores that space on dark and light themes alike.
Use the existing 59,520-byte canvas. Paint a full 240 × 240 card in two bands of 240 × 120, using the same
text origin and clipping in both. A second full-screen buffer would cost 115,200 bytes.
[Main draw call](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/main.c) · [Canvas and theme](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/gfx.c) · [LCD transfers](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/lcd.c)

With a mounted course, draw lesson text in its packed Google Sans SemiBold. Use the supplied advances, mixed
case and black-key glyph (`[@2]`), and blend the glyph against the card color. The small and large faces are
18 px at three bits per pixel and 34 px at two. With no pack, show the plain start card using SLOOP’s font.
Measure the copy in each face, including the warning to save the learner’s song before starting a lesson.
[Font format](../reference/teachie-beachie-sloop3/tools/mklessonfont.py) · [Owner’s decision on the learner’s music](../docs/first-test/QUESTIONS-BEFORE-STARTING.md)

## Computer-led and on-device lessons

Give the fit a read-only capability and identity request. Match fit and protocol version before the computer
sends a card or begins a slot transfer. Select an unused guide command in the SLOOP 2 editor namespace and
use its wire encoding. SLOOP 3 uses the prefix `7D 53 33`; SLOOP 2 uses `7D 46 4C`. An unchanged SLOOP 3
frame is ignored by SLOOP 2. Copying its guide command number 21 into a **SLOOP 2** frame would request a
user-preset erase.

In computer-led mode the computer supplies the view and follows learner events. In local mode the FM-1
interprets the pack and advances on its own. A query for the mode, lesson, step, phase and input revision
must be side-effect free, including repeated reads between a press and its release. Use an explicit handover
for computer control. Test local START with a silent computer, with the cable removed and with no pack.
[Stock editor protocol](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/web/EDITOR_PROTOCOL.md) · [Reference sender](../reference/teachie-beachie-sloop3/web/teachie_lessons.js)

## Send the pack and remember the lesson

Prefer verified-empty USR2. Identify both halves of a paired USR3+4 kit. Recognize an existing course for
replacement, distinguish an interrupted transfer from a verified-empty slot, and stop if all slots are
occupied. Check the incoming pack’s fit, lengths and integrity before BEGIN, which already erases the
destination header sector. Use writes aligned to 256 bytes, at most 256 decoded bytes each. Verify the
written payload and commit its validated header last. Before erasing a mounted slot, stop demonstrations,
detach borrowed course, font and picture data, and cancel writes queued for that mount.

The original transfer checksum covers the lessons, blank progress space and start picture. For an installed
course, validate the layout first, recompute the checksum treating only the format’s progress area as erased,
and validate progress records separately. One four-set-bit byte records a new lesson. Keep the last valid
record if power interrupts the next one. Confirm in the emulator that restarting preserves the saved lesson,
and that restoring an empty slot falls back to the plain start card. Resending must preserve the neighboring kit.
[Slot layout and owner’s choice](ROOM.md) · [Reference progress reader](../reference/teachie-beachie-sloop3/fw/course.inc)

## Evidence from this design pass

| Host check | Result and scope |
| --- | --- |
| [Control traces](experiments/control_traces.py) | Eight tests passed. They cover rapid taps, captured and forwarded releases across card changes, learner and demonstration overlap, signed reversals, stale input and queue overflow. A negative control reproduced a stuck note when ownership changed mid-press. This is a model of accepted events. |
| [Stock debounce and dispatch](experiments/stock_debounce_probe.py) | A temporary build of the pinned debounce, REMOTE and keyboard-dispatch routines matched stock at all 44 scan positions with capture disabled. A captured key stayed silent at dispatch, a sounding key received its release, and a captured REMOTE tap on a remapped button re-armed. The sound and hardware services were stubbed. |
| [LCD rectangle test](experiments/screen_probe.c) | The stock canvas and fallback font matched the expected value of every one of 57,600 pixels in each of 11 screen states. The checks caught missed overlap detection, missed clearing and the use of literal black on a colored theme. It passed the host undefined-behavior sanitizer. LCD transfers and stock page widgets were simulated. |
| [Reference pack checksum](experiments/pack_crc.py) | Built all 30 reference lessons in memory. A valid lesson record changed the raw checksum. Treating the 6,536-byte gap as erased reproduced the original. Changing a byte of lesson text or a pixel byte in the 17,284-byte picture each failed the check. |

Run from the fit root with the pinned submodule initialized. The final command takes the full reference
checkout at `4161ce1` (lessons, song and assets). The font generator uses the stock build’s Pillow dependency.

```sh
python3 port/experiments/control_traces.py
python3 port/experiments/stock_debounce_probe.py
mkdir -p build/stage4-design
python3 firmware/tools/gen_font.py build/stage4-design/felucca_font.h
cc -std=c11 -O1 -fsanitize=undefined -Ibuild/stage4-design -Ifirmware/firmware/src port/experiments/screen_probe.c -o build/stage4-design/screen_probe
build/stage4-design/screen_probe
python3 port/experiments/pack_crc.py /path/to/teachie-beachie-fm1
```

See the [five-step results](STAGE-4-RESULTS.md) for the first implementation, [integration map](SEAMS.md) for the current player, and [physical testing](HARDWARE-TRIAL.md) for checks on an instrument.
