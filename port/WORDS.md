# Lesson words for SLOOP 2.8.5

Use these words for any lesson or course built with the [SLOOP packer](pack_course.py). The standalone and computer-led players use the same compiled steps. A **Do** names the suggested gesture. An **Until** checks the resulting instrument state, which can allow another route to the same result. Some steps require a fresh gesture or a particular musical event. The compiler rejects unknown instructions before it writes the pack. [All lesson sources](../lessons/) · [Firmware conditions](tater_course_state.h) · [Setup bindings](tater_course_setup.h)

| Authored instruction | What this fit reads or does |
| --- | --- |
| `OCT+: Go` or `Next` | Blinks the printed [OCT+] button and waits for a fresh press and release. The answer keeps both edges away from SLOOP. |
| `press PLAY` / `Until: playing` or `stopped` | Shows [PLAY] as the suggested action and forwards it to SLOOP. The condition reads the sequencer's actual playback state. |
| `Wait: 4 bars` | Accumulates 16 beats while SLOOP's sequencer is playing. Pausing the transport freezes the wait. |
| `Setup: song BACKING section A` | Load this lesson’s [packed song](CREATE-A-LESSON.md#use-music-in-a-lesson) and open section A. For an [imported working loop](AUTHORING.md#inspect-and-select), A–D each contain the same loop. Requires `--song` when packing. The suffix `, bar 2` selects the second 16-step bar when all four tracks contain it. This setup replaces the working loop, A–D and their order. |
| `Setup: song HOUSE ONE section C; track lead` | Replaces the loop, saved sections A–D and song order with the packed four-track arrangement. Opens TRACKS with the lead selected, octave zero and transport stopped. |
| `Play`, `Echo` and named phrases | Demonstrates physical-key pitches through SLOOP's ordinary voice. Echo accepts the spelled notes in order after the demonstration. Wrong notes leave the next expected key lit. |
| `box 5`, `black 2` | Fifth white key or second black key counted from the left, independent of the displayed octave. |
| `Keys: silent` | Captures learner piano keys and their releases for the step. Notes already sounding before that step still receive their release. |
| `tap E4 or any key` | Points at E4 and accepts any fresh piano-key down. |
| `Reply` | Displays the reply for 1.2 seconds. |
| `Card`, `Strip`, `Big` | Draws a full card, bottom strip, or large words using the packed Google Sans font. A strip leaves the instrument visible and active above it. |
| Five-step `hold FX, turn KNOB 1 right` and `turn KNOB 2 left 2` | Observes the held button and signed knob clicks. These steps exercise physical controls. For an instruction about a displayed number, use the dial words below. |
| `Strip top` | Draws the instruction across the upper edge of the stock screen. Keep the prompt on one line when the learner needs to see NOTE immediately below it. |
| `Until: echo throw` | Waits for SLOOP to engage a new echo throw from the panel. Hold [FX] and [OCT+] together. A short overlap counts, and the player can release either button first. |
| `Until: page is NOTES` | Waits until the ordinary pitched piano roll is visible. A button tap can suggest the route. An open sheet or a different page keeps the lesson waiting. |
| `Page: NOTES` and `Until: KNOB 1 says 2` | Reads the box number printed under NOTE. The frame fills as that number approaches 2. At 2 the step completes without a keypress. |
| `Dial: KNOB 1 says 4`, `Do: tap A3` and `Until: bass has notes on boxes 1 4` | Lights the third white key when NOTE shows 4 and box 4 still needs a note. The lesson checks written note starts in both boxes. As in the original lesson, the key suggests a pitch and the completion condition accepts any pitch. |
| `Setup: song HOUSE ONE section C, 1 bar; bass empty; mute lead chords; track bass; page TRACKS` | Prepares the first bar of section C for bass step entry, opens TRACKS and preserves the learner’s STEP ADVANCE setting. The saved sections retain the full song. |

## Words used in the full course

| Authored example | What the instrument checks |
| --- | --- |
| `Until: drums has KICK on boxes 1 5 9 13` | Reads those four hits in the KICK lane of the current drum track. Each missing hit has its own guide light. |
| `Until: 2 tracks or more` | Counts working tracks containing an onset. A sustained note does not add another onset. |
| `Until: swing above 65` | Reads global SWING. Level checks read the selected musical parameter, including the separate drum master level and sends. |
| `Until: HAT is hard in boxes 4 8` | Checks the HAT hit at each named box. STEP and LEVEL feedback read the grid cursor and that hit's own dynamic. |
| `Until: section saved` | Requires a fresh native save confirmation for A, B, C or D. `AGAIN: A` is the request to confirm an overwrite. |
| `Wait: until bar 5` and `Wait: until song ends` | Count from the start of the current performance across section changes, and observe a natural end of the playing order. |
| `OCT-: Intro → right` | Scores a listening choice and displays its authored right or wrong reply. A choice can jump to another numbered step, change the musical setup, or return to an earlier card. |
| `Hint`, `Strip corner`, `Robot` | The musician can wait for a hint, continue trying, or request help. A corner reminder keeps the instrument available during free composition. Robot instructions describe the tester's panel actions. |
| `song mode if ready` | The next Play uses the arrangement if all sections it references exist. Otherwise the working loop plays, leaving all saved sections and the order intact. |
| `*(confirm section loads)*` | During this step, hold [SAVE] and tap the same occupied section key twice within three seconds to load it or queue it during playback. While still holding [SAVE], subsequent sections extend the chain as usual. Empty slots and save keys retain their normal behavior. |
| `start empty song` | Clears the working loop, all four saved sections and the song order. Use only after a clearly labeled choice explaining what will be erased. Empty sections cannot be recalled over new work. The older `new project` word leaves saved sections and order alone. |
| `Setup: new project`, `song HOUSE ONE section C, 1 bar` | Build a fresh working loop or load the packed four-track score. Lessons can prepare individual tracks, drum lanes, patches, keys, mutes, effects, sections and arrangement entries. |

Use a numbered lesson as the spelling reference and run the packer after editing. The fit's page/dial inventory and the compiler's recognized forms describe additional bindings. [Stock pages and dials](DIALS.md) · [SLOOP words](sloop_course_words.py) · [Full-course compiler](../tools/tater_course4.py)
