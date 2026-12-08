# Writing lessons

For the assistant, working with a lesson maker in a fitted copy. A lesson is one text file. Writing or changing one
needs no programming and no new firmware.

The format is Teachie Beachie's. Its full guide, with every mark and every word as they are on SLOOP 3, is
`reference/teachie-beachie-sloop3/tutorial/lessons/README.md`, and two of its lessons are beside it: `01-hello.md`
and `08-a-bass-line-in-boxes.md`. Read those three before writing a first lesson. This file is the short form and the
way of working. **What this fitted firmware's lessons can say is `port/WORDS.md`:** its pages, its dials, its checks
and setups. Go by that file, never by what SLOOP 3 could do.

## A lesson file

```markdown
# Lesson 3: Kick, snare, hat

- **Part:** 1, your first beat
- **The idea:** a beat is three drums taking turns.
- **The learner does:** puts a snare on 5 and 13, then hats on every other box.
- **Got it when:** they add a drum to a beat without help.
- **Song:** HOUSE ONE, section A.

## Steps

1. **Setup:** song HOUSE ONE section A; drums empty; track drums; page DRUMS
2. **Card:** A beat is three drums / taking turns. // The kick is the heartbeat. / You have it already.
   - **OCT+:** Next
3. **Strip:** Press [PLAY].
   - **Do:** press PLAY
   - **Until:** playing
4. **Strip:** Pick the snare: tap [BLACK 2].
   - **Do:** tap black 2
   - **Hint:** The second black key / from the left.

## Screens
## Notes for the AI assistant
```

(The shape only: this is not a real lesson's words. `## Screens` holds the pictures the checks take.)

- **One numbered line a step:** its kind in bold, then its words. ` / ` starts a new line on the screen, ` // ` a new
  line with a little air before it.
- **A name in `[ ]`** is drawn in a frame: a button, a knob or a key. The frame fills while the button or key is
  held, and as a knob's turn gets done.
- **Bullets under a step** say what the learner does and how the lesson knows.

| Kind of step | What the learner gets |
|---|---|
| **Card** | A full screen of words: an idea, or a question. 8 lines, 7 with answers on the OCT buttons |
| **Big** | A few words, large and centered. 4 lines |
| **Strip**, **Strip top**, **Strip corner** | A band of words over the firmware's own screen, which stays live. 3 lines |
| **Reply** | A word or two, large, for a moment |
| **Setup** | Nothing to see. The FM-1 is made ready |
| **Wait** | Nothing new for a while |
| **Play** / **Echo** | The FM-1 plays a phrase, lighting each key / the learner plays it back |

| Bullet | What it means |
|---|---|
| **OCT-** / **OCT+** | An answer on that button, and after `→` what it does |
| **Do** | What the learner does. Its buttons and keys blink |
| **Until** | How the lesson knows the step is done, read from the FM-1 itself, so any way of getting there counts. With no Until, the step is done when the Do was seen |
| **Hint** | Words shown when a step takes long. After the last one the lesson offers to do the move itself |
| **Page** | The page the step needs. If the learner wanders off, the lesson brings them back |
| **Right**, **Wrong** | A quiz's replies |
| **Robot** | For the checks only: what the robot learner does when the Do is not enough to go by |

**The words of Do** are the same on every firmware: `press PLAY` · `press SAVE twice` · `hold SEQ, tap box 1 5 9 13`
· `hold SAVE, long box 2` · `turn KNOB 2` · `turn SELECT right 3` · `tap A4 C5 E5` · `tap black 2` · `let go`.

**The words of Until and Setup** are the fitted firmware's: `port/WORDS.md`.

**A knob step** says where the dial should end up, and names the knob the Do turns
(`Until: KNOB 3 says SNAP`). Count clicks only where `port/WORDS.md` says the firmware cannot read that dial.

## The way of working

1. **Ask what the lesson is for,** one question at a time: who it is for, the one idea it teaches, what the learner
   does with their hands, how you both will know it worked. One idea a lesson.
2. **Walk the moves on the firmware first.** Find each page and button in the firmware's manual, and play the moves
   on the simulated FM-1, taking a picture of the screen at each. Never write a move from memory, or from how another
   firmware does it.
3. **Draft the steps.** A card for the idea, then strips for the doing, one move a strip, then a card that says what
   just happened. End with a cheat sheet card where there is something to look up.
4. **Measure.** Run the checker: it names every line that will not fit. A line's width is measured, not counted.
5. **Play it with the robot learner,** the computer leading; then with the FM-1 leading itself.
6. **Show the person:** today's words and yours, each screen line on its own line, with the picture of the screen
   the step sits over.
7. **Send it to the FM-1** (ask first) and have a person go through it. Write down what they say, in their words,
   in the local, Git-ignored `port/HARDWARE-TEST-NOTES.md`. Keep raw observations and photographs local. Use the lesson file for the resulting teaching changes.

## What makes a lesson good

From thirty lessons tried on real FM-1s by real learners:

- **Short, plain words.** One idea at a time. Sentences, not capitals: capitals are for a name in a frame, a word
  quoted from the firmware's screen, and names.
- **Name a button as the FM-1 prints it.** Count keys from the left: `[5]` is the fifth white key, `[BLACK 2]` the
  second black key.
- **Each step names its own thing.** "The same on 7, 11 and 14" was three steps hiding in one, and a hint that said
  "to the step" named no step.
- **Say which way to turn.**
- **A strip never covers what it points at.** When a strip names something on the screen, look at the picture: put
  the strip at the top if the thing is at the bottom.
- **Check the result, not the move,** wherever the firmware can say. A learner who gets there another way is right.
- **Make the change one that can be heard.** One click of a knob often changes nothing anyone can hear.
- **Teach; do not compose.** The music in a lesson comes from its song as written. Do not write the learner's beat
  for them.
- **Do not teach ahead** of the lesson.
- **Follow the firmware's own way** of doing a thing first; where it has several, the easiest one for the learner.
- **No personal details** anywhere: the learner is "the learner".

## When a lesson needs a new word

If a step needs a check or a setup that is not in `port/WORDS.md`, do not invent it in the lesson. First look for
another way with what there is: a dial (`KNOB 2 says 50`), a page, or the move alone. If there is none, stop and tell
the person: adding a word is a change to the firmware (`docs/HOOKS.md`, level 3), which costs room, needs the
firmware installed again, and means the packed lessons and the firmware must match.

## As a tutor

When someone taking a lesson asks for help: you cannot see their screen. Ask which lesson and step they are on, find
it in the lesson's file, and read its notes first. Say what the lesson says, then explain it another way if that did
not land. Do not do the step for them unless they ask: the FM-1 offers that itself when a learner is stuck. When an
explanation works, offer to put it in the lesson as a hint, so the next learner has it with no assistant.
`reference/teachie-beachie-sloop3/tutorial/AI.md` is Teachie Beachie's guide for the person with an assistant beside
the FM-1.
