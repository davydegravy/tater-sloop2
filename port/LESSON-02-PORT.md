# Lesson 2 on SLOOP 2.8.5 · Sixteen boxes

The learner hears KICK on the lowest white key, opens the drum grid and writes four kicks on the same row. The stock grid supports the original exercise. The trial pack’s second item is a separate piano-roll exercise. [SLOOP 2.8.5 author draft](drafts/02-sixteen-boxes.md) · [Original lesson and tester notes](https://github.com/davydegravy/teachie-beachie-fm1/blob/4161ce105278a488a879e7eae73b8170327b51e3/tutorial/lessons/02-sixteen-boxes.md) · [Course inventory](COURSE-PORT.md)

## Words and panel actions

In step 4 change “Turn [ALGORITHM] to track 5: the drums.” to “Turn [ALGORITHM] / right to track 4 (drums).” In its hint change “track 5 is lit” to “track 4 is lit”. Its demonstration takes three rightward clicks from bass. The opening setup mutes bass, lead and chords, the three accompaniment tracks in the fitted HOUSE ONE. [Four-track arrangement](evidence/hello/song.md)

Keep “drum grid” on screen. In the original internal instructions, `STEPS` in steps 6 and 8 means the **grid page of the DRUMS screen** on this firmware. The instrument highlights “grid”, “kit” or “sound” beside the kit name. On the grid, white keys silently toggle the selected sound’s boxes. Knob audition has a separate DRUM PREVIEW preference. The 4 × 4 pads on the kit page serve a different exercise. [Tagged guide](https://github.com/isod89/sloop-fm1/blob/v2.8.5/GUIDE.md#the-drums-screen) · [Screen drawing and grid input condition](../firmware/firmware/src/ui_studio.c)

The [display previews and measurements](evidence/sixteen-boxes/README.md) show why the track-selection prompt fits below the four tracks and the kick-entry prompts fit above the drum grid.

## Step-by-step acceptance

| Step | What the fitted lesson must do |
| ---: | --- |
| 1 | Load HOUSE ONE and its four saved sections. Use the first bar of C as the working loop, with all drum lanes empty and bass, lead and chords muted. Start stopped on TRACKS with bass selected. Enter the grid later with KICK selected and boxes 1–16 visible. |
| 2 | On the beginner path, show the card recalling lesson 1 and wait for OCT+ (“Go”). Skip it on the experienced path. |
| 3 | On the beginner path, show the walking-light explanation and wait for OCT+ (“Next”). Skip it on the experienced path. The route marker is metadata. |
| 4 | Let ALGORITHM select the stock track. Advance when drums is selected. On tracks 1–3 keep the prompt and track-4 hint available. |
| 5 | On TRACKS, pass a fresh tap of the lowest white key (F3) to the drum engine so KICK sounds. Other keys may sound but leave the prompt up. This tap leaves the pattern empty. |
| 6 | Pass a tap of SEQ to SLOOP. Advance when the actual DRUMS grid is open. Distinguish its kit and sound pages, menus and the held SEQ layer. |
| 7 | Show the 16-box card, including the explanation that a grid tap is silent. OCT+ advances. |
| 8 | Point to white key 1. A tap toggles the stock step. Advance when KICK occupies box 1. A hit on a different lane leaves the prompt up. For the wrong sound, use the original “Another drum is picked. / Tap the blinking key.” and blink the first black key until KICK is selected. |
| 9 | Show “Press [PLAY]. / Watch the light walk.” once. Pass PLAY through, observe running transport, then count two playing bars. Paused time contributes zero beats. |
| 10 | Blink whichever of boxes 1, 5, 9 and 13 still lack KICK. Advance when all four contain KICK, in any order. Accept additional hits. If the learner removes the first kick, blink 1 again. Apply the same wrong-lane recovery as step 8. |
| 11 | Show the timed reply “Good.” |
| 12 | Show the four-on-the-floor card and wait for OCT+. |
| 13 | Keep the stock grid active for free editing. OCT+ (“Done”) advances once and consumes that button gesture. The robot’s tap on box 7 exercises free editing in the test. A learner can press Done immediately. |
| 14 | Unmute the three synths and ensure playback is running. Preserve the learner’s working drum pattern, including extra or removed kicks. If already playing, preserve the running transport. |
| 15 | Show “Your kick. / Now with the band.” for four playing bars. The learner hears their edited kick alongside the first bar of the three synth parts. |
| 16 | Forward PLAY and observe the stopped transport before advancing. |
| 17 | Show the closing sequencer card. OCT+ (“Done”) completes the lesson. |

The first black key selects the KICK / KICK 2 pair. Recovery needs to observe which member is selected. The tagged firmware exposes grid visibility and the lane-specific hit that drives each white key’s LED. [Grid and pad controls](../firmware/GUIDE.md#the-drums-screen) · [White-key lights and grid events](../firmware/firmware/src/ui_input.c) · [Original hints and beginner routing](https://github.com/davydegravy/teachie-beachie-fm1/blob/4161ce105278a488a879e7eae73b8170327b51e3/tutorial/tp/lesson.py)

## What runs today

The same physical panel gestures ran on both stock and fitted SLOOP in the emulator. On TRACKS the lowest white key sounded a kick. On the grid, it toggled box 1 in silence. Reading all sixteen boxes after playing, switching from KICK to SNARE and back, and toggling individual hits confirmed KICK on 1, 5, 9 and 13. [Panel captures and test](evidence/sixteen-boxes/panel.md)

Six source steps already run on the current firmware. A disposable six-step pack kept their original fields and their order (7, 11, 12, 15, 16, 17). The standalone player showed the 16-box card, the timed “Good.” reply and the four-on-the-floor card. The four-bar listening strip stayed up while playback was paused, advanced after playback resumed, and the closing card completed on OCT+. The test read the player state over the emulator's virtual USB. The setup, drum exercises and beginner routing are outside this subset. [Firmware used](https://github.com/davydegravy/tater-sloop2/actions/runs/48157318905)

## Dependencies and checks

- The existing fit packs ordinary cards, OCT+ on cards, a timed reply, transport checks and standalone bar waits. It still needs the two setup actions, conditional cards, selecting drums, the TRACKS audition, grid detection, lane-qualified hit checks and their hints, a transport condition followed by a wait on the same prompt, and free editing with OCT+ on a strip. A step-by-step compile of the author draft accepted steps 7, 11, 12, 15, 16 and 17 as written. Steps 2 and 3 currently render the beginner marker as literal text. Step 13 puts its Done instruction on a strip, which the scene compiler rejects as an answer location. [Fitted words](WORDS.md) · [Sequence compiler](../tools/tater_sequence.py) · [Scene compiler](../tools/tater_scene.py) · [Setup dictionary](pack_lesson.py)
- In the emulator, run both experience paths. Exercise a wrong track and white key, a wrong page and lane, and turning off a required hit. Check the missing-key lights, fresh OCT+ presses, and that pausing either bar wait freezes its count. Snapshot the edited pattern before step 14 and compare afterward. Check that saved sections A–D and song order still represent the full HOUSE ONE arrangement. Lesson 2 has no learner save or export action. [HOUSE ONE setup behavior](WORDS.md)
- On the FM-1, listen for the difference between the immediate KICK on TRACKS and silent box entry before PLAY. Check that the strip leaves the walking light and required boxes readable, that the indicated physical keys agree with the display, and that the learner’s altered pattern continues when the band enters.

## Stock emulator music check

On 2026-12-08, fm1-live 0.4.0 started with fresh virtual flash and the published SLOOP 2.8.5 firmware (SHA-256 `b0446effb840740a3aa5c386ce004e79334e4f833d48d82a9eb5edbfde92ae67`). The stock editor loaded the four HOUSE ONE sections and song order, then a one-bar working copy of C with bass selected. All four tracks had 16 steps at 122 BPM. Bass, lead and chords contained 5, 4 and 5 note starts and were muted. The drum track was empty. [Reproducible probe](experiments/sixteen_boxes_song.py) · [Reference Hello capture](evidence/hello/song.md)

The probe added KICK in boxes 1, 5, 9 and 13 plus free-play box 7. With the sequencer running, it unmuted the three synths using GLO and their white keys. The editor reported running transport and the transition from three muted tracks to none. All five kicks survived the band entrance and a stop. Saved sections A–D and song order matched the original four-section arrangement byte for byte.

| Stereo capture | RMS, signed 16-bit PCM units |
| --- | ---: |
| Empty drums, three synths muted | 0.00 |
| Kicks before the band | 929.46 |
| Kicks alone over the later comparison interval | 938.30 |
| Kicks and the three synths over that same interval | 2,340.48 |

The kick-only and band recordings matched sample for sample in the three-second window preceding the entrance. This exercises the stock musical behavior through the editor and panel. The lesson’s automatic setups in steps 1 and 14 still need an integrated player run.

From the fit checkout, give the probe the emulator, published firmware and a fresh output directory. It generates its own HOUSE ONE flash through the stock editor.

```sh
python3 -B port/experiments/sixteen_boxes_song.py "$FM1_LIVE" "$STOCK_FWSC" \
  build/sixteen-boxes-song
```
