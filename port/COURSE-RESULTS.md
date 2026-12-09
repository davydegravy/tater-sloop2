# Playing the full course on SLOOP 2.8.5

All 30 lessons in the revised course reached their own completion screens in fm1-live 0.4.0. The emulator reported 531 of the 550 numbered steps, including every learner-facing step. The remaining 19 were automatic setup steps that finished between readings. A second pass with USB disconnected reached the same completion screen for each lesson, matching the connected run pixel for pixel. [Panel test](experiments/course_walk.py) · [Unplugged test](experiments/course_unplugged.py)

The title offers **Just play** and **Start lesson**. From the four-part overview, **Lessons** opens the list and **Begin** opens the selected lesson. Turning the outlined **[SELECT]** knob browses the list. Every learner sees the explanation cards. Each lesson ends with a cheat sheet, then a completion screen naming the lesson and offering **Replay** and **Next**. The navigation test also exercised returning home, remembering the selected lesson across a restart and replaying a computer-led lesson on the FM-1. [Screens and navigation checks](evidence/course-navigation/README.md)

The current course contains 550 numbered steps and 289 instruction strips. In lessons 2–4, drum-entry prompts appear at the top so the selected sound stays visible below. Piano-roll prompts that use the NOTE and PITCH fields leave those fields visible at the top. The renderer checked 565 text variants, including hints and quiz replies, at the FM-1’s display width. [Lesson sources](COURSE-PORT.md) · [Display check](experiments/course_scene_check.py)

The revised lesson pack (SHA-256 beginning `c7790e3b`) uses 73,957 of the 81,408 bytes available in one sample slot, including the saved lesson position. The corresponding application has 2,428 bytes of flash free.

## Earlier full-course playthrough

The earlier [build 48192175077](https://github.com/davydegravy/tater-sloop2/actions/runs/48192175077) used the drum version of lesson 6. The panel test followed all 550 numbered steps. It observed 532 directly, including every learner-facing step. The other 18 were automatic setups that finished between polls. A second run replayed every lesson with virtual USB disconnected. All 30 final screens matched the connected runs pixel for pixel. A placement review on that build moved 34 instruction strips across 16 lessons. [Per-lesson results](evidence/full-course/panel-walk.tsv) · [Disconnected results](evidence/full-course/unplugged.tsv) · [Artifact checksums](evidence/full-course/artifacts.txt)

## Focused checks

In the revised lesson 6, the first lead note read E5 → D♯5 → E5 → D♯5 → E5 as the learner edited, undid, redid and undid the change. All four tracks kept playing. The other 63 boxes across the four tracks were unchanged. Comparing two recordings of the loop showed a difference for two bars after the edit. [Note and audio test](experiments/course_wrong_note.py)

The computer-led tests on the earlier build exercised lessons 2, 18 and 28, including **Show me** and advancing past a help prompt. In lessons 8 and 28 the NOTE, STEP and LEVEL frames followed the on-screen values, including both STEP ADVANCE settings in lesson 8. In lesson 2, playing the wrong drum kept the lesson on the kick prompt until the correct hit was entered. [Computer-led test](experiments/course_host_walk.py) · [Wrong-drum test](experiments/course_wrong_drum.py)

The following checks from earlier builds cover additional exercise behavior, saved music and sound. The pack was transferred over emulated USB, and installing it and choosing **Just play** preserved a marker song. [Computer-led cases](evidence/computer-course/README.md)

| Lesson | What was checked beyond reaching the end |
| --- | --- |
| 2, Sixteen boxes | A snare in box 1 kept the kick prompt waiting. Picking KICK cleared the wrong-drum reminder. Writing the kick advanced the lesson. [Readback](evidence/early-lessons/wrong-drum.tsv) |
| 8, A bass line in boxes | Reaching NOTE 2/16 completed its bottom-strip prompt without a keypress. On the later box-4 prompt, the frame responded to overshooting and turning back. Only writing a note advanced it. The LCD checks exercised both STEP ADVANCE settings. [LCD regression](experiments/course_dials.py) |
| 10, Record it live | Undo removed notes from a recorded pass. Redo restored them. The exercise accepts the native undo result even when an earlier pass left another note in place. [Early-lesson checks](evidence/early-lessons/README.md) |
| 18 and 22 | Each of six named punch effects had to be triggered afresh. A wrong effect stayed on the same prompt. On the bass track in lesson 22, recorded output verified an audible filter wobble. [Performance and sound checks](evidence/middle-lessons/README.md) |
| 24–26 | Five part labels and five listening questions landed on the expected bars in HOUSE ONE. Both quiz replies were read from the LCD. Live recording and SONG editing persisted the correct sections and their lengths. [Part and order readings](evidence/late-lessons/README.md) |
| 28, Swing and feel | The STEP and LEVEL frames responded independently. A harder hit on the wrong box left the target waiting. Stock editor readbacks identified the individual hat hits in boxes 4, 8, 12 and 16. [Hit levels](evidence/late-lessons/hat-levels.tsv) |
| 29, Keep it and share it | Saving, clearing and recalling section A produced 72 → 0 → 72 drum hits. All 64 boxes matched the saved drum notes, levels and ratchets after recall. [Section recovery](evidence/section-recall/README.md) |
| 30, The final test | Octave controls remained available during composition. Holding OCT+ through playback stopping did not finish the task. A fresh press on stopped SONG advanced it. The finished exercise retained distinct sections and their order. [Capstone regression](experiments/capstone_finish_emulator.py) |

The factory sound comparison on the first full release exercised 512 drum sounds in 32 synthesized kits. Its separate stock test suite flagged four audio routines against historical instruction-cost limits. Comparing the tagged SLOOP binary with that fitted binary gave sample playback 593 → 567, grain playback 2,387 → 2,387, drum mixing 6,811 → 6,807 and audio interrupt 268 → 268. The other 14 routines stayed within the upstream thresholds. [Audio comparison](evidence/course-audio/README.md) · [First full release](https://github.com/davydegravy/tater-sloop2/actions/runs/48166639931) · [Stock results](NOTES.md#second-github-build)

## Try it on a real FM-1

Use these checks on the FM-1 after installing the release.

1. Open the installer in Chrome, enter m-bootloader’s MIDI MODE and install TATER. After the instrument starts TATER normally, select **Send lessons to my FM-1**. Unplug USB. [Installer](https://davydegravy.github.io/tater-sloop2/webapp/installer/)
2. Choose **Start lesson** at the title and **Lessons** at the course overview. Turn **[SELECT]** to lesson 2, **Sixteen boxes**, and follow the **Begin** prompts. Check that each new kick lands on the expected beat. In lesson 3, watch the selected drum while placing the snare on boxes 5 and 13. In lesson 4, do the same for the low and high toms on 15 and 16.
3. In lesson 6, listen to the first lead note in the loop. Lower it from E5 to D♯5. Listen again after Undo brings E5 back. Redo should bring back D♯5, and a second Undo should restore E5 before you save section A.
4. Choose lesson 8. Turn **[KNOB1]** until **NOTE** reads **2/16**. The bottom prompt should advance without a keypress. On the later box-4 step, turn through 4 and back, then play the blinking key.
5. Try the two knobs together in lesson 28 and listen as the four hats change. In lesson 29, confirm you hear the drums disappear, then return when you recall A.
6. Switch the FM-1 off and on without USB. Check the last lesson in the picker. During the complete playthrough, listen for a click or dropout under a busy screen and check that colours and text stay readable at normal brightness.

[Build measurements](ROOM.md) · [Browser transfer tests](INSTALL-PAGE.md) · [All lesson sources](COURSE-PORT.md)
