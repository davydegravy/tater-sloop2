# How TATER connects to SLOOP 2.8.5

2026-12-07. The fitted repository keeps the instrument in `firmware/` as a Git submodule. The parent records the
exact upstream commit. A fresh clone with `git submodule update --init` gets the same source and assets. The shared kit is maintained in [tater-fm1](https://github.com/davydegravy/tater-fm1). Before adopting a later SLOOP release, compare its changes against the pinned commit
and repeat the baseline checks. [SLOOP v2.8.5 at bac9c05](https://github.com/isod89/sloop-fm1/tree/bac9c05ea7627449405aa10e48da21d75b6c8c56)

The stock submodule is unchanged. [Prepare the fit](prepare-fit.sh) applies the hooks to a separate checkout. The [full-course player](#full-course-player) section covers the runtime used by new lessons.

## Display startup

The fitted driver sends the M-VAVE V15/V16 voltage and gamma settings before turning on the display. These settings keep colors distinct on newer panels. [Tragiciy documented the settings and panel tests in SLOOP issue 269](https://github.com/isod89/sloop-fm1/issues/269). They apply to every unit, independently of the memory chip. The driver follows the [startup order recorded by the Dinghy project](https://github.com/zvenson/dinghy/blob/main/docs/NEWER-FM1-SCREEN.md), including the display-off pause. TIMER4 measures the waits. SPI remains at 12 MHz.

The [startup test](experiments/lcd_startup_host.c) checks the commands, data and screen clear in the prepared driver. Define `TATER_LCD_RESET` to compare with the original SLOOP 2.8.5 sequence. Check actual colors on the instrument, including drum levels and grey shades. Updating the firmware alone keeps the lesson pack and progress.

## Stage 3 · Source review of SLOOP 2.8.5

The tables map the integration to its stock call sites. The level 1 table follows the kit’s [hook list](../docs/HOOKS.md).
All line links use the pinned commit above. The descriptions distinguish the upstream behavior from the fitted hooks.

### Level 1 · Controls, screen and lessons

| Hook | Where to connect | What the fit needs |
| --- | --- | --- |
| Draw | [main.c:354](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/main.c#L354) · [gfx.c:30](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/gfx.c#L30) · [gfx.c:197](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/gfx.c#L197) | SLOOP pushes rectangles from a reusable 240 × 124 canvas. Draw the lesson in bands after the common call to `ui_draw()`, including when special pages return early. A visible strip must survive stock repaints underneath it. |
| Redraw, please | [ui_draw.c:1142](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_draw.c#L1142) · [ui_studio.c:110](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_studio.c#L110) | `ui.force` makes page renderers repaint cached content. On dismissal or a change of overlay bounds, restore the exposed page and check special screens for stale pixels. |
| Text | [gfx.c:255](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/gfx.c#L255) · [gfx.c:265](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/gfx.c#L265) · [gfx.c:300](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/gfx.c#L300) | The stock font path folds lowercase to capitals and uses native font tables. Supply a drawing and width adapter for the pack’s two Google Sans sizes so the card and its button frames use the same advances. |
| A press | [fm1_input.h:188](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/hal/fm1_input.h#L188) · [ui_input.c:1106](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_input.c#L1106) · [seq.c:2408](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c#L2408) · [panel.c:60](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/panel.c#L60) | Button and key changes are debounced before both the UI and the audio sequencer read them. Capture both edges of lesson-owned controls and keep those controls out of both consumers. The seven knobs pass through `panel_enc`, which applies the calibrated role and direction before page-specific acceleration. |
| Held | [fm1_input.h:84](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/hal/fm1_input.h#L84) · [panel.c:44](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/panel.c#L44) · [ui_input.c:759](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_input.c#L759) | Read physical held state for lesson frames and use the panel mapping for button labels. Keep a captured press owned through release, including if the card advances while the learner is holding it. |
| Do it | [ui_input.c:1074](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_input.c#L1074) · [panel.c:65](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/panel.c#L65) · [seq.c:2406](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c#L2406) | Stock MIDI REMOTE feeds a debounced button mask. A fit still needs one way to deliver a synthetic button, key or knob turn to its normal SLOOP consumer. Identify simulated moves so “Show me” cannot consume its own input twice. |
| Lights | [ui_input.c:214](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_input.c#L214) · [ui_input.c:250](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_input.c#L250) | SLOOP builds bright, dim and background masks for the panel. Apply lesson choices just before the masks are published, then return control to SLOOP’s next pass when the card closes. |
| A tick | [main.c:351](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/main.c#L351) · [main.c:361](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/main.c#L361) | Run the player once per outer UI frame with `fm1_ms`. The inner wait polls input and editor traffic repeatedly. Preserve those events without advancing the lesson clock on every poll. |
| The pack | [eng_sample.c:43](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_sample.c#L43) · [eng_sample.c:66](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_sample.c#L66) · [editor.c:127](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/editor.c#L127) · [editor.c:845](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/editor.c#L845) | Stock maps four slots into readable memory and accepts a sample header with zones. Add recognition for a complete course for this fit. A zero-zone reply alone cannot distinguish a genuinely empty slot from other data. |
| Remember | [main.c:356](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/main.c#L356) · [editor.c:473](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/editor.c#L473) · [fm1_flash.h:245](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/hal/fm1_flash.h#L245) | Queue a progress byte in the validated course’s reserved area. Service it from the ordinary loop when the slot is idle, using SLOOP’s flash writer. Verify readback after restart and cancel pending writes when the pack is replaced. |
| Forget | [editor.c:805](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/editor.c#L805) · [editor.c:839](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/editor.c#L839) · [EDITOR_PROTOCOL.md:292](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/web/EDITOR_PROTOCOL.md#L292) | Detach the active course, font and picture before the first erase of its slot. After a successful finish, discover the replacement. Ordinary editor restore uses the same sample commands and erases a slot backed up as empty. |
| A message | [editor.c:1186](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/editor.c#L1186) · [editor.c:673](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/editor.c#L673) · [editor.c:69](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/editor.c#L69) | The main loop dispatches editor SysEx and sends replies. Add a fit-specific guide command for a computer-led card, lights and input reporting. Report lesson, step and phase for observing the on-device player without advancing it. |
| A note | [seq.c:1889](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c#L1889) · [seq.c:1937](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c#L1937) · [seq.c:3274](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c#L3274) | The sequencer already handles note-on and note-off per track. Queue demonstration notes for that execution context, pair each release with its original track, and distinguish the demonstration from the learner’s echo. |
| The start | [main.c:213](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/main.c#L213) · [main.c:249](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/main.c#L249) · [main.c:254](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/main.c#L254) | The normal boot shows SLOOP’s logo, handles startup calibration, then clears the screen. Open the start card at that transition. The plain card must also work with an empty lesson slot. |

**Two details for the first control test.** `ui_input()` discards button release edges, and the hardware collects note presses but has no separate note-release queue. The audio block independently compares held keys and also reads button state for musical gestures. Decide which presses the current lesson owns before either consumer can act. Keep the decision about advancing a lesson in the main loop. Test a short tap between frames, a held answer released on the next card, and a silent key during playback. [fm1_input.h:202](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/hal/fm1_input.h#L202) · [ui_input.c:1106](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_input.c#L1106) · [seq.c:153](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c#L153) · [seq.c:2406](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c#L2406)

**Slot transfer.** The stock sample writer accepts up to 256 decoded bytes per write on 256-byte boundaries. The existing Teachie Beachie sender’s 400-byte writes cannot be reused directly. Make the fit and slot checks before beginning the transfer, because begin already erases the header sector. Prove that an interrupted transfer, an editor restore and a resend preserve an existing USR3+4 kit when USR2 holds the lessons. [editor.c:805](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/editor.c#L805) · [editor.c:816](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/editor.c#L816) · [Slot decision](ROOM.md)

### Level 2 · Which page and what its knobs read

| Hook | Where to connect | What the fit needs |
| --- | --- | --- |
| Which page | [ui.c:97](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui.c#L97) · [ui_draw.c:1078](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_draw.c#L1078) · [ui_draw.c:1104](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_draw.c#L1104) | Start with `cur_page()` and follow the display’s priority for a held layer, confirmation, record screen, SONG, menu or visualiser. A base page number alone can describe the page hidden under the controls. |
| A dial | [ui_draw.c:915](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_draw.c#L915) · [ui_draw.c:981](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_draw.c#L981) · [ui_input.c:420](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_input.c#L420) · [ui_studio.c:475](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_studio.c#L475) | The general pages and the drum grid draw their values in different places. For lesson 8 the NOTES dial displays `ui.cursor + 1` and a knob click can select a different note at the same step. For lesson 28 use the drum grid’s selected step and its displayed hit level. |

For lesson 8, let the frame follow the displayed step when the learner overshoots and returns. The instruction to write a note at step 4 also needs the note to exist on that step. Keep the blink target and the completion check independent. The seven detented encoders share a calibrated reader, while MASTER is sampled separately as an absolute volume position. [ui_draw.c:976](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_draw.c#L976) · [panel.c:60](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/panel.c#L60) · [main.c:270](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/main.c#L270)

### Level 3 · First words for “Hello”

| Hook | Where to connect | What the fit needs |
| --- | --- | --- |
| Is it true? | [ui_input.c:1238](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_input.c#L1238) · [seq.c:3281](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c#L3281) · [seq.c:2579](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c#L2579) | The PLAY button posts a request. Read `song.playing` for “playing” and “stopped” after the sequencer acts on it. |
| A number | [seq.c:3566](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c#L3566) · [seq.c:2516](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/seq.c#L2516) | For “wait 4 bars”, measure elapsed musical time from the beginning of the step using SLOOP’s transport clock. The beat advances during playback and SLOOP counts four beats per bar. |
| Set it up | [project.c:489](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/project.c#L489) · [project.c:1123](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/project.c#L1123) · [project.c:1132](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/project.c#L1132) · [ui.c:1034](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui.c#L1034) | SLOOP can apply a working loop, store or load a section, and select a track. “HOUSE ONE section C, track lead” still needs a decoder for the four-track lesson song and a test of what survives autosave and restart. |

See [linked build sizes](ROOM.md) and [packaged emulator results](COURSE-RESULTS.md) for the implemented hooks.

The [Stage 4 design and host checks](STAGE-4-DESIGN.md) explain how to use these sites for the first card
and five-step lesson, including what each check established before building the fitted firmware.

### Applying the first fitted hooks

Run `sh port/prepare-fit.sh build/first-card` with a new destination. It checks out the pinned SLOOP source,
applies the [marked calls](sloop-2.8.5.patch), and copies the [shared card](../player/start_card.h) and its
[SLOOP implementation](tater_sloop.h) into that build tree. The submodule remains the stock comparison.
GitHub Actions uses the same command and stock toolchain to create the fitted package.

The input hook keeps the two octave buttons through release. The [LCD clipper](tater_lcd_clip.h) keeps
stock pixel transfers outside the active card, strip or corner reminder. When a bitmap crosses the
corner, the visible rows retain their original source stride. The player draws its text and control
outlines together in SLOOP's canvas. It requests a stock redraw when previously covered pixels become
visible again. The [LCD bus check](experiments/lcd_overlay_host.c) verifies every transmitted pixel. On the empty-pack start card, [OCT+] reports
that no lessons are loaded. [OCT-] returns to the instrument from either view.

The [host check](experiments/start_card_host.c) uses the fitted drawing and input functions with SLOOP's
font and canvas. Run the separate [emulator comparison](experiments/start_card_emulator.py) with four
arguments in order: the fm1-emu executable, the stock package, the fitted package, and a new output
directory. It saves the card, the empty-course reply, the restored TRACKS page, and the page after [PLAY].

### “Hello”

The course supplies pre-laid-out display commands, performance steps, the font and four native song projects compressed as differences. The fit clips normal LCD writes above the active strip and combines physical and demonstration keys at the stock keyboard reader. A separate input-event history records learner edges. The sequencer accumulates musical units only while playing. Lesson conditions read that clock and the transport state. The loader stops transport, applies the packed arrangement through SLOOP's section storage, and opens TRACKS on the lead. The computer reads the course identity and timestamped events and can present a single installed step. The sender checks which pack formats the firmware can read before replacing a course.
[Player](tater_lesson.h) · [Music and clock](tater_perform.h) · [Song loader](tater_house.h) · [Stock seams](sloop-2.8.5.patch) · [Verified words](WORDS.md)

### Piano-roll dial

The current-page and dial hooks are in [tater_dial.h](tater_dial.h). The normal pitched NOTES page supplies
the one-based cursor shown by the first dial. Its note mask includes an onset for any pitch of a chord and
skips tied continuations. The shared [sequence interpreter](../player/sequence.h) evaluates the page wait,
numeric target and written-note conditions. The computer can read the same observations for the current
prompt using guide operation 15. The [stock page inventory](DIALS.md) identifies the other controls.

[tater_display.h](tater_display.h) clips stock LCD writes around the instruction strip. A top strip
advances the source pointer of a crossing bitmap by the skipped rows. The covered rows and knob fill are
drawn in [tater_scene.h](tater_scene.h). The native NOTE number remains visible below the one-line prompts.

## Full-course player

The T2C4 record adds optional length-delimited fields for choices, hints, musical conditions, demonstrations, the suggested gestures and setup commands. The generic stream reader validates record boundaries. The fitted validator then checks the arguments against SLOOP's tracks, pages, keys and ranges before a course is mounted. Course data, music and font live in a user sample slot. The linked firmware contains the player and its bindings. [Stream reader](../player/course4_stream.h) · [Fitted validator](../player/course4.h) · [Course packer](pack_course.py)

The local player reads these records directly. The computer-led client selects a record with guide operation 11, then polls operation 16 with the current revision until the FM-1 reports its next step. Both use the same state checks and same display and input handling. Changing a lesson revises the input history so a button release from an earlier prompt cannot answer the new one. [Player](tater_course_run.h) · [Computer-led client](tater_hello_host.py) · [Guide dispatch](tater_lesson.h)

| SLOOP code | What TATER observes or changes |
| --- | --- |
| Transport and arrangement | The stock start sets the bar origin. Natural arrangement completion advances an event counter. This lets a lesson distinguish stopping early from hearing the final bar. [Transport patch](course-end.patch) |
| UI messages, punch FX and recording | Native events identify fresh saves, recalls, punch triggers and completed takes, even when the same action was performed on the previous step. [Event patch](course-state.patch) |
| Working tracks, drum grid and saved sections | Read actual pitches, onsets, per-lane drum hits and levels, track state, page, selected section and arrangement entries. Musical setup loads use the same native structures as SLOOP. [State bindings](tater_course_state.h) · [Setup bindings](tater_course_setup.h) |
| Factory data | Store artwork, kits and selected DSP tables losslessly and reconstruct their native bytes before playback. The toolchain compares the decoded representation with stock. [Packing test](experiments/course_room.py) · [Audio comparison](evidence/course-audio/README.md) |

All target changes are applied by the fit preparation script to a separate source tree based on the tagged submodule. To refit after an upstream change, run this stage first and check the native state/setup tests, linked room and actual panel playbacks. [Fit preparation](prepare-fit.sh) · [Full-course results](COURSE-RESULTS.md)
