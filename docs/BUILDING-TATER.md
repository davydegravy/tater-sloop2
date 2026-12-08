# Building TATER itself

The first fit plays the five-step control test and the 23 steps of “Hello” in both modes. The original
control pack remains readable. The second pack format adds prepared display instructions, musical actions,
two font sizes and a song resource interpreted by the fit. The Python packer lays out text and control
frames. A matching C and Python interpreter decides when to advance from timed replies, elapsed musical
beats and learner echoes. Both modes use the instrument's own voice and clock.
The third pack format adds the current page, a displayed dial value, and an optional set of written notes.
The fit declares the supported page and dial names and their bounds when packing. It reads the current
instrument state when playing. The shared player draws the frame and evaluates the authored condition.
A lesson using only the earlier instructions still packs in its original format.
[First fit and emulator results](https://github.com/davydegravy/tater-sloop2/blob/hello/lesson-one/port/HELLO-RESULTS.md)

**Build it while fitting the first firmware, not before.** The first fitting is SLOOP 2.8.5
(`docs/first-test/SLOOP-2.8.5.md`). Take each part out of Teachie Beachie when the fitting needs it, shape it so that
nothing of SLOOP is left in it, and correct the guide that describes it in the same change. A kit designed ahead of a
second firmware would be designed around guesses.

## Two repositories, side by side

- **This one, the kit:** `player/`, `tools/`, `docs/`, `reference/`. What is true for every firmware.
- **The fitted copy,** made from this one: adds `firmware/`, `port/`, `lessons/`. What is true for SLOOP 2.8.5.

Keep the kit as a git remote of the copy. Change `player/`, `tools/` and `docs/` here and pull them into the copy;
never change them only in the copy. If a file needs a line that is true of one firmware only, the line belongs in
`port/`.

## The work

**A. Split the player.** `reference/teachie-beachie-sloop3/fw/course.inc` (648 lines) and the guide in SLOOP's
`fw/main.c` (about 290 lines; see `changes-to-sloop-3.4.2.patch`) become:

- `player/`: the player and the guide with no name of SLOOP's in them, calling the hooks;
- a header that declares the hooks, which replaces the draft in `docs/HOOKS.md`;
- for SLOOP 2.8.5, the fit's own file that fills the hooks in.

Measured in Teachie Beachie's last build: about 7.6 KB of code and 557 bytes of variables, 8.5 to 9 KB in all. The
parts bound to SLOOP, in bytes: `c_setup` 860, `c_true` 1,012, `c_num` 836, `c_clip_load` 364, `c_add` 182, `c_goto`
94, `c_preset` 68, `c_miss` 68. Those are level 3 and become the fit's. The split must not make the whole bigger:
measure before and after.

**B. The pack and its numbers.** `tools/mkcourse.py` packs the lessons, their song, the two sizes of the lessons'
font and the start card, and writes `app/tp_course.h`. The numbers that are the same on every firmware (the kinds of
step `CK_`, the fields `CT_`, the answers `CE_`, the moves `CD_`, the waits `CW_`, the comparisons `CM_`) stay
TATER's. The ones that are a firmware's (setups `CS_`, checks `CC_`, numbers `CN_`, settings `CP_`) come from the
fit's words file. The pack's mark names the fit, so an FM-1 never plays another fit's lessons. Teachie Beachie's
marks are `TPCO` on the slot and `TPC4` on the pack.

**C. The rule for knobs** (`docs/HOOKS.md`). The one behaviour Teachie Beachie left unfinished: every knob's frame
fills by what its dial reads, and a knob step is done when the dial reads right. Build it as the only way, with
counted clicks as the fallback. `c_fills` in `course.inc` has the three cases there are today; `framecheck.py` and
`rollcheck.py` test them.

**D. The same help from both players.** When a step has hints and no `Do`, the FM-1 leading itself already offers,
after the last hint, to move the learner on (`fw/course.inc`; lesson 18's "find CRUSH" is the case). The computer's
player (`tutorial/tp/lesson.py`) still needs a `Do` to offer anything. Make the computer's match the FM-1's when the
lesson tools are rebuilt (item E). (An earlier draft of this item said the FM-1 lacked it: that was from an old note.)

**E. The lesson tools.** `tutorial/tp/lesson.py` (906 lines: reads a lesson, leads it from the computer),
`tutorial/check.py`, `tutorial/device.py`, `tutorial/tp/teach.py`, `tutorial/tp/fm1.py` (the connector, which speaks
SLOOP 3's editor messages). Make the connector two layers: what a lesson tool asks for (press, turn, read the screen,
read the lights, send a pack, show a card), and under it one backend for each way of reaching an FM-1. The backend
to write first is an FM-1 emulator that runs firmware packages (`joakimeriksson/fm1-emu`, MIT: press a button, turn
a knob, send MIDI, read the screen and the lights), because it serves every firmware. SLOOP 3's own PC twin was the
backend Teachie Beachie used.

**F. The font, and the checker's measuring.** Google Sans is the default font of every fit (`docs/DESIGN.md`, "The
font"): ship the rendered file and its license in the kit, have the packer put it into every pack without being
asked, and keep the tool that renders it. Line widths are measured with the lessons' font
(`assets/fonts/lessons-font.bin`, made by `tools/mklessonfont.py` from Google Sans SemiBold, SIL OFL 1.1: keep its
license with it). The sizes: a card 8 lines, 7 with answers; a strip 3; a big card 4.

**G. The install page piece.** `web/teachie_lessons.js` sends the lessons from the page; `tools/teachie_page.py`
rewrites the firmware's own finished page instead of editing its template. Keep that way: the firmware's page stays
its own.

**H. The guides.** Each file in `docs/` says at its top if it is a draft. When the part it describes is built,
rewrite it against the code and take the word "draft" out. `docs/LESSONS.md` must end up complete in itself, with no
need to open `reference/`.

**I. The proof.** When SLOOP 2.8.5 plays Teachie Beachie's lessons: give this repository, and nothing else, to a
fresh assistant with a second firmware, and watch where it gets stuck. Every place it gets stuck is a hole in a
guide. Not before the first test is done.

## Full-course records

A fit can store each authored step as a small set of tagged fields. The Markdown reader preserves the original order of the fields, including more than one hint in a step. The pack holds the main screen, each hint and each possible answer reply as separate scenes. The top-left corner strip stores its width and height so the rest of the instrument screen can keep updating. [Markdown reader](../tools/tater_author.py) · [Scene compiler](../tools/tater_course_scenes.py) · [Scene bounds](../player/scene.h)

The C4 course starts with the same lesson directory, font offsets and opaque resource as C2 and C3. Each step starts with a little-endian 16-bit length including the header, then a one-byte kind and one-byte flags. Each field has a one-byte tag, a 16-bit length and its contents. A fit supplies its own instruction compiler and step validator. The validator checks every nested operand against the firmware's supported pages, controls, tracks and storage bounds before any setup executes. The transfer reader returns the fit's opaque resource after the two font faces. [Writer and host reader](../tools/tater_course_stream.py) · [Device directory reader](../player/course4_stream.h)

## Rules for this work

- The person who owns TATER decides what it is. Ask before changing a decision in `docs/DESIGN.md`.
- `reference/` is a record. Do not edit it; copy out of it.
- Keep the license notices and the credit to Teachie Beachie, SLOOP and Felucca in every file that came from them.
- Measure room and load whenever the player changes, and write the numbers down.
- Everything in `AGENTS.md`, "Always".
