# SLOOP 2.8.5 dial reference for lesson authors

Use the page, the dial label, and the value the learner can see when writing a cue. For example, “On NOTES, turn [KNOB1] until NOTE says 4.” The tables describe the stock FM-1 at tag `v2.8.5` (`bac9c05`). The player reads the displayed NOTE position on the ordinary synth NOTES page and supports independent STEP and LEVEL feedback for the drum exercise. The tables also include stock controls that have no lesson-state binding. Check the [fitted dial tests](experiments/course_dials.py) before writing a value-based step. See the supported instructions and tested conditions in [WORDS.md](WORDS.md).

## Panel and page selection

The seven detented encoders are [SELECT], [ALGORITHM], [PRESETS], [KNOB1], [KNOB2], [KNOB3] and [KNOB4]. [MASTER] is an analog volume potentiometer read through the ADC. The four numbered knobs follow the four columns from left to right. A dash in the tables means the screen assigns that column no dial. [Panel roles](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/panel.c#L11) · [MASTER ADC](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/hal/fm1_adc.h) · [MASTER volume read](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/main.c#L270)

| Control | Where its meaning changes |
| --- | --- |
| [SELECT] | Moves within an ordinary page family, changes tempo on TRACKS and REC ready (40–240 BPM), picks grid/kit/sound on DRUMS, a style in the visualiser, a section in the HOME menu, or fade 0–15 while holding FX. SONG consumes the turn. |
| [ALGORITHM] | Normally selects track 1–4. With SEQ and a step held, selects the parameter to lock to that step. |
| [PRESETS] | Browses sounds or kits on TRACKS and presets in the browser. On NOTES it chooses a zoom of 8, 16, 32 or 64 steps, capped by pattern length. In the menu it moves between rows. With SEQ and a step held it edits the selected parameter lock. |

Tap a family button for its parameter pages. Hold a layer button for the separate layout below. The HOME screen on this build is TRACKS. Screen priority matters when observing a dial. A held or locked layer, a note/hit sheet, the recording screen, the visualiser or the menu can change the action of the same physical knob. [Page walk and HOME](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui.c#L520) · [Screen selection](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_draw.c#L1078) · [Encoder dispatch](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_input.c#L1258)

## Sequencer and performance screens

| Screen | [KNOB1] | [KNOB2] | [KNOB3] | [KNOB4] |
| --- | --- | --- | --- | --- |
| TRACKS | swing 0–100, all tracks | level 0–100 | steps 1–64 | pan −64…+63 |
| SEQ → NOTES, synth tracks 1–3 | NOTE 1…pattern length, displayed as e.g. 4/16 | PITCH, note name and chord member if applicable | LEN, span in steps, 1…remaining pattern length subject to room | FORCE, GHOST / SOFT / NORM / HARD / ACC |
| SEQ → PATTERN | LEN 1–64 | DIV (nine divisions below) | SWG 0–100 | GATE 1–100% |
| SONG | entry 1…song length | section A–D | bars 1–64 | length 1–16 entries |
| DRUMS → grid | sound, one of 16 lanes | step 1…drum pattern length | hit, right sets on, left clears (--) | level, ghost / soft / norm / hard, or -- on an empty hit |
| DRUMS → kit | kit 1–46, name in header | level 0–100 | reverb 0–100 | pan −64…+63 |
| DRUMS → sound | sound, one of 16 lanes | tune −8…+7 semitones | decay −4…+3 | level 0–100 of the drum track |
| REC ready, empty loop in tempo mode | mode free/tempo | length, turn to 1, 2 or 4 bars | start note/count | quant off/on |

TRACKS shows the last three values for the selected track. SONG allows edits to section, bars and length while stopped. On REC ready, an empty loop in free mode shows only mode and quant. A loop containing notes shows length, start and quant. Count-in and a running free take have no four-dial footer. The visualiser uses [SELECT] for 12 styles and suppresses the TRACKS knobs. [TRACKS, DRUMS and REC](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_studio.c) · [SONG](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_song.c#L78) · [Visualiser styles](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_vis.c#L12)

The drum grid displays the short lane names in this order. The values are `kick`, `kick2`, `snare`, `clap`, `hat`, `open`, `pedal`, `rim`, `snr 2`, `tom l`, `tom h`, `crash`, `ride`, `shake`, `conga`, `bell`. Grid [KNOB2] stops at each end. Its step belongs to the drum track. Several lanes can have hits on that step. Lesson 28 uses two grid dials here. With the hat selected and a soft hit in box 4, turn [KNOB2] until step shows 4, then [KNOB4] until level shows hard. [Drum lanes and kit list](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/drums.c#L20) · [Grid input](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_studio.c#L691)

### What NOTE shows

On NOTES, the large number in the NOTE column is the current **editing step** (`ui.cursor + 1`). Its denominator is the selected track’s pattern length (`P_SLEN`). PITCH shows the selected member’s name and, on a chord, its own fraction such as 2/3. On an empty step NOTE still shows the editing step and the PITCH, LEN and FORCE columns show `--`. [Drawing the four columns](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_draw.c#L977)

| Stock action | Result visible on NOTES |
| --- | --- |
| Turn [KNOB1] right on a three-note chord at step 4 | Starting on its first member, the next two detents leave NOTE at 4 while PITCH selects 2/3 and 3/3. The third detent selects the next eligible step. Going left into a chord selects its last member. |
| Walk across ties, rests or the end | The dial skips TIE continuations, stops on empty steps and wraps at the active pattern length. Playback has a separate playhead. An author who needs the cursor at 4 should read NOTE itself. |
| Play a chord with STEP ADVANCE ON (default) | In step entry, overlapping keys occupy one step, up to four notes on a POLY synth. Releasing some keys holds the cursor there. Releasing the **last** panel or MIDI key advances one step, wrapping at the end. |
| Play with STEP ADVANCE OFF | The final release leaves NOTE on the entry step. A new group of key presses replaces the previous group at that position. [KNOB1] still walks the chord members and then the steps. |
| Turn [KNOB2] | Changes the chosen member’s pitch in semitones (editable MIDI pitch 1–127). On an empty step the first turn inserts the last note. |
| Hold [OCT+] to open the sheet | [KNOB1] now selects a row. [KNOB2] edits SLIDE off/on, NUDGE −32…+31, FILL NORMAL/FILL/NO FILL, or MOVE by step as room allows. On the drum grid, RATCHET ×1–×4 takes the SLIDE row. COPY and DELETE use [OCT+]. [OCT−] closes the sheet. |

These behaviors were replayed using the tagged stock host UI suite, including chord retry with STEP ADVANCE OFF, partial and final release with it ON, and chord traversal across a tie. The suite finished its 20,000-frame input run. [Step entry](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_input.c#L703) · [Dial walk](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui.c#L317) · [Chord-release tests](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/tests/ui_pages_test.c#L1553) · [Dial and tie tests](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/tests/ui_pages_test.c#L1978)

## Parameter pages

In these tables, `%` means 0–100%, `±%` displays −100…+98% (stored −64…+63), `time` spans 1 ms…10 s, `Hz` spans 0.05…40 Hz for an LFO, and `cutoff` spans 30 Hz…16 kHz. The one-knob `filter` runs from LP100 through OFF to HP100. A number without a unit is the value shown by the screen. [Parameter ranges and formatting](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/params.c#L77) · [Time, frequency and level tables](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/tools/gen_tables.py#L46)

| Family → page | [KNOB1] | [KNOB2] | [KNOB3] | [KNOB4] |
| --- | --- | --- | --- | --- |
| ENV → ENV | ATK time | DEC time | SUS % | REL time |
| ENV → ENV DEST | FLT ±% | PIT ±% | SHP ±% | ESYNC OFF/ON |
| LFO → LFO | RATE Hz | WAVE SIN/TRI/SAW/SQR/S&H | PHS 0–127 | FADE time |
| LFO → LFO 2 | SYNC OFF or ten divisions, 4BAR…1/32 | TRIG NOTE/FREE | POL BI/UNI | — |
| LFO → LFO DEST | PIT ±% | FLT ±% | SHP ±% | AMP % |
| FX → FX | DST % | CHO % | DLY % | REV % |
| FX → FILTER | FILT filter | — | — | — |
| FX → SLICER | SLCR OFF/GATE/STUT | PAT 1–16 | RATE 1/8, 1/16, 1/32, 8T, 16T, 32T | DEPTH % |
| FX → INSERT | INSRT type | INS A / DRIVE / BITS / RATE | INS B / TONE / RATE / DEPTH | INS C / LEVEL / LPF / FDBK |
| FX → INSERT 2 | MIX % | — | — | — |
| FX → DLY | TIME, nine delay divisions | FDBK % | COLR % | MIX % |
| FX → REV/CHO | SIZE % | DAMP % | CRT Hz | CDP % |
| SEL → SEL | ROOT C…B, chromatic | SCL, 16 scales | QNT OFF/SNAP/WHITE | CHORD OFF/TRIAD/7TH/9TH/SUS4/POWER |
| SEL → SEL 2 | TRN −24…+24 semitones | STRUM −60…+60 ms | VLEAD OFF/ON | — |
| EDIT → FILTER (ANALOG) | TYPE LP/BP/HP | CUT cutoff | RES % | KTR % |
| EDIT → VOICE | VCE POLY/MONO/LEG/UNI | GLD time | GLMOD RATE/TIME | PRIO LAST/LOW/HIGH |
| EDIT → VOICE 2 | ALLOC ROT/REUSE | DTUNE 0–127 | PAN ±% | MUTE OFF/ON |
| ARP → ARP | MODE, 15 choices OFF…CHORD | RATE, six arp divisions | OCT 1–4 | GATE 1–100% |
| ARP → ARP 2 | SWG 0–100 | PROB % | HOLD OFF/ON | ORD NOTE/PLAY |
| GLO → GLOBAL | BPM 40–240 | SWING 0–100 | CLICK OFF/REC/ON | TUNE −50…+50 cents |
| GLO → MASTER | DUST % | DUCK % | FILT filter | ROLL 1/8, 1/16, 1/32, 32T, 1/64 |
| GLO → SYSTEM | OUT KEYS/SEQ | SYNC INT/USB/TRS | IN NOTES/CLOCK/CH 1–16 | CPU % when configured over USB, otherwise USB status (readout) |
| GLO → DRUMS | CH4 OFF/1–16 | LVL 0–127 | REV 0–127 | DLY 0–127 |
| GLO → MIDI | CH1 OFF/1–16 | CH2 OFF/1–16 | CH3 OFF/1–16 | CH4 OFF/1–16 |
| GLO → MIDI 2 | IN NOTES/CLOCK/CH 1–16 | OTHER SEL/OFF | OUT KEYS/SEQ | BEND 1–12 semitones |
| GLO → MIDI 3 | FX CH OFF/1–16 | DR MAP GM/1-16 | REMOTE OFF/1–16 | CLOCK OFF/OUT |
| GLO → TEXTURE | SRC OFF/VINYL/TAPE/RAIN/WIND/RADIO/ROOM/USR1–4 | LEVEL % | TONE filter | MOVE % |
| GLO → TEXTURE 2 | RATE 1/2/4/8/16 bars | WHEN PLAY/ALWAYS | DUCK OFF/ON | — |
| SAVE → PRESETS | No. 1…current list size | ENG, selected engine | — | FAV ON/-- |
| SAVE → USER | SLOT U01–U32 | LOAD action | ERASE action | SAVE action |
| SAVE → SECTION | SECT A–D | ERASE action | LOAD action | SAVE action |
| SAVE → TOOLS | CLRSQ action | INIT action | — | NEW action |

The six arp divisions are 1/4, 1/8, 1/16, 1/32, 8T and 16T. PATTERN adds 1/2, 1BAR and 2BAR to those six. DLY adds 1/8D, 1/16D and 1/4D to the six. ESYNC ON changes ATK, DEC and REL to 25 choices from 0 to 4BAR. The linked definitions give the full scale and arp-mode lists in dial order. [Enumerated values](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/params.c#L4)

INSERT shows INS A/B/C (%) with its type OFF. SOFT/HARD/FOLD/FUZZ show DRIVE (%), TONE (cutoff) and LEVEL (OFF or dB). CRUSH shows BITS 1–16, RATE in 16 choices from 689 Hz to 44 kHz, and LPF (cutoff). PHASR/FLANG/CHOR show RATE (Hz), DEPTH (%) and FDBK (%). On track 4 the ordinary track parameter pages available are PATTERN, FX → FILTER, SLICER, INSERT and INSERT 2. Track 4 also has SONG, TRACKS, the drum screens, and global pages except PRESETS and USER. TOOLS → INIT is blank for drums. [Dynamic descriptors and page availability](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/params.c#L209) · [Page table](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/params.c#L396)

## Engine EDIT pages

Each cell lists [KNOB1] through [KNOB4] in order. SLOOP displays the engine’s own page title in the footer. All 12 engines in the standard FM-1 build appear below. Each engine name links to its parameter definitions.

| Engine | First EDIT page and its four dials | Second EDIT page and its four dials |
| --- | --- | --- |
| [ANALOG](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_analog.c#L169) | **OSC** · WAVE SAW/SQR/TRI/SIN/PWM · DTN 0–127 ct · MIX % · NOIS % | **FLT** · CUT cutoff · RES % · DRV % · KTR % |
| [DIGITAL](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_digital.c#L156) | **OPS** · ALG 1–8 · R2 · R3 · R4 (each .5, 1–12, 14, 16) | **MOD** · IDX % · MDEC time · FB % · — |
| [PHASE](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_phase.c#L194) | **PHS** · WAVE (8 shapes) · WAVE2 (same 8 or -) · DCW % · ENV % | **LINE** · DTN 0–127 ct · LINE MIX/RING · SUB % · — |
| [LOFI](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_lofi.c#L229) | **CHIP** · CHIP 4BIT, 4B/2, 8BIT, 1BIT, STEP · WAVE PLS/TRI/SAW/NOIS/WRAM · DUTY 0–127 · CRSH % | **MOTN** · SWP % · VIB % · ARP OFF/OCT/MAJ/MIN · TONE % |
| [SAMPLE](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_sample.c#L250) | **SET** · SET (12 sample sets) · TUNE −24…+24 semitones · BITS 0–127 · LOOP OFF/ON | **TONE** · CUT 0–127 · — · DRV % · — |
| [VOICE](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_formant.c#L227) | **VOWL** · VOWL 0–127 · VOWL2 0–127 · TALK time · SHIFT −12…+12 semitones | **TONE** · BUZZ % · BRTH % · Q % · RAND % |
| [TRIO](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_trio.c#L390) | **OSC** · WAVE (16 shapes) · INT2 −24…+24 semitones · INT3 −24…+24 semitones · DTN 0–50 ct | **TONE** · MODE LP/BP/HP/NOT · CUT cutoff · RES % · PW % |
| [WHEEL](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_drawbar.c#L287) | **BARS** · REG (16 registrations) · SUB −8…+8 · BODY −8…+8 · TOP −8…+8 | **TONE** · PERC (7 choices) · CLICK % · DRV % · ROTR OFF/SLOW/FAST |
| [GRAIN](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_grain.c#L452) | **GRAN** · SRC (same 12 sample sets) · POS % · SIZE % · DENS % | **SPRY** · PTCH −24…+24 semitones · SPRD % · RAND % · TONE % |
| [FM6](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_fm6.c#L397) | **OPS** · ALG PAT/1–32 · FB −7…+7 · MLVL ±% · MRAT −16…+16 | **PATCH** · MEG ±% · VMOD −7…+7 · DTUN % · PTCH F1–F8/B1–B27 |
| [PHYS](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_phys.c#L263) | **BODY** · MODEL MODAL/STRNG/MEMB/SYMP · STRC % · BRIT % · DAMP % | **EXCT** · POS % · ACC % · BOW % · EXC % |
| [NOISE](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_noise.c#L286) | **SRC** · MODE ANLG/DUST/LFSR/META · COLR % · FREQ cutoff · RES % | **MOVE** · TRK % · DENS % · DRFT % · CRSH % |

On LOFI, WAVE set to WRAM gives [KNOB3] WAV# (16 tables) and CHIP set to STEP gives [KNOB4] DCY (CONST, D0–D15, L1–L15). On PHYS, MEMB changes STRC to HARM and BOW to BEND, both %. SYMP changes STRC to CHRD (eight choices), POS to SYMP and BOW to BUZZ, both %. On NOISE, LFSR and META change DENS to LEN (eight model-specific values) and CRSH to CLK (0–127 semitones). [LOFI modes](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_lofi.c#L44) · [PHYS models](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_phys.c#L54) · [NOISE modes](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_noise.c#L20)

## Held layers and HOME menu

| Button held → layer | [KNOB1] | [KNOB2] | [KNOB3] | [KNOB4] |
| --- | --- | --- | --- | --- |
| FX → punch | filter, master LP/OFF/HP | dust 0–100 | duck 0–100 | trk flt, selected track LP/OFF/HP |
| EDIT → erase | shift pattern left/right | length, halve/double (1–64 steps) | transp, shift synth pitches by semitone | — |
| ARP → roll | rate, five ROLL divisions | — | — | — |
| SEQ → steps | note (synth, MIDI 0–127) or sound (drum lane) | div, nine PATTERN divisions | swing 0–100 | steps 1–64 |
| SEQ → steps, with step key held | note (transpose the step’s pitches) or sound (drum lane) | vel 1–127 (synth) or level ghost/soft/norm/hard (drum) | ratchet ×1–×4 | nudge −32…+31 in 1/64 of a step |
| SEL → key | chord | scale (all three synth tracks) | keys OFF/SNAP/WHITE | transp −24…+24 semitones |
| GLO → mix | 1 (track 1 level) | 2 (track 2 level) | 3 (track 3 level) | 4 (drum level) |
| SAVE → song | — | — | — | — |

The mix layer shows each level from 0 to 100. In the SEQ layer a key held while turning changes the meaning of all four dials. On a drum track the erase layer omits transp. [Layer input](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_layers.c#L480) · [Layer labels](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_layers.c#L698)

Hold [HOME] to open the menu. [SELECT] changes its section and [PRESETS] picks a row. Turning a numbered knob selects the corresponding row and adjusts its value. The SYSTEM actions on rows 2–4 run on [OCT+] after selection. [Menu rows and displayed values](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_menu.c#L14) · [Menu input](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/ui_menu.c#L249)

| HOME menu | [KNOB1] | [KNOB2] | [KNOB3] | [KNOB4] |
| --- | --- | --- | --- | --- |
| SCREEN | COLOR GREEN/AMBER/CYAN/RED/MONO, plus a loaded theme | ZOOM OFF/ON | KNOB ACCEL OFF/ON | — |
| LIGHTS | LIGHTS OFF/LOW/MID/HIGH | KEYS OFF/C KEYS/WHITE KEYS/ALL KEYS | NOTES OFF/ON | — |
| AUDIO | SPEAKER LOWCUT OFF/ON | USB AUDIO MASTER/FULL | USB RATE AUTO/44.1 KHZ/48 KHZ | FILTER RESO OFF or 1–10 |
| SEQ | STEP ADVANCE OFF/ON | DRUM PREVIEW OFF/ON | — | — |
| SYSTEM | 2ND CORE OFF/ON | HARDWARE CALIBRATION | MIDI LEARN CLEAR | ABOUT |
