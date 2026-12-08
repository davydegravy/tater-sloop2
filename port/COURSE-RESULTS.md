# Playing the full course on SLOOP 2.8.5

All 30 lessons reached **Lesson complete** on the fitted FM-1 in fm1-live 0.4.0. The pack contains 540 numbered steps. The ordinary runs started from the title and lesson picker, used the physical panel controls, and recorded the firmware's response before every scheduled gesture or answer. Some numbered steps are short setups or belong to alternate routes. The table reports how many the observer saw in each run. [Per-lesson results](evidence/full-course/panel-walk.tsv) · [Alternate routes](evidence/early-lessons/README.md)

A second run of every lesson replayed the same panel movements with USB disconnected. Each final LCD matched the corresponding observed completion screen pixel for pixel. [Disconnected results for all 30](evidence/full-course/unplugged.tsv) · [Replay script](experiments/course_unplugged.py)

The pack was sent over emulated USB to a free sample slot with the same sender used for the instrument. Installing the pack and choosing **Just play** preserved the marker song on that virtual FM-1. Selecting a lesson loaded its own musical setup. The computer-led tests also compared the saved working loop, the four sections and their playing order with the originals. [Computer-led cases and help](evidence/computer-course/README.md)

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

The chooser reached lessons 1, 15 and 30 with real SELECT detents. A power cycle reopened it at the last started lesson. The beginner and experienced paths both worked. The factory sound comparison exercised all 512 drum sounds in the 32 kits. [Navigation and restart](evidence/course-navigation/README.md) · [Audio comparison](evidence/course-audio/README.md)

The install files come from source commit `95949e9`. The fitted application has 3,076 bytes of flash free. The course uses 71,343 of 81,408 bytes in one sample slot, including room to remember the lesson. [Verified GitHub build](https://github.com/davydegravy/tater-sloop2/actions/runs/48165529359) · [Installer and course checksums](https://davydegravy.github.io/tater-sloop2/firmware/SHA256SUMS)

The `main` build reproduced the published firmware and lesson checksums. SLOOP’s separate stock test suite flags four audio routines against its historical instruction-cost limits. Comparing the tagged binary with the fitted binary gives sample playback 593 → 567, grain playback 2,387 → 2,387, drum mixing 6,811 → 6,807 and the audio interrupt 268 → 268. The other 14 routines stayed within the upstream thresholds. These are static instruction scores. The playback comparison above measured actual audio. [Fitted build](https://github.com/davydegravy/tater-sloop2/actions/runs/48166639931) · [Unchanged stock results](NOTES.md#second-github-build)

## Try it on a real FM-1

The physical trial to date used the earlier Hello and NOTE-dial build. The complete course still needs the owner's playthrough. Start with these checks on the original FM-1 and record newer-panel results separately.

1. In Chrome, install the fitted firmware. After it restarts into Tater, select **Check FM-1 and send lessons**. Unplug USB. [Installer](https://davydegravy.github.io/tater-sloop2/webapp/installer/)
2. Press **OCT+** at the title. Turn **SELECT** to lesson 2, **Sixteen boxes**, and press **OCT+** to begin. Check that the four kicks sound and that the LEDs are easy to follow.
3. Choose lesson 8. Turn **KNOB1** until **NOTE** reads **2/16**. The bottom prompt should advance without a keypress. On the later box-4 step, turn through 4 and back, then play the blinking key.
4. Try the two knobs together in lesson 28 and listen as the four hats change. In lesson 29, confirm you hear the drums disappear, then return when you recall A.
5. Switch the FM-1 off and on without USB. Check the last lesson in the picker. During the complete playthrough, listen for a click or dropout under a busy screen and check that colours and text stay readable at normal brightness.

[Build measurements](ROOM.md) · [Browser transfer tests](INSTALL-PAGE.md) · [All lesson sources](COURSE-PORT.md)
