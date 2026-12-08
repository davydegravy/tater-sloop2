# reference/: Teachie Beachie on SLOOP 3.4.2, as it is

A copy taken on 2026-12-07 from `davydegravy/teachie-beachie-fm1` at commit `4161ce1` (Teachie Beachie 0.2 on SLOOP
3.4.2). It is the worked example the kit is made from. **Read it and copy out of it; do not edit it and do not build
from it.** It does not build here: it is the lessons' part of a whole firmware.

GPL-3.0-only. Teachie Beachie is built on SLOOP 3 by the SLOOP project (`isod89/sloop3-fm1`); the patch below holds
lines of SLOOP's own files around each change.

| Here | What it is | What it becomes in TATER |
|---|---|---|
| `TEACHIE-BEACHIE.md` | What is Teachie Beachie's and what was changed in SLOOP's own files; how it is built | The model for a fit's `port/SEAMS.md` and `port/ROOM.md` |
| `changes-to-sloop-3.4.2.patch` | Every change made in SLOOP's own files, against SLOOP's tag `v3.4.2-beta`. The "guide" (cards, strips, lights, framed names, the computer's message) is the large part of `fw/main.c` | Where hooks go in a firmware; the guide moves into `player/` |
| `fw/course.inc`, `app/tp_course.h` | The lesson player, and the pack's numbers | `player/` |
| `tools/mkcourse.py` | Packs the lessons for the FM-1 | `tools/`, the packer |
| `tools/tp_room.py` | Prints the firmware's rooms after a build | `tools/`, for `docs/ROOM.md` |
| `tools/mklessonfont.py`, `assets/fonts/` | The lessons' font, rendered from Google Sans SemiBold (SIL OFL 1.1; the typeface's own file is not here) | `tools/` and the pack |
| `tools/teachie_page.py`, `web/teachie_lessons.js`, `tests/lessons_sim.js` | The install page made Teachie Beachie's, the step that sends lessons, and its test | The install page piece |
| `tutorial/tp/` | `lesson.py` reads a lesson and leads it from the computer; `fm1.py` talks to a real or simulated FM-1; `teach.py`, `song.py` | `tools/`, the lesson tools and the connector |
| `tutorial/check.py`, `tutorial/device.py` | The three checks | `tools/` |
| `tutorial/upgrade/*check.py` | Checks of single behaviours: the framed names, the piano roll, the drum picked, the lesson remembered | Tests of the player |
| `tutorial/lessons/README.md` | How a lesson file is written, with every word as it is on SLOOP 3 | `docs/LESSONS.md` and a fit's `port/WORDS.md` |
| `tutorial/lessons/01-hello.md`, `08-a-bass-line-in-boxes.md` | Two of the thirty lessons, as examples, with the tester logs omitted | The first test brings all thirty over |
| `tutorial/AI.md`, `AGENTS.md` | Teachie Beachie's guides for a person with an assistant, and for the assistant | The model for a fitted copy's own |

Not copied: the other lessons, their song, the day-by-day notes and the record of the move to SLOOP 3.4.2. They are
in Teachie Beachie's repository (`tutorial/`).
