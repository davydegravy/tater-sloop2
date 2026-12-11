# Firmware hooks

This guide describes the interfaces between a firmware and TATER's lesson player. Implement the necessary hooks in the firmware integration, keeping changes to upstream firmware files small and identifiable.

The hook names below describe what a fit supplies. The [shared player headers](../player/) and the [SLOOP 2.8.5 integration](../port/SEAMS.md) show the working interfaces. Other firmwares may group these calls differently.

Choose the hooks needed by the test lesson. Treat standalone playback, computer-led presentation and USB pack transfer as separate capabilities. A fit can support the first and third without a computer-led presenter.

## Level 1: where the firmware touches the FM-1

| Hook | What it does | Where it goes in a firmware |
|---|---|---|
| **Draw** | The player draws a card, a strip or a reply over the live page | With a framebuffer, composite before sending it. With a display that accepts rectangles, protect the overlay from stock fills and blits, including partial overlaps. Restore newly exposed pixels when it moves or closes. |
| **Request redraw** | The player asks for the screen to be drawn again (a new step, a frame that filled) | The firmware's own "this page changed" flag |
| **Text** | Draw a line of words in the lessons' font at a place, in a color; say how wide a line would be | The firmware's own drawing code, with the lessons' font read from the pack |
| **Input event** | The firmware tells the player of each button down and up, each key down and up, each knob click and its direction, **before acting on it.** The player answers "mine" or "yours": a button a lesson takes for itself (an answer on `[OCT+]`, a silent key) is not acted on | Where the firmware first learns of each |
| **Held input state** | The player asks whether a button or key is down now (for a framed name that fills while held) | The firmware's own table of what is held |
| **Demonstrate input** | The player presses a button, turns a knob or plays a key as if the learner had ("show me", and the setup's moves) | The same place the firmware's own reading feeds |
| **Lights** | The player sets a light under a button or key: off, dim, on, blinking. When the lesson lets go, the firmware's own lights come back | Where the firmware sets its lights, with the player's on top |
| **Runtime tick** | Called once each round of the main loop, with the time. Everything the player does happens here | The main loop |
| **Lesson pack access** | Where the lesson pack is in the flash and how long it is, readable in place. Nothing when there is none | The firmware's sample or file storage; the pack starts with its own mark |
| **Save progress** | Store and recover the progress promised by this fit, such as the selected lesson or a completion flag | The firmware's flash writing, when the flash is free |
| **Pack invalidation** | The firmware tells the player when the pack's place was erased or written again | Where a sample slot is cleared or filled |
| **USB message** | One kind of message in the firmware's own USB protocol by which a computer leads a lesson: show this card, set these lights, fill this frame; and by which the FM-1 asks the computer for a lesson | Where the firmware takes a message from its editor apart |
| **Note playback** | Play a note on the track that is selected, and stop it (for "play" and "echo") | The firmware's own note on and off |
| **Startup screen** | The first card after power-up: "Ready for a lesson?", with `[OCT-]` to just play and `[OCT+]` to start | In place of, or after, the firmware's start screen |

These capabilities can be fitted independently. Gesture-only steps can finish on input. A musical check also needs the state that the instrument actually produced.

## Runtime responsibilities

The shared readers, gesture matcher and scene layout describe what to display and which movement is expected. The fit advances its runtime, paints frames, routes inputs and audio, and binds storage, time, USB and musical state. For live strips, clip stock screen writes around the owned rectangle. Normal repainting must not erase the prompt even briefly. Keep ordinary panel backlighting independent from the brighter cue on a particular control. Restore native lighting and palette on exit.

The shared [start card](../player/start_card.h) offers **Just play** and **Start lesson**. The fit draws its branding, centered text and labeled button choices. On a
banded display, the fit can call the same layout for each band with a different clip and origin.

The [basic card-course reader](../player/course.h) validates the directories, card records and both font faces
before the fit can mount them. The [gesture matcher](../player/gesture.h) watches both edges of a press or key,
signed knob clicks and a turn made during a continuous hold. The [computer-led player](../tools/tater_host.py)
uses the same records, receives events with the revision of the prompt that owned the input, and presents the
next card when its matcher succeeds. The fit supplies request transport and a read-only state query.

The [sequence-course reader](../player/course2.h) also validates each [scene](../player/scene.h) and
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

In SLOOP, both modes present the same cards, use the same printed-control IDs and observe the same learner input.
With a computer leading, its lesson interpreter sends the next view and can read its own event history.
With the FM-1 leading, its fitted runtime uses the shared readers to interpret the mounted pack. A read-only state request returns the mode,
lesson number, step, phase and input revision. It cannot claim control, advance a step, or consume the local
player’s events. Encode the fit identity and protocol version in a read-only discovery reply. Only a matching
fit accepts presentation or transfer commands.

### What the player borrows

The fit lends the player bounded, read-only spans for the course, font and any other supported resources. Validate fit identity,
format, lengths and referenced data before making the pack visible. The player releases all borrowed views
and ends its demonstrations before the slot can be erased. A pending progress write belongs to a particular
mounted pack. Cancel it on removal. Apply the same lifetime rule to cached glyph or picture pointers in the
renderer. Publish a new pack only after the fit’s final validation and commit.

The full-image checksum verifies the transfer while the progress reserve is blank. The reserve changes during
normal use. For a format that retains that checksum, check immutable content at startup by treating the declared
progress span as erased when recomputing it, after checking the bounds against the validated layout. Read
progress records separately and fall back to the last valid record. Resending a course starts with a fresh
progress area. Another option is a separate writable progress sector. For either layout, test restart and interrupted replacement and check for collisions with the updater’s cleanup records.

## Level 2: the page and the dials

| Hook | What it does |
|---|---|
| **Active page** | A number for the page that is showing, the layer held included (`[FX]` held is its own page). `port/WORDS.md` gives each number the name the screen shows |
| **Parameter value** | For a knob, what its dial reads **on the page that is showing now**: a number, or "nothing" when the knob does nothing here or the firmware cannot say |

For a concrete example, the SLOOP 2.8.5 integration exposes these hooks for the NOTES page. The fit reads the displayed box number
and whether each of the first sixteen bass boxes contains a note start. The SLOOP fit uses the first
valid reading as its starting point. For a compound instruction the frame and key hint follow the visible
box while completion checks the written pattern. That distinction matters when the instrument moves the
cursor on key release. A page hidden under a menu or note sheet supplies no dial value.
[Fit inventory and stock behavior](../port/DIALS.md)

## The rule for knobs

For a value-based lesson, use the actual reading the learner sees when the fit exposes it. In the SLOOP piano roll, `Page: NOTES` with `Until: KNOB 1 says 2` waits for the displayed box. The fit can use the first valid reading to fill the knob frame as the learner approaches the target. A hidden page must not satisfy it. See the [tested vocabulary](../port/WORDS.md).

A target may instead require a signed turn count and an observed final value. Make it clear that the frame measures the turn, reverse it on backwards movement, and keep the step waiting if the value is wrong or disabled. Document which encoders and pages the fit actually binds.

Hardware experience with accelerated turns is why the distinction matters. Rapid turns can skip values, the learner can start past the target, and returning after an overshoot can succeed without repeating the original click count. Record whether your fit checks the value, the movement, or both. Test approaching from both sides and a wrong or disabled control. Specify how wraparound works if the lesson depends on it.

## Level 3: the firmware's own state

Add observations and setup operations as needed. These are examples of responsibilities a fit can implement:

| Hook | What it does | Example lesson commands from the SLOOP 3 reference |
|---|---|---|
| **Boolean state check** | A yes or no about the firmware | `playing`, `stopped`, `recording`, `track is drums`, `drums has KICK on boxes 1 5 9 13`, `lead muted` |
| **Numeric state check** | A number to compare | `tempo above 135`, `lead delay above 50`, `drums has 8 notes or more`, `2 patterns or more` |
| **Setup operation** | Make the FM-1 ready for a lesson, with nothing to see | `song HOUSE ONE section C`, `drums empty`, `mute lead chords`, `track drums`, `page TRACKS`, `tempo 100`, `play`, `stop` |

`reference/teachie-beachie-sloop3/app/tp_course.h` lists Teachie Beachie's (the `CC_`, `CN_` and `CS_` numbers), and the [reference vocabulary](../reference/teachie-beachie-sloop3/tutorial/lessons/README.md) says what each means. A fit's own list is `port/WORDS.md`.

Reuse an existing supported parameter or state check before adding a new lesson command. Where a condition depends on a sounding chord or a saved section, bind the actual instrument state and document when it is valid.

## Rules for a fit

- **The player's own files are not changed by a fit.** What differs for a firmware goes into the fit's file.
- **Keep upstream edits small and identifiable.** Record patched files or snapshot differences and route firmware-specific behavior through the fit.
- **Keep expensive work outside the real-time audio and input paths.** Bound any callbacks used to observe input or sounding notes. Measure the load with the
  lesson that draws most, on a real FM-1: a simulated one may report no load at all.
- **Optimize for the target's constraints.** Foreground code outside timing-critical paths can prioritize size where measurements show that performance remains acceptable. The historical SLOOP 3 implementation is one example.
- **Every hook's cost is measured** when it goes in, and written into `port/ROOM.md`.
