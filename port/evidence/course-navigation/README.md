# Choosing and replaying a lesson

The FM-1 emulator opened the installed 30-lesson course and exercised the title, overview, lesson list, opening and completion cards using panel input. It queried the guide state after each action and reused the saved flash when testing a power cycle. [Test program](../../experiments/course_navigation_emulator.py) · [Observed states](navigation.tsv)

| Screen or action | Observed result |
| --- | --- |
| Title | **[OCT−] Just play** returned to SLOOP. **[OCT+] Start lesson** opened the four-part course overview. |
| Course overview | **[OCT−] Lessons** opened the lesson list. **[OCT+] Begin** opened the selected lesson’s title card. That card offered Lessons and Begin. |
| Lesson list | The framed **[SELECT]** knob with its two-way turn icon browsed the course. Fourteen right clicks reached lesson 15. An extra click at either end left the selection at lesson 1 or 30. Home returned to the title. |
| Start lesson 2 | Both introductory explanations appeared before the track instruction, including after a turn of **[KNOB1]** in the list. |
| Leave lesson 15 | Pressing **[HOME]** during step 2 kept the lesson active. Holding **[OCT−]** and **[OCT+]** together for 1.8 seconds returned to its opening card. Rebooting retained lesson 15 in the list. |
| Complete lesson 30 | The test entered a note, stored a section, confirmed the song was finished and advanced through the final recap. The completion screen named lesson 30 and its title. Replay began lesson 30 again. Next returned to the course title. The list retained lesson 30 across a reboot. |
| Complete a computer-led lesson | After the computer presented the last stored card and marked lesson 2 complete, Replay restarted it on the instrument. Next opened lesson 3 on the instrument. |
| Request an invalid stored card | Lesson 0, 31 or 127, step 0, step 17 in lesson 30, step 127 in lesson 1, and a stale revision all returned status 1. Each left the title and revision unchanged. The last valid card, lesson 30 step 16, returned status 0. |

[Title](title.png) · [Course overview](overview.png) · [Lesson list](last-selected.png) · [Lesson 30 complete](last-complete.png)

The test used fm1-live 0.4.0 with firmware SHA-256 `72d720634e40ef34f1a7c7b581436960dd43d4d1e5591379f592d306712394b3` and course SHA-256 `67bc428e8545aaccd2bee9a1c34233eb5b1838303d1497aca9d85798b3f4ab42`. [Fitted build 48192175077](https://github.com/davydegravy/tater-sloop2/actions/runs/48192175077)
