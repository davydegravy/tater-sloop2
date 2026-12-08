# First-test notes

## 2026-12-07 · Unchanged SLOOP 2.8.5

The published package and the existing local copy have the same SHA-256,
`b0446effb840740a3aa5c386ce004e79334e4f833d48d82a9eb5edbfde92ae67`.
In fm1-emu 0.4.0, the published package showed the TRACKS page with four tracks at 90 BPM at 2,000 ms.
Pressing [PLAY] at 2,200 ms started the transport. At 3,150 ms the display showed the play triangle and beat 1.2.
This run used fresh emulator state and no MIDI device or saved flash file.
[Published release](https://github.com/isod89/sloop-fm1/releases/tag/v2.8.5)

The GitHub Actions workflow uses SLOOP's stock build and host tests. It selects `FELUCCA_SLICE=0`, as the tagged
`build-sloop.ps1` does. The workflow compares the rebuilt package byte for byte, retains both build and test logs,
and prints the available application space.

The compiler archive fetched from JieLi matched the independently documented SHA-256. The SDK tag resolved to
`d179b4484759423312073f5fbb232501aa491047`. All three files fetched at that commit matched the hashes in
SLOOP's `tools/build.py`. The SDK's license file says Apache-2.0. The workflow checks the hashes before building
and keeps the SDK license with the firmware artifact.
[Compiler archive checksum](https://dtnprt.github.io/chocolate/firmware/build/) ·
[SDK at the pinned revision](https://gitee.com/Jieli-Tech/fw-AC79_AIoT_SDK/tree/d179b4484759423312073f5fbb232501aa491047) ·
[Upstream licensing](https://github.com/isod89/sloop-fm1/blob/v2.8.5/LICENSING.md)

### First GitHub build

Commit `59bdb31` built the tagged source with the graphical boot logo. The application used 571,820 of 581,564
bytes, leaving 9,744 bytes. The build reported 59,340 of 98,304 bytes for RAM data and BSS, 22,772 of 29,384
bytes for low RAM, and 333,900 of 344,064 bytes for the pool.
[Build and test logs](https://github.com/davydegravy/tater-sloop2/actions/runs/47935553288)

The rebuilt package had SHA-256 `4d44c052966ecd53f43704cc50eed6788c7bd1821e868e16b4bf69437850430d`.
The update loader matched the release. Four bytes differed in the application, all in the About screen's build
date (`Nov  4 2026` in the release, `Dec  7 2026` in this build). In an in-memory copy, changing the date and
recomputing the package checksums reproduced all 610,076 bytes of the published file.

All 182 reference audio renders matched. One host test program failed to link because it lacked the header that
defines `FL_JEDEC_OK`. In fm1-emu 0.4.0 the downloaded build produced byte-identical screenshots to the release
at both 2,000 ms (TRACKS, stopped) and 3,150 ms (playing, beat 1.2).

### Second GitHub build

Commit `b855a2a` set the stock build date and supplied SLOOP's flash-chip header to the host compiler. GitHub
rebuilt the 610,076-byte package and matched it byte for byte to the published 2.8.5 release. The downloaded
artifact also matched the local release copy. The previously unlinked test program ran and all 182 reference
audio renders matched again.
[Build, comparison and host-test logs](https://github.com/davydegravy/tater-sloop2/actions/runs/47945359469)

The final downloaded artifact was replayed in fm1-emu 0.4.0 from fresh state. Both captured screens matched
the release byte for byte. TRACKS was stopped at 2,000 ms. A press of [PLAY] at 2,200 ms started the transport
and the screen showed beat 1.2 at 3,150 ms.

The host suite still returned a failure. Its target-cost check counts weighted instructions in the compiled
audio loops and allows 10% above each recorded budget. The same four routines exceeded their budgets by the
same amounts on both runs. The last change to the budget file in the tagged history was for SLOOP 2.4.

| Routine | Recorded budget | Stock 2.8.5 cost | Above budget |
| --- | ---: | ---: | ---: |
| Sample playback (`sample_render`) | 126 | 593 | 371% |
| Grain playback (`grain_render`) | 1,734 | 2,387 | 38% |
| Drum mixing (`drums_mix`) | 6,153 | 6,811 | 11% |
| Audio interrupt (`fm1_alnk0_irq`) | 174 | 268 | 54% |

Keep these stock measurements alongside the upstream thresholds when checking what TATER adds. The browser
offline test reported its expected skip because Playwright was absent.
[Upstream budget file](https://github.com/isod89/sloop-fm1/blob/v2.8.5/tests/target_budget.txt)

### Opening design for Stage 4, 2026-12-07

Host checks exercised short taps and releases, simulated LCD writes over a card and saved progress in a
30-lesson reference pack. The results determined where SLOOP must keep track of a held key, when it must
repaint a card and which bytes to check when reopening a course. The first fitted emulator build will test
the startup card and its **Just play** exit. [Design, results and commands](STAGE-4-DESIGN.md)

### First fitted start card, 2026-12-07

In fm1-emu 0.4.0, [OCT+] on the start card opened **No lessons loaded.** With [OCT-] **Just play** from
either card, TRACKS at 3,290 ms and playback after [PLAY] at 4,050 ms matched stock SLOOP 2.8.5 pixel
for pixel. [Start card](evidence/start-card/start-card.png) · [No lessons loaded](evidence/start-card/empty-course.png) ·
[TRACKS](evidence/start-card/just-play-tracks.png) · [Playing](evidence/start-card/playing.png)

Holding [OCT-] to leave the card preserved the first note’s octave. A separate [OCT-] press on TRACKS
lowered the next note one octave. The stock and fitted recordings matched across all 187,904 stereo
audio frames.

With LCD transfer timing enabled, [PLAY] started SLOOP while the card stayed intact in the captures at
2,700, 3,100 and 3,550 ms. After [OCT-] **Just play**, the playing indicator at 4,700 ms matched stock.
Hardware verification is pending. [Emulator check](experiments/start_card_emulator.py)

Build `47976931090` at `182f706` used 572,692 application bytes, 872 more than stock, and left 8,872
bytes free. It used 16 additional bytes of ordinary RAM. The package is 610,076 bytes.
[Stock build](https://github.com/davydegravy/tater-sloop2/actions/runs/47945359469) ·
[Fitted build](https://github.com/davydegravy/tater-sloop2/actions/runs/47976931090) · [Full measurements](ROOM.md)

### Five-step test, 2026-12-07

A power-cut test caught a partial final header being reported as somebody else's occupied slot. The fit now
recognises the installation mark in a separate page and allows the sender to retry. A later screenshot caught
the Google Sans completion title extending beyond the LCD. It now occupies two lines. An early [OCT+] press
also exposed a race while the computer was taking control. The connection screen now offers just [OCT-]
while the first computer-led card is in transit. [Results, traces, and remaining space](STAGE-4-RESULTS.md)

### “Hello”, 2026-12-07

Preserving SLOOP's stock artwork in a compressed form recovered 6,560 application bytes. The opening lesson now runs from a fresh local boot and under computer control, with all four sections and both fast phrases. The old five-step course still matches its original screens. The new sender queries supported course formats before it allows an older same-fit firmware to replace a course.

The local lesson left HOUSE ONE as the working song after reboot. Choosing Just play preserved the previous song. The computer-led run also captured a restorable song before loading HOUSE ONE. The new mix awaits the owner's ear on the real instrument. [Hear four bars and see the emulator results](HELLO-RESULTS.md)

## December 7, 2026 · The piano-roll NOTE dial

The first hardware-trial image runs Hello and the box-4 exercise together. The frame followed SLOOP's displayed NOTE value. The key light pulsed at the empty target and the written pattern determined completion, including when STEP ADVANCE moved the cursor on release. Both players and both preference settings passed on the emulator. This image leaves 2,860 application bytes free. [Screens and results](NOTE-DIAL-RESULTS.md)

## December 8, 2026 · First feedback from the original FM-1

The tester reported installing the trial firmware. On seeing the opening card, they asked for the Teachie Beachie layout and the title “Tater for Sloop 2.85” with the action “Start lesson”. Their follow-up was “same with the lesson complete the only thing that has a border should be a button”.

The revised title keeps the physical OCT− shortcut to the instrument. OCT+ is the only prompt it displays and lights. At lesson completion the button names sit in small rounded frames above their plain action labels. [Title](evidence/title-screen/title-screen.png) · [Lesson complete](evidence/title-screen/lesson-complete.png)

The tester also reported, “It says Knob1 to Note 2. I assume I am supposed to navigate to the second note. when I do it does not move to the next step. so I am just stuck”. They asked for the strip at the bottom on that step. The revision exposes the stock NOTE heading and explicitly asks for the box number 2/16. The original hardware report does not identify the value displayed when it stopped. [Revised prompt](evidence/title-screen/note-readout.png)

## 2026-12-08 — all 30 lessons

The integrated SLOOP 2.8.5 course includes all 540 numbered steps. The 30-lesson build uses the original factory kits, sounds and pictures. Section recording, conditional hints, two independent drum controls, four-track mixing and the final composition all use SLOOP's own instrument state. Completed hardware observations still belong to the earlier Hello/NOTE trial. The full-course owner playthrough is the remaining physical milestone. [Course results](COURSE-RESULTS.md) · [Install page](https://davydegravy.github.io/tater-sloop2/webapp/installer/)
