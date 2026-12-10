# Playing the full course on SLOOP 2.8.5

All 30 lessons in the [updated course](https://github.com/davydegravy/tater-sloop2/actions/runs/48436407427) reached their completion screens in fm1-live 0.4.0. The panel test observed 524 of the 544 numbered steps, including every learner-facing step. The 20 remaining steps were automatic setups. A second pass replayed all 30 lessons with USB disconnected and matched every completion screen pixel for pixel. [Panel test](experiments/course_walk.py) · [Unplugged test](experiments/course_unplugged.py)

The title offers **Just play** and **Start lesson**. From the four-part overview, **Lessons** opens the list and **Begin** opens the selected lesson. Turning the outlined **[SELECT]** knob browses the list. Every learner sees the explanation cards. Each lesson includes a closing cheat sheet. The completion screen shows the lesson number, **Done**, the lesson title and the **Replay** and **Next** choices. The last lesson follows its export cheat sheet with “The FM-1 is yours now.” The navigation test also exercised returning home, remembering the selected lesson across a restart and replaying a computer-led lesson on the FM-1. [Screens and navigation checks](evidence/course-navigation/README.md)

On TATER screens and lesson strips, the 14 panel button labels use SLOOP’s **HIGH** backlight level. A button the lesson points to flashes at full brightness, then returns to the backlight level between pulses. **Just play** restores the saved **LIGHTS** setting and defaults to **HIGH** when there is no saved preference. The independent **KEYS** setting still controls which piano keys are backlit. The [panel backlight test](experiments/lesson_backlight_emulator.py) measured all 14 labels at HIGH on the idle title, lesson cards, an instruction strip and the completion screen. It also checked button and piano-key pulses and restored settings in **Just play**. The [earlier measurements](evidence/panel-lights/README.md) show the previous behavior, when the labels went dark between pulses.

The current course contains 544 numbered steps and 284 instruction strips. In lessons 2–4, drum-entry prompts appear at the top so the selected sound stays visible below. In lesson 6, the Undo and Redo prompts appear at the bottom so SLOOP’s confirmation stays visible at the top. Piano-roll prompts leave the NOTE and PITCH fields visible when the learner needs them. The display test rendered 563 text variants, including hints and quiz replies, at the FM-1’s display width. [Lesson sources](COURSE-PORT.md) · [Display check](experiments/course_scene_check.py)

The [firmware with the TATER photo](https://github.com/davydegravy/tater-sloop2/actions/runs/48408293766) (SHA-256 beginning `05c8fb8b`) leaves 1,604 bytes of application flash free. Lesson 25’s live-chain exercise uses this same firmware. For an FM-1 running that build, send the updated lesson pack in step 2. Its SHA-256 starts with `afafb6a2` and it uses 74,337 of the 81,408 available bytes in one sample slot. Replacing the pack resets the selected lesson to 1. Use the lesson list to return to 25.

In the emulator, the photo and mixed-case **for Sloop 2.8.5** caption appeared at power-on and on the welcome menu, both with and without a course. A firmware-only update from the previous release preserved the working song, sections, song order and the remembered lesson. This test kept the same lesson pack during the firmware update.

The [contributor example](fixtures/credits/example.credits.json) adds an artist introduction and a YouTube video after the cheat sheet. The [credits test](experiments/credits_emulator.py) exercised the example through both the standalone and computer-led players. The cards matched their expected images in both modes, and replay and completion remained available. [How to credit a lesson](CREATE-A-LESSON.md#add-a-credits-page)

## Earlier full-course playthrough

[Build 48192175077](https://github.com/davydegravy/tater-sloop2/actions/runs/48192175077) used an earlier version of lesson 6 with one extra kick. The panel test followed all 550 numbered steps. It observed 532 directly, including every learner-facing step. The other 18 were automatic setups that finished between polls. A second run replayed every lesson with virtual USB disconnected. All 30 final screens matched the connected runs pixel for pixel. A placement review on that build moved 34 instruction strips across 16 lessons. [Per-lesson results](evidence/full-course/panel-walk.tsv) · [Disconnected results](evidence/full-course/unplugged.tsv) · [Artifact checksums](evidence/full-course/artifacts.txt)

## Focused checks

In lesson 6, the emulator recorded the extra kicks on boxes 2, 6 and 10 while the other tracks and drum sounds stayed unchanged. The recording differed from the original beat for two bars. Undo removed the kick on 10, Redo brought it back, and the final cleanup restored the original bar in saved section A. [Three-kick test](experiments/course_three_kicks.py)

In lesson 23, the stock sequencer stored and recalled the original beat in A and the learner’s kick edit in B. Holding **[GLO]** and tapping **[10]** on B brings in snares on boxes 14 and 16 of the next bar. A comparison of the rendered audio confirmed that the fill changes that bar and the regular groove returns. [Setup and audio checks](experiments/course_setup_host.c)

In lesson 19, an echo throw advanced the prompt when the learner pressed **[FX]** first, pressed **[OCT+]** first, or pressed them together. A brief 28 ms overlap also counted. Neither button alone nor a reverb throw advanced the prompt. The emulator read the live effect from SLOOP, verified that it cleared on release, and followed each run through the cheat sheet to completion. [Echo throw test](experiments/echo_throw_emulator.py)

Lesson 25 now teaches a temporary live chain. One continuous hold of **[SAVE]** and white keys **[1]**, **[2]**, **[3]** choose the intro, verse and chorus. Releasing **[SAVE]** starts the chain, and **[PLAY]** stops it whenever the learner is ready. The exercise uses one-bar sections so the three sounds come around quickly. The [live-chain test](experiments/section_chain_emulator.py) checks the sequencer’s actual section order and the lesson prompts separately. Lesson 26 teaches how to write and save a permanent arrangement.


In lesson 26, pressing **[PLAY]** early did not satisfy the save or playback checks. The emulator recovered by stopping, saving the A4/B4/C8/D4 order, selecting song mode and starting the arrangement. [Lesson 26 test](experiments/song_editor_playback_emulator.py)

The computer-led tests on the earlier build exercised lessons 2, 18 and 28, including **Show me** and advancing past a help prompt. In lessons 8 and 28 the NOTE, STEP and LEVEL frames followed the on-screen values, including both STEP ADVANCE settings in lesson 8. In lesson 2, playing the wrong drum kept the lesson on the kick prompt until the correct hit was entered. [Computer-led test](experiments/course_host_walk.py) · [Wrong-drum test](experiments/course_wrong_drum.py)

The following checks from earlier builds cover additional exercise behavior, saved music and sound. The pack was transferred over emulated USB, and installing it and choosing **Just play** preserved a marker song. [Computer-led cases](evidence/computer-course/README.md)

| Lesson | What was checked beyond reaching the end |
| --- | --- |
| 2, Sixteen boxes | A snare in box 1 kept the kick prompt waiting. Picking KICK cleared the wrong-drum reminder. Writing the kick advanced the lesson. [Readback](evidence/early-lessons/wrong-drum.tsv) |
| 8, A bass line in boxes | Reaching NOTE 2/16 completed its bottom-strip prompt without a keypress. On the later box-4 prompt, the frame responded to overshooting and turning back. Only writing a note advanced it. The LCD checks exercised both STEP ADVANCE settings. [LCD regression](experiments/course_dials.py) |
| 10, Record it live | Undo removed notes from a recorded pass. Redo restored them. The exercise accepts the native undo result even when an earlier pass left another note in place. [Early-lesson checks](evidence/early-lessons/README.md) |
| 18 and 22 | Each of six named punch effects had to be triggered afresh. A wrong effect stayed on the same prompt. On the bass track in lesson 22, recorded output verified an audible filter wobble. [Performance and sound checks](evidence/middle-lessons/README.md) |
| 24–26 on the earlier course | Five part labels and five listening questions landed on the expected bars in HOUSE ONE. Both quiz replies were read from the LCD. Live recording and SONG editing persisted the correct sections and their lengths. [Part and order readings](evidence/late-lessons/README.md) |
| 28, Swing and feel | The STEP and LEVEL frames responded independently. A harder hit on the wrong box left the target waiting. Stock editor readbacks identified the individual hat hits in boxes 4, 8, 12 and 16. [Hit levels](evidence/late-lessons/hat-levels.tsv) |
| 29, Keep it and share it | Saving, clearing and recalling section A produced 72 → 0 → 72 drum hits. All 64 boxes matched the saved drum notes, levels and ratchets after recall. [Section recovery](evidence/section-recall/README.md) |
| 30, The final test | Octave controls remained available during composition. Holding OCT+ through playback stopping did not finish the task. A fresh press on stopped SONG advanced it. The finished exercise retained distinct sections and their order. [Capstone regression](experiments/capstone_finish_emulator.py) |

The factory sound comparison on the first full release exercised 512 drum sounds in 32 synthesized kits. Its separate stock test suite flagged four audio routines against historical instruction-cost limits. Comparing the tagged SLOOP binary with that fitted binary gave sample playback 593 → 567, grain playback 2,387 → 2,387, drum mixing 6,811 → 6,807 and audio interrupt 268 → 268. The other 14 routines stayed within the upstream thresholds. [Audio comparison](evidence/course-audio/README.md) · [First full release](https://github.com/davydegravy/tater-sloop2/actions/runs/48166639931) · [Stock results](NOTES.md#second-github-build)

## Making and saving a song in lesson 30

**Keep song** preserves the current loop, saved sections and song order. **Start empty** explicitly clears them. During composition and the optional save step, pressing **[SAVE]** with **[1]** once cannot replace the loop with a stored section. Use **[SAVE]** and **[5]** to save A. If the slot is occupied, SLOOP asks for that same save key again. The lesson lets the learner continue with **[OCT+]** without writing any section. The final listen plays a complete saved order when one exists and the working loop otherwise. [Save and finish test](experiments/capstone_finish_emulator.py) · [Section recall and chain test](experiments/capstone_sections_emulator.py)

The small **SONG [OCT+]** reminder remains in the top left during free composition. On the release build, none of the 486 LCD transfers during the composing test overwrote the corner. The reminder did not repaint while the test moved between TRACKS, SEQ and SONG, played music, and stopped. All 112 transfers in the following test also left the full-width save strip intact. It checks for even a temporary overwrite of the reminder, verifies that native screen content beside and below it continues updating, and compares both the reminder and the following save strip with the authored artwork. [Timed display test](experiments/corner_overlay_emulator.py)

## Try it on a real FM-1

Use these checks on the FM-1 after installing the release.

1. Open the locally served [installer](INSTALL-PAGE.md) in Chrome. If your FM-1 already runs the current TATER for SLOOP 2.8.5, go straight to **Send lessons to my FM-1**. For a fresh install, follow step 1 in m-bootloader’s MIDI MODE first. Send the lessons with TATER running and unplug USB when setup is complete.
2. Choose **Start lesson** at the title and **Lessons** at the course overview. Turn **[SELECT]** to lesson 2, **Sixteen boxes**, and follow the **Begin** prompts. Check that each new kick lands on the expected beat. In lesson 3, watch the selected drum while placing the snare on boxes 5 and 13. In lesson 4, do the same for the low and high toms on 15 and 16.
3. In lesson 6, listen for double kicks on beats one, two and three. Undo should remove the kick in box 10, and Redo should bring it back. Undo once more, then tap boxes 2 and 6 to remove those extra kicks. Listen for the original beat before saving section A.
4. Choose lesson 8. Turn **[KNOB1]** until **NOTE** reads **2/16**. The bottom prompt should advance without a keypress. On the later box-4 step, turn through 4 and back, then play the blinking key.
5. Try the two knobs together in lesson 28 and listen as the four hats change. In lesson 29, confirm you hear the drums disappear, then return when you recall A.
6. On the welcome screen and a lesson strip, check that you can read the button labels between flashes. Choose **Just play** and check that your usual **LIGHTS** and **KEYS** settings are still in effect.
7. Switch the FM-1 off and on without USB. Check the last lesson in the picker. During the complete playthrough, listen for a click or dropout under a busy screen and check that colours and text stay readable at normal brightness.

[Build measurements](ROOM.md) · [Browser transfer tests](INSTALL-PAGE.md) · [All lesson sources](COURSE-PORT.md)
