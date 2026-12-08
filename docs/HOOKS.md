# The hooks

What the lesson player needs from a firmware. Fitting a firmware means filling in this list, in a file of the fit's
own, with as few lines in the firmware's own files as possible.

**This is a draft,** written on 2026-12-07 from how Teachie Beachie does it on SLOOP 3, before the player was taken
out of SLOOP. The names are suggestions. When the player is split (`docs/BUILDING-TATER.md`), this file is rewritten
against the real code, and the header file the player ships with becomes the list that counts.

In Teachie Beachie the same things are done by a marked part of SLOOP's `fw/main.c` (the "guide") and by
`fw/course.inc`, which reads SLOOP's variables directly: about 45 of them to decide whether a step is done, about 35
to set a lesson up, 9 for input. The patch in `reference/` shows every place.

## Level 1: where the firmware touches the FM-1

| Hook | What it does | Where it goes in a firmware |
|---|---|---|
| **Draw** | The player draws a card, a strip or a reply over the live page | With a framebuffer, composite before sending it. With a display that accepts rectangles, let the fit draw the overlay after stock drawing and restore the page when the overlay closes. |
| **Redraw, please** | The player asks for the screen to be drawn again (a new step, a frame that filled) | The firmware's own "this page changed" flag |
| **Text** | Draw a line of words in the lessons' font at a place, in a color; say how wide a line would be | The firmware's own drawing code, with the lessons' font read from the pack |
| **A press** | The firmware tells the player of each button down and up, each key down and up, each knob click and its direction, **before acting on it.** The player answers "mine" or "yours": a button a lesson takes for itself (an answer on `[OCT+]`, a silent key) is not acted on | Where the firmware first learns of each |
| **Held** | The player asks whether a button or key is down now (for a framed name that fills while held) | The firmware's own table of what is held |
| **Do it** | The player presses a button, turns a knob or plays a key as if the learner had ("show me", and the setup's moves) | The same place the firmware's own reading feeds |
| **Lights** | The player sets a light under a button or key: off, dim, on, blinking. When the lesson lets go, the firmware's own lights come back | Where the firmware sets its lights, with the player's on top |
| **A tick** | Called once each round of the main loop, with the time. Everything the player does happens here | The main loop |
| **The pack** | Where the lesson pack is in the flash and how long it is, readable in place. Nothing when there is none | The firmware's sample or file storage; the pack starts with its own mark |
| **Remember** | Write one byte into a blank part of the pack's place (which lesson the learner is on), and read it back | The firmware's flash writing, when the flash is free |
| **Forget** | The firmware tells the player when the pack's place was erased or written again | Where a sample slot is cleared or filled |
| **A message** | One kind of message in the firmware's own USB protocol by which a computer leads a lesson: show this card, set these lights, fill this frame; and by which the FM-1 asks the computer for a lesson | Where the firmware takes a message from its editor apart |
| **A note** | Play a note on the track that is selected, and stop it (for "play" and "echo") | The firmware's own note on and off |
| **The start** | The first card after power-up: "Ready for a lesson?", with `[OCT-]` to just play and `[OCT+]` to start | In place of, or after, the firmware's start screen |

With these alone a lesson can do everything of level 1 (`docs/DESIGN.md`). A step is done when its move was seen.

## Stage 4 design for the first implementation

The shared player owns the current lesson, step and phase, the expected gesture, hint timing, card layout,
frame fill and requested lights. The fit translates printed controls to its panel IDs, paints the card, routes
sound and provides storage, time and editor transport. The fit also decodes its song data and implements the
setups and checks that name its instrument. Use ordinary C calls bound at build time. Start with the calls
needed by the five-step test. The names and signatures of the remaining hooks can follow their first callers.

The first [start card](../player/start_card.h) shares its text layout and choices. Its fit supplies the
two drawing functions, the printed instrument credit and the three lines about the learner’s music. On a
banded display, the fit can call the same layout for each band with a different clip and origin.

The first [course reader](../player/course.h) validates the directories, card records and both font faces
before the fit can mount them. The [gesture matcher](../player/gesture.h) watches both edges of a press or key,
signed knob clicks and a turn made during a continuous hold. The [computer-led player](../tools/tater_host.py)
uses the same records, receives events with the revision of the prompt that owned the input, and presents the
next card when its matcher succeeds. The fit supplies request transport and a read-only state query.

The [sequence reader](../player/course2.h) also validates each [scene](../player/scene.h) and
[performance step](../player/sequence.h) before the fit mounts its separate song resource. Store authored
data in the course so another lesson can use the same firmware. The computer presents one record at a time
and decides when to advance using time-stamped events and a read-only observation of the instrument's clock.
Measure demonstration gates from the instant the new prompt is visible. A learner's tap during a demonstration
stays early even if the computer receives it later. A four-bar wait accumulates sixteen played beats and pauses
when transport stops. [Computer interpreter](../tools/tater_sequence.py)

While showing a strip, let the normal page draw above it. Retain stock lights except those the prompt explicitly
guides. A full card may take the whole screen and panel. On a transition back to a smaller overlay, clear the
newly exposed area using the current theme and request a normal page redraw.

### Who receives a press

The player publishes the controls it wants to capture. A step can also *observe* a move that the instrument
must receive, such as PLAY starting the music. The fit decides where to deliver each debounced down before any
instrument consumer acts. It remembers that decision until the matching up. Changing a card, ending a course
or handing control to the computer changes the policy for future presses. An already sounding note still gets its
release. A lesson-owned press stays hidden from the instrument through its release.

| At the interface | Data and behavior |
| --- | --- |
| Publish a view | In one foreground operation install a card revision and its capture policy. Mark the input prompt ready when the new card is visible. Keep observing and releasing already-held controls during the transition. |
| Observe learner input | The input producer records the printed control, edge or signed turn, observation time and input revision. It preserves the order of taps and reversals between ticks. The player checks the revision again after every event that could advance a step. A previous card’s tap can finish releasing without answering the next card. |
| Read held controls | Expose current learner-held levels for frames and sustained holds. Count a new press only when its edge is seen. In a multi-action step, completing a hold-and-turn requires the named control to remain held during the turn. |
| Demonstrate a move | Keep demonstration-held controls separate from learner-held controls. Feed the instrument the union of its forwarded sources and deliver an edge only when that union changes. A robot acting as the learner uses the learner path. “Show me” and phrase playback cannot answer their own prompt. A demonstration note keeps its destination track until release. |
| Handle an event gap | A bounded event history reports overrun explicitly. Preserve the instrument’s delivery and release ownership, discard incomplete gesture evidence, take a fresh held snapshot, and re-arm the current prompt after the relevant controls are released. A gap cannot complete a step. |
| Advance the lesson | Only the foreground player interprets inputs, runs a setup, changes the display, or advances timeouts. A producer in an interrupt may classify, forward and record a transition using already-published masks. Keep this work bounded and independent of card rendering. |

Use separate counters for **input revision** (which prompt may accept an action) and **paint changes** (a
frame filled, a light blinked). Redrawing a held frame must not lose that press. Use elapsed time from the
recorded edges when a hold is timed. Releases required by the instrument must be delivered even when the event
history has overrun or the course has been removed.

### Who leads the lesson

Both modes present the same cards, use the same printed-control IDs and observe the same learner input.
With a computer leading, its lesson interpreter sends the next view and can read its own event history.
With the FM-1 leading, the shared player reads the mounted pack. A read-only state request returns the mode,
lesson number, step, phase and input revision. It cannot claim control, advance a step, or consume the local
player’s events. Encode the fit identity and protocol version in a read-only discovery reply. Only a matching
fit accepts presentation or transfer commands.

### What the player borrows

The fit lends the player bounded, read-only spans for the course, font and picture. Validate fit identity,
format, lengths and referenced data before making the pack visible. The player releases all borrowed views
and ends its demonstrations before the slot can be erased. A pending progress write belongs to a particular
mounted pack. Cancel it on removal. Apply the same lifetime rule to cached glyph or picture pointers in the
renderer. A successful install makes the new course visible only after its final validated header is written.

The full-image checksum verifies the transfer while the progress reserve is blank. The reserve changes during
normal use. For a format that retains that checksum, check immutable content at startup by treating the declared
progress span as erased when recomputing it, after checking the bounds against the validated layout. Read
progress records separately and fall back to the last valid record. Resending a course starts with a fresh
progress area. [Reference pack layout](../reference/teachie-beachie-sloop3/tools/mkcourse.py)

## Level 2: the page and the dials

| Hook | What it does |
|---|---|
| **Which page** | A number for the page that is showing, the layer held included (`[FX]` held is its own page). `port/WORDS.md` gives each number the name the screen shows |
| **A dial** | For a knob, what its dial reads **on the page that is showing now**: a number, or "nothing" when the knob does nothing here or the firmware cannot say |

The SLOOP 2.8.5 fit first implemented these hooks for the NOTES page. The fit reads the displayed box number
and whether each of the first sixteen bass boxes contains a note start. The shared player uses the first
valid reading as its starting point. For a compound instruction the frame and key hint follow the visible
box while completion checks the written pattern. That distinction matters when the instrument moves the
cursor on key release. A page hidden under a menu or note sheet supplies no dial value.
[Fit inventory and stock behavior](https://github.com/davydegravy/tater-sloop2/blob/dial/note-check/port/DIALS.md)

## The rule for knobs

**A knob step is checked, and its frame filled, by what the knob's dial reads.** Not by counting clicks.

A lesson says where a knob should end up, in the words the screen uses:

```
9. **Strip top:** [KNOB3] until QNT says SNAP.
   - **Do:** turn KNOB 3
   - **Until:** KNOB 3 says SNAP
```

and the player does the rest, the same way for every knob on every page:

- **The step is done when the dial reads right,** however the learner got there: fast or slow, from the left or the
  right, in one go or after overshooting.
- **The frame around the knob's name fills as the dial nears the value.** It is empty at what the dial read when the
  step began and full only when it reads right. Turning away takes the fill back.
- **The fill comes from the side the turn comes from:** from the left when the dial has to go up, from the right when
  it has to go down. If the learner overshoots, the fill now comes from the other side.
- **A dial that reads names** (SNAP, TRIAD, a kit's name) reads as the name's place in its list. The packer turns the
  name in the lesson into that number, from `port/WORDS.md`.
- **Comparisons** work as for any number: `says 7`, `above 50`, `below 20`, `is not OFF`, `changed`.
- **The knobs are all seven:** `KNOB 1` to `KNOB 4`, `SELECT`, `ALGORITHM`, `PRESETS`. `[MASTER]`, the volume
  control, is kept apart: it is a position, not clicks, and not every firmware reads it (SLOOP 3 does not, SLOOP
  2.8.5 does). Its frame stays plain unless a fit says otherwise.

**Why this rule.** Teachie Beachie began by counting clicks, and found on a real FM-1 that clicks are not the way to
a value: turned quickly a knob moves more than one step a click, a learner who overshoots and comes back empties the
frame while getting nearer, and one who starts from somewhere else needs other clicks, perhaps the other way. The
robot learner always turns exactly the clicks written, so no check showed it. Teachie Beachie then let the frame
follow a value for the values its lessons could already read (the tempo, the swing, a filter, a level, a sound's
value) and, on 2026-11-29, the piano roll's STEP dial. It was never finished for the rest: the drum grid's STEP dial,
the key, the scale, the chords, the arpeggiator, the song's line. This rule finishes it by asking the firmware one
question for all of them.

**Where the seam is.** A firmware that draws four dials on a page already knows, in one place, what each of them
reads. Hook there, once, not at each setting. In a firmware whose pages are tables of settings this is a few lines.

**When a firmware cannot say** what a dial reads, the hook answers "nothing" for it. Then, and only then, the player
counts the clicks the `Do` gives (`turn KNOB 2 right 3`), fills the frame a part for each click, and the checker
warns that the step counts clicks. A turn of one click on a step that ends at that click fills nothing: it is over
at once.

**Still open:** a dial that goes round (a list that wraps); a setting with no dial on the screen; what a frame shows
while a second knob in the same step is still to be turned.

## Level 3: the firmware's own state

Added one word at a time, as a lesson needs it. Each is one case in two functions of the fit:

| Hook | What it does | Teachie Beachie's words on SLOOP 3, as examples |
|---|---|---|
| **Is it true?** | A yes or no about the firmware | `playing`, `stopped`, `recording`, `track is drums`, `drums has KICK on boxes 1 5 9 13`, `lead muted` |
| **A number** | A number to compare | `tempo above 135`, `lead delay above 50`, `drums has 8 notes or more`, `2 patterns or more` |
| **Set it up** | Make the FM-1 ready for a lesson, with nothing to see | `song HOUSE ONE section C`, `drums empty`, `mute lead chords`, `track drums`, `page TRACKS`, `tempo 100`, `play`, `stop` |

`reference/teachie-beachie-sloop3/app/tp_course.h` lists Teachie Beachie's (the `CC_`, `CN_` and `CS_` numbers), and
`tutorial/lessons/README.md` beside it says what each means. A fit's own list is `port/WORDS.md`.

Where a level 2 dial can answer, use the dial and add no word: `Until: KNOB 2 says 50` needs nothing new, where
`lead delay above 50` needed a case of its own.

## Rules for a fit

- **The player's own files are not changed by a fit.** What differs for a firmware goes into the fit's file.
- **In the firmware's own files: a call, not code.** One marked line at each seam.
- **Everything the player does happens in the tick,** outside the sound's own timing. Measure the load with the
  lesson that draws most, on a real FM-1: a simulated one may report no load at all.
- **Code that runs once a round can be small and slow.** Teachie Beachie's player sits in the slow part of the flash
  and is built for size.
- **Every hook's cost is measured** when it goes in, and written into `port/ROOM.md`.
