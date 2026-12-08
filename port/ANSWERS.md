# Decisions for TATER for SLOOP 2.8.5

Recorded 2026-12-07. The [first-test answers](../docs/first-test/QUESTIONS-BEFORE-STARTING.md) give the context.

| Topic | Decision |
|---|---|
| Name | “TATER for SLOOP 2.8.5” |
| First build | “Can we just build it on github”. Build the unmodified SLOOP v2.8.5 on a GitHub Actions Linux x86-64 runner. Compare its package with the published release, run SLOOP's tests and try the resulting package in the emulator. |
| Sharing | “we can just make it public, I don't care”. The public copy carries the unfinished notice, license and credits from its first project commit. |
| Course and music | Bring over the thirty Teachie Beachie lessons and HOUSE ONE. “I'm not going to improve any lessons at this point. I would just get it to work.” Google Sans is the lesson font. |
| The learner's music | “Lessons own the song”. A lesson may replace the working loop and sections A–D. The install instructions warn the learner to save their song in SLOOP's editor. On 2026-12-08 the owner requested only the name and start action on the title card. Check what survives a restart. |
| First hardware trial | “After lesson 1 and knobs”. First show “Hello” and the lesson 8 knob frame on the emulator. The real trial needs a fresh full backup, a tested way back and an explicit request to install. |
| Saving lessons' music | “Yes, show me 29 first”. Show the proposed lesson 29 section-save and restore exercise before changing lessons 6, 7 or 30. The editor handles whole-song export. |
| Restoring an editor backup | “Yes, that's fine”. Lessons can be sent again and the learner can select a lesson. Explain this on the install page. Check the empty-pack start screen and a kit in another slot. |
| Lesson slot, 2026-12-07 | “yes” to preferring USR2 when it is empty. The course uses one empty slot. Leave an existing instrument or kit in place. If all four slots are occupied, stop so the learner can choose what to free. |

The five-step control test precedes “Hello”. The test is separate from the thirty lessons.
Stage 2 found room to try the first player with every stock feature enabled. The five-step build left 2,212 application bytes free. With stock art compressed losslessly, the complete “Hello” build leaves 4,764 bytes free, including the 1,024-byte reserve. [Measurements](ROOM.md)

The combined Hello and NOTE trial image uses 578,704 bytes and leaves 2,860 application bytes free.
The [physical trial](HARDWARE-TRIAL.md) remains a separate owner decision.
