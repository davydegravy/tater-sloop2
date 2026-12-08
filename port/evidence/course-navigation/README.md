# Choosing a lesson and returning to it

The FM-1 emulator opened the 30-lesson pack at its title. The test used separate physical SELECT detents and octave-button presses to choose lessons 1, 15 and 30. It read the guide state after each action. Reboots used the flash file the preceding panel run had written. [Test program](../../experiments/course_navigation_emulator.py) · [Observed states](navigation.tsv)

| Action | Result |
| --- | --- |
| At the title, press OCT+, then turn SELECT. | The chooser opened on lesson 1. Fourteen right clicks reached lesson 15. At the ends, one extra click left on 1 or right on 30 stayed at that lesson. |
| In lesson 2's chooser, turn KNOB1 left for beginner or right for experienced. | Beginner opened step 2 and showed both introductory cards. Experienced opened the track instruction at step 4. |
| Open lesson 15 and tap HOME, then hold both octave buttons for 1.8 seconds. | HOME kept the learner at step 2. Holding both octave buttons returned to the chooser on lesson 15. |
| Power the emulator off and reopen the chooser. | Lesson 15 was remembered. A separate run completed lesson 30, restarted the emulator, and reopened on 30. |
| At the final lesson, enter a note, store a section, finish the free step and confirm the song is finished. | The final card advanced to Lesson complete. OCT+ returned to the title, where Start lesson reopened the chooser at 30. OCT− from completion returned to SLOOP. OCT− also returned to SLOOP from the chooser and title. |
| Ask the host interface for lesson 0, 31 or 127, or step 0, 16 in lesson 30, or 127 in lesson 1. | Each request returned refusal status 1. A stale revision also returned status 1. The host remained on its title with the same revision, then accepted lesson 30, step 15 with status 0. |

[Chooser on lesson 30](last-selected.png) · [Final completion screen](last-complete.png)

The run used fm1-live 0.4.0, firmware SHA-256 `5901a41e185eb9e89227cdf333b7cfdfadccbab09ea4f19873ae6e1905df0896`, and course SHA-256 `16a12ca71c9f7d6f57afb8908060b3ff91c415854b541fa44da52e634f6232dc`. These are emulator results for [build 48165529359](https://github.com/davydegravy/tater-sloop2/actions/runs/48165529359).
