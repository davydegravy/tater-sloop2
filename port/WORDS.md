# Lesson words tested on SLOOP 2.8.5

The control lesson and “Hello” use the following instructions. The packer reports an unsupported action before writing the course. The local player and computer-led player use the same compiled lesson. [Five-step fixture](fixtures/01-control-check.md) · [Hello](../lessons/01-hello.md)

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
| Five-step `hold FX, turn KNOB 1 right` and `turn KNOB 2 left 2` | Observes the held button and signed knob clicks. These steps exercise physical controls. The separate NOTE-dial test in lesson 8 requires the value displayed on the piano-roll page. |

The course file carries the music. The full HOUSE ONE setup is implemented in the fit. Each instruction that names a different song, page, dial or condition needs a corresponding fit hook and an emulator check. [Source score and factory sounds](assets/README.md)
