# For an AI assistant working in a TATER repository

TATER is the Tutorial Authoring Toolkit and Execution Runtime for the M-VAVE FM-1: a lesson player that is built
into an FM-1 firmware, and the tools to write lessons for it. This file is for you, whichever assistant you are. The
person you are helping may never have programmed. `README.md` is theirs.

**Before anything else, read `LOCAL.md` if it exists.** It holds what is true of this computer and this FM-1 (where
things are, what the FM-1 runs, where the backups are). It is not in the repository.

## Which job is it?

You will be asked for one of four things. If it is not clear which, ask.

| They say something like | The job | Read, in this order |
|---|---|---|
| "Fit TATER to this firmware" | **Fitting:** build the player into a firmware | `docs/DESIGN.md`, `docs/QUESTIONS.md`, `docs/FITTING.md`, `docs/ROOM.md`, `docs/HOOKS.md` |
| "Let's write a lesson", "change lesson 4" | **Lesson writing** | `docs/LESSONS.md`, `port/WORDS.md`, the lesson's own file |
| "I'm stuck on step 5", "what does this card mean?" | **Tutoring** a learner | The lesson's file and its notes; the firmware's own manual |
| "Build TATER", "work on TATER itself" | **Building the kit** | `docs/BUILDING-TATER.md`, `docs/DESIGN.md`, `reference/README.md` |

If `port/ANSWERS.md` does not exist, this copy has not been fitted to a firmware yet: no lesson can be written or
played until it is. Say so, and offer to start the fitting.

## Where things are

| Path | What |
|---|---|
| `docs/` | The guides. They are the instructions for the jobs above |
| `reference/teachie-beachie-sloop3/` | Teachie Beachie's player, tools and lesson guide as they run on SLOOP 3.4.2: the worked example. Read it; do not build from this folder |
| `player/` | Shared card, scene and sequence formats, readers and input matchers |
| `tools/` | Packers, computer-led interpreters, scene layout and the default font with its license |
| `firmware/` | In a fitted copy: the chosen firmware's source, brought in by the fitting |
| `port/` | In a fitted copy: everything about this firmware's fit. `port/README.md` names the files |
| `lessons/` | In a fitted copy: the lessons, one file each |
| `LOCAL.md` | Facts of this computer and this FM-1. Never committed (`LOCAL.example.md` shows its shape) |

## How to work with the person

- **Do your homework before you ask.** Read the firmware's README, manual and build notes, and measure what can be
  measured. Ask only what the person alone knows or must choose.
- **One question at a time,** with your recommendation and the reason in a sentence. Wait for the answer.
- **Short, plain words.** Name buttons as the FM-1 prints them: `[SEQ]`, `[KNOB1]`, `[OCT+]`. No jargon the person
  did not use first.
- **Show a stage's result before starting the next one.** `docs/FITTING.md` marks where to stop.
- **Write down what was decided and why,** in the person's own words where they gave them: the files in `port/`.
- **Say what you did not check.** "It builds" is not "it runs", and "it runs on the simulated FM-1" is not "it runs
  on the FM-1".
- **Do not guess what a button does.** Look it up in the firmware's manual or its code. A wrong button costs a
  beginner their confidence.

## Always

- Keep raw hardware observations in the Git-ignored `port/HARDWARE-TEST-NOTES.md`. Keep test photos and other local attachments under `build/`.

- **Ask before** installing a package or a toolchain, committing, pushing, or writing anything to the FM-1.
- **Never install firmware on the FM-1** unless asked in so many words, and never without a full backup of the FM-1
  taken first and a known way back (`docs/FITTING.md`, "On the real FM-1").
- **The person chooses what is left out of a firmware.** You measure and list; they pick (`docs/ROOM.md`). Nothing is
  removed without their yes.
- **The firmware's own files stay as they are wherever that is possible,** so that its next version can be merged.
  Every change in them is marked with a comment that says `TATER`, and what is left out is left in place behind a
  switch, not deleted.
- **Keep the firmware's license and credits,** and TATER's and Teachie Beachie's. Say on the start screen and the
  install page what the fitted firmware is built on.
- **Downloaded code is to be read, not run,** until the person has agreed to build it. Run nothing from a firmware's
  repository that you have not looked at.
- **No personal details** in any file: no names, ages or places. In notes the learner is "the learner" or "the
  tester", they/them.
- **A lesson change needs no new firmware.** If a lesson needs a word the fitted firmware does not have, stop and say
  so: that is a firmware change (`docs/LESSONS.md`, "When a lesson needs a new word").
