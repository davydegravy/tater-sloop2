# Lesson words tested on SLOOP 2.8.5

The five-step control lesson, “Hello” and the piano-roll dial check use the following instructions. The packer reports an unsupported action before writing the course. The local player and computer-led player use the same compiled lesson. [Five-step fixture](fixtures/01-control-check.md) · [Hello](../lessons/01-hello.md) · [Piano-roll dial check](fixtures/02-note-dial.md)

| Authored instruction | What this fit reads or does |
| --- | --- |
| `OCT+: Go` or `Next` | Blinks the printed [OCT+] button and waits for a fresh press and release. The answer keeps both edges away from SLOOP. |
| `press PLAY` / `Until: playing` or `stopped` | Shows [PLAY] as the suggested action and forwards it to SLOOP. The condition reads the sequencer's actual playback state. |
| `Wait: 4 bars` | Accumulates 16 beats while SLOOP's sequencer is playing. Pausing the transport freezes the wait. |
| `Setup: song HOUSE ONE section C; track lead` | Replaces the loop, saved sections A–D and song order with the packed four-track arrangement. Opens TRACKS with the lead selected, octave zero and transport stopped. |
| `Play`, `Echo` and named phrases | Demonstrates physical-key pitches through SLOOP's ordinary voice. Echo accepts the spelled notes in order after the demonstration. Wrong notes leave the next expected key lit. |
| `box 5`, `black 2` | Fifth white key or second black key counted from the left, independent of the displayed octave. |
| `Keys: silent` | Captures learner piano keys and their releases for the step. Notes already sounding before that step still receive their release. |
| `tap E4 or any key` | Points at E4 and accepts any fresh piano-key down. |
| `Reply` | Displays the reply for 1.2 seconds. |
| `Card`, `Strip`, `Big` | Draws a full card, bottom strip, or large words using the packed Google Sans font. A strip leaves the instrument visible and active above it. |
| Five-step `hold FX, turn KNOB 1 right` and `turn KNOB 2 left 2` | Observes the held button and signed knob clicks. These steps exercise physical controls. For an instruction about a displayed number, use the dial words below. |
| `Strip top` | Draws the instruction across the upper edge of the stock screen. Keep the prompt on one line when the learner needs to see NOTE immediately below it. |
| `Until: page is NOTES` | Waits until the ordinary pitched piano roll is visible. A button tap can suggest the route. An open sheet or a different page keeps the lesson waiting. |
| `Page: NOTES` and `Until: KNOB 1 says 2` | Reads the box number printed under NOTE. The frame fills as that number approaches 2. At 2 the step completes without a keypress. |
| `Dial: KNOB 1 says 4`, `Do: tap A3` and `Until: bass has notes on boxes 1 4` | Lights the third white key when NOTE shows 4 and box 4 still needs a note. The lesson checks written note starts in both boxes. As in the original lesson, the key suggests a pitch and the completion condition accepts any pitch. |
| `Setup: song HOUSE ONE section C, 1 bar; bass empty; mute lead chords; track bass; page TRACKS` | Prepares the first bar of section C for bass step entry, opens TRACKS and preserves the learner’s STEP ADVANCE setting. The saved sections retain the full song. |

The stock pages and their dial labels are listed in [DIALS.md](DIALS.md). This fit currently exposes the displayed NOTE number to lesson authors. Compound note checks cover the first sixteen boxes.

The course file carries the music. The full HOUSE ONE setup is implemented in the fit. Each instruction that names a different song, page, dial or condition needs a corresponding fit hook and an emulator check. [Source score and factory sounds](assets/README.md)
