# Song parts, swing and the final exercise

The FM-1 emulator played lesson 24 from its own installed course. The native SONG transport and each of the first five lesson strips agreed at the first bar of the part. On the second listen, each quiz card also appeared during the section it asked about. The correct and incorrect decisions below each led to the next part and a completed lesson. [Firmware build](https://github.com/davydegravy/tater-sloop2/actions/runs/48165529359) · [Stock transport readings](parts.tsv) · [Test script](../../experiments/song_parts_emulator.py)

| Part | Intro | Verse | Chorus | Break | Final chorus |
| --- | --- | --- | --- | --- | --- |
| First bar of the part | 1 | 5 | 9 | 17 | 21 |
| Section | A | B | C, then C | D | C |
| Bar when the quiz asked about it | 1 | 6 | 10 | 18 | 22 |

| Answering Intro | Answering Chorus during the intro |
| --- | --- |
| ![The FM-1 replies Yes](correct.png) | ![The FM-1 explains that only beat and bass make this the intro](wrong.png) |

On lesson 25's recording test, the saved order was A for two bars, B for two, then C for one. On lesson 26's manual SONG test, tapping SAVE on SONG persisted the learner's four entries as A for four bars, B for four, C for eight and D for four. The earlier playback-only instruction left the previous order in flash. [Saved orders and occupied boxes](saved-orders.json) · [Native readback check](../../experiments/course_late_probe.py)

In lesson 28, the stock editor read all four target hat hits before the first change and after each change. Boxes 4, 8, 12 and 16 started SOFT. Each turned HARD during its own step while the later targets stayed SOFT. Twenty reads checked the HAT lane, including its individual hit level. [Hat readings](hat-levels.tsv)

The final exercise's test performer entered notes on all three synth tracks and wrote three distinct drum patterns. Saved A, B and C had 4, 6 and 8 occupied drum boxes, respectively, and the saved order played A, B and C for four bars each. A separate run used the goal-card shortcut, chose “Not yet” after saving, composed again, and finished. The guide left octave control available during free work. On TRACKS, OCT+ transposed the same white key by twelve semitones. Pressing OCT+ on SONG during playback kept the free step active. A fresh press on stopped SONG advanced to the separate section-save step. [Octave, finish and saved-section check](../../experiments/capstone_finish_emulator.py)

Lesson 29's independent stock check covers clearing and recalling a saved section. It read all 64 drum boxes before and after recall. [Section recall](../section-recall/README.md)
