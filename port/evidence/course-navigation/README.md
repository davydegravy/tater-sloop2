# Choosing and replaying a lesson

The FM-1 emulator opened the installed 30-lesson course and exercised the title, overview, lesson list, opening and completion cards using panel input. It queried the guide state after each action and reused the saved flash when testing a power cycle. [Test program](../../experiments/course_navigation_emulator.py) · [Observed states](navigation.tsv)

| Screen or action | Observed result |
| --- | --- |
| Title | **[OCT−] Just play** returned to SLOOP. **[OCT+] Start lesson** opened the four-part course overview. |
| Course overview | **[OCT−] Lessons** opened the lesson list. **[OCT+] Begin** opened the selected lesson’s title card. That card offered Lessons and Begin. |
| Lesson list | The framed **[SELECT]** knob with its two-way turn icon browsed the course. Fourteen right clicks reached lesson 15. An extra click at either end left the selection at lesson 1 or 30. Home returned to the title. |
| Start lesson 2 | Both introductory explanations appeared before the track instruction, including after a turn of **[KNOB1]** in the list. |
| Leave lesson 15 | Pressing **[HOME]** during step 2 kept the lesson active. Holding **[OCT−]** and **[OCT+]** together for 1.8 seconds returned to its opening card. Rebooting retained lesson 15 in the list. |
| Complete lesson 30 | The test entered a note, stored a section, confirmed the song was finished, read the export cheat sheet and reached “The FM-1 is yours now.” The completion screen matched the original **Lesson 30** and **Done** screen with the addition of a small lesson-title caption. **Replay** began lesson 30 again. **Next** showed “That was the last lesson.” before returning to the title. An extra octave-button tap left the farewell in place. The list retained lesson 30 across a reboot. |
| Complete a computer-led lesson | After the computer presented the last stored card and marked lesson 2 complete, Replay restarted it on the instrument. Next opened lesson 3 on the instrument. After the final computer-led lesson, Next showed the same farewell. |
| Request an invalid stored card | Lesson 0, 31 or 127, step 0, step 17 in lesson 30, step 127 in lesson 1, and a stale revision all returned status 1. Each left the title and revision unchanged. The last valid card, lesson 30 step 16, returned status 0. |

[Title](title.png) · [Course overview](overview.png) · [Lesson list](last-selected.png) · [Lesson 30 complete](last-complete.png) · [Final farewell](last-farewell.png)

The test used fm1-live 0.4.0 with firmware SHA-256 `aedeea664f580187dc12858c59c937ae1e29d832c8b8159332e6569b11e2e260` and course SHA-256 `17ce1b93ae189181f6381f5c669452228a80a2aa40926ecd2bfde1526db0b6ea`. [Fitted build 48242109100](https://github.com/davydegravy/tater-sloop2/actions/runs/48242109100)
