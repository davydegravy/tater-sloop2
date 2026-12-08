# “Hello” on the SLOOP 2.8.5 emulator

The packed lesson starts with HOUSE ONE section C and the lead track selected. The learner works through the cards on the FM-1, starts and stops SLOOP, echoes two melodies, and sets off the final fast run with a silent key. The standalone test runs with the USB cable absent from boot through completion. A separate run queries the device's current step while the same panel inputs are replayed.

![Actual lesson screens and completion](steps.png)

Step 1 loads the song. The contact sheet starts with step 2 and follows the authored order through completion. The second fast run in step 21 keeps the preceding FASTER screen. [Lesson](../../../lessons/01-hello.md) · [Screen comparison against Teachie Beachie](presentation.md)

## What the emulator checked

| Check | Evidence |
| --- | --- |
| Standalone progression | All 22 steps after setup appeared in order before the completion screen. An unrelated white key and the wrong black key left their cards in place. The unplugged run with timed LCD transfers reached the same completion pixels as the observed run. [Local state trace](local-states.tsv) |
| Four bars | The physical [PLAY] button started stock transport and later stopped it. The separate MIDI clock stream at 24 ticks per quarter note bracketed the four-bar transition at 122 BPM. See the measured times below. The computer-led test also stopped the clock partway through the wait and resumed it. [Computer-led observations](host-observations.tsv) |
| Melody and silent key | Stock MIDI output delivered every note and release of the three-note phrase, five-note phrase and both 24-note fast runs. The first two learner notes after the first run were playable. The F3 tap in FASTER produced only the expected second run, beginning on A3. [MIDI notes and times](melody-notes.tsv) |
| Live screen underneath the strip | With timed LCD transfers, the top 205 rows changed as the playheads moved. The 35-pixel bottom instruction stayed identical between samples of the same step. The stock [HOME] lamp remained lit in all 14 samples. [PLAY] also pulsed while the stop prompt was showing. [LED sample log](strip-panel.tsv) |
| Computer leads | The computer used stock editor reads to save the prior song before setup, then chose when to present the next card using real panel input and musical time. Both play modes produced identical pixels for sampled steps 3 and 14 and the completion card. [Host evidence](host.md) |

## What happens to the previous song

Before the lesson, the test used SLOOP's editor commands to write a different tempo and first bass note into each original section. Sections A–D held 93/42, 97/46, 101/49 and 107/54 (BPM/MIDI note). The working loop held 111/58, with track 3 selected. All five markers survived a separate boot. Sending the course preserved these five projects and their song order.

Choosing **Just play** also kept the original 111 BPM loop and its four saved sections. Starting the lesson replaced the working loop and all four sections. Every saved section matched its native 3,816-byte HOUSE ONE project, including the on-disk checksum, preset values, velocities, drum lanes, ties and empty steps. The working loop contained section C's notes on all four tracks. After a power cycle the stock editor reported 122 BPM and the lead (track 2) selected, with the ordinary TATER welcome screen showing. The device kept the lesson song after completion and reboot. The computer-led path also saved a separate restorable copy of the original song before replacement.

| Section | Bass note starts | Lead note starts | Three-note chord starts | Occupied drum steps | Individual drum hits |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 20 | 0 | 0 | 64 | 72 |
| B | 20 | 0 | 20 | 64 | 72 |
| C and the working loop | 20 | 22 | 20 | 64 | 72 |
| D | 0 | 22 | 20 | 56 | 56 |

[Listen to four bars of HOUSE ONE](house-one-section-c.flac) · [Recording details](song.md)

All four tracks have 64 steps per section. The song order is A, B, C, C, D, C, each for four bars. The emulator read back MONO BASS, FM PLUCK and M1 PIANO on the three synth tracks. The paired-kit transfer checks are in [Stage 4 storage](../storage/README.md).

## Reproduce

Use fm1-live 0.4.0 and the build artifact's firmware and course. Every test operates on a new virtual flash image. The default local run takes actual LCD and LED snapshots. The host script uses a deterministic panel and USB timeline, then checks the public host client's requests against every real reply.

```sh
mkdir -p build/hello-verify
python3 -B port/experiments/hello_emulator.py "$FM1_LIVE" "$FWSC" "$HELLO_PACK" \
  build/hello-verify/seed build/hello-verify/evidence --seed-only
python3 -B port/experiments/hello_emulator.py "$FM1_LIVE" "$FWSC" "$HELLO_PACK" \
  build/hello-verify/local build/hello-verify/evidence --seed build/hello-verify/seed/installed.bin
```

[Local walkthrough and assertions](../../experiments/hello_emulator.py) · [Song fixture and flash reader](../../experiments/hello_song_emulator.py) · [Computer-led walkthrough](../../experiments/hello_host_emulator.py)

## Measured build

Final firmware source `cc556ac` was built in [Actions run 47989175175](https://github.com/davydegravy/tater-sloop2/actions/runs/47989175175). The application used 576,800 of 581,564 bytes, leaving 4,764 free. The lesson pack measured 21,214 bytes. Its sender read capabilities, format support and the slot inventory over USB, chose USR2, and received a successful reply for each actual transfer request.

| Artifact | SHA-256 |
| --- | --- |
| Firmware | `d7136506f66f1fb635cf2f309e8a8126e6e8e21fdf8e383f3fdcc490e6d928f2` |
| Hello course | `7732e8f4cf5d4c45b6c287e13f0c3833b562497586d686dfcef567159ac3631b` |

MIDI Start arrived at 11,206 ms and MIDI Stop at 20,409 ms. The last sampled listening card appeared at 19,042 ms, after 383 clock ticks. The first sampled stop card appeared at 19,122 ms, after 387 ticks. Four bars are 384 ticks. The two slow melodies spaced their notes 377–383 ms apart with 261–267 ms sounding. Both fast runs spaced notes 69–75 ms apart with 46–53 ms sounding. These are times from the emulator’s USB trace. A listening session on the physical FM-1 remains pending.
