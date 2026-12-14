# Fitting TATER to a firmware

Use this checklist when fitting or upgrading firmware. For the existing SLOOP 2.8.5 integration, start with the [recorded decisions](../port/ANSWERS.md), [integration points](../port/SEAMS.md) and [build checks](BUILDING-TATER.md). Making lessons for it requires no new fitting stages.

This guide is for anyone bringing TATER to another FM-1 firmware, either directly or with a coding assistant. Work through the stages in order and record the results in `port/` so other contributors can reproduce the integration.

**Working with a coding assistant:** Show the contributor what each stage established and obtain approval before moving on unless the next stage is already authorized.

Start from the shared [player](../player/) and [tools](../tools/). Check whether the chosen firmware already has a fit before creating a repository. Agree on the first useful result. One small, editable lesson that teaches a real action, can be replaced without reflashing and leaves the instrument playable is a valid deliverable. A larger course, a computer-led mode and a web installer are separate choices.

<a name="stage-0-read-and-ask"></a>
## Stage 0: scope and prerequisites

1. Read `LOCAL.md`, `docs/DESIGN.md`, `docs/HOOKS.md`, `docs/ROOM.md`.
2. Ask question 1 of `docs/QUESTIONS.md`. Then read the firmware's README, manual, build notes, license and
   changelog. Find: how it is built, how it is tested without an FM-1, how it is installed, how often it changes.
3. Use questions 2 to 5 to establish the test scope, hardware access and build environment. Skip optional lesson-authoring questions when the goal is only the firmware integration.

**Stop and show:** a short summary of the firmware in plain words: what it is, its license, how it is built, what
looks easy and what looks hard. Say now if it cannot be done (no source, no build, no place for lessons).

## Stage 1: bring the firmware in, unchanged

1. Pin the upstream tag and commit. Record its license, any bundled assets with separate terms, the kit revision, toolchain and build command in `port/SEAMS.md`. A pinned submodule plus patches and a tracked snapshot plus an upstream file manifest are both working approaches. Either strategy must let the next contributor distinguish upstream code from the fit.
2. Build the stock firmware unchanged, locally or in its pinned CI environment. Compare the actual application and package with the matching upstream release where available. Investigate or account for differences such as embedded build dates. Preserve the logs, hashes, linker output and relevant license notices. A successful build does not exercise the lesson or the instrument.
3. Run its own tests.
4. Get it running without an FM-1: its own simulator if it has one, or an FM-1 emulator that runs firmware packages
   (`joakimeriksson/fm1-emu` runs unmodified packages and can be driven from a script: press a button, turn a knob,
   read the screen and the lights).

**Stop and show:** the build's result, the tests' result, and the firmware running on the computer.

<a name="stage-2-the-room"></a>
## Stage 2: hardware and storage capacity

Follow [the hardware and storage guide](ROOM.md): measure application flash, RAM and lesson storage. If any feature must be removed, ask question 6. Then establish lesson storage using question 7.

**Stop and show:** the measured capacities before and after, and any approved feature removals.

<a name="stage-3-find-the-seams"></a>
## Stage 3: identify integration points

An integration point is a location in the firmware where a TATER hook is connected. Use [the hook guide](HOOKS.md) to identify the subset the first lesson needs, and write it
into `port/SEAMS.md`: the hook, the file and line, and one sentence on what the firmware does there. Change nothing
yet.

Look for the following responsibilities. Some firmware needs new handling at these points:

- where a finished screen is sent to the display;
- where a button, a key and a knob click are first seen;
- where the lights are set;
- the main loop;
- where a USB message from a computer is taken apart;
- where a lesson may safely be written and read back. Check all stock user data, both copies of saved objects, updater cleanup, reset behavior and progress storage. A blank area in one flash image is insufficient evidence.

**Stop and show:** the list, and any hook without a clear integration point.

## Stage 4: level 1, end to end

Connect a minimal lesson end to end. Use the actual gesture the lesson teaches. In addition to a card and its exit control, verify a wrong action, the correct action, release, completion, normal play and a restart. If the lesson needs musical state, connect that specific observation now. For example, confirm the notes the instrument produced as well as the physical key press if the lesson teaches a chord.

Test a normal pack transfer, a wrong fit or unsupported format, insufficient space, interrupted writes and recovery. Verify identity and compatibility before erasing. Validate length, offsets, checksums and allowed checks before using uploaded data. Stop playback or suspend conflicting writes when the fit requires it. Account separately for packed content and mutable progress. A failed replacement must never expose partially written data as a valid lesson. Tell authors whether progress survives resending.

**Show:** the fitted target build, a run from the pack, captures of the tested screens and controls, the measured hardware and storage usage, and the limits of the tests. Check computer-led playback if the fit provides it. For a real FM-1 trial, follow the hardware precautions below.

<a name="stage-5-level-2-the-dials"></a>
## Stage 5: level 2, page and parameter state

Bind the page and knob actions needed by the test lesson. Record the turn direction, displayed value if available, what fills the outlined knob and what actually completes the step. Test wrong direction, reversal, already at target and a hidden or disabled control. For a counted turn combined with a state check, reaching the count alone must not bypass the state check. See [the rule for knobs](HOOKS.md#the-rule-for-knobs).

<a name="stage-6-level-3-as-lessons-need-it"></a>
## Stage 6: level 3, musical state and setup

Add only the musical checks and setups that people will use. Document their spellings, effects on the working song and saved data, restore behavior, supported runtime version and storage cost. Protect the learner’s work on exit, after a wrong key and when a setup would overwrite it. Keep raw test observations local. There is no need to author a course to finish the integration.

## Stage 7: installing and sharing

Provide reproducible build, test, pack and send instructions in the fit, plus its license notices, firmware identity, backup and recovery route. A command-line sender can support a first fit. If you add a web installer, distinguish installing the firmware from sending the lessons after normal startup, and require a compatible device for each operation. Do not assume the same loader, MIDI handshake, package format, storage or upstream redistribution permissions.

## On the real FM-1

- **Ask first, every time.** Installing firmware is done only when the person asks for it in so many words.
- **A full backup first:** the whole flash read off the FM-1 into a file, and the person's own music saved the
  firmware's own way. Write where they are into `LOCAL.md`.
- **Know the way back before going in:** which mode the FM-1 is put into, which page or tool puts the old firmware
  back, and that it was tried.
- **Read the firmware's own warnings.** Some firmwares must not be written straight over another custom firmware.
- **The person presses Install,** not you.
- **Newer FM-1s show faded colors** on firmwares that leave the panel's start-up settings at their reset values
  (sloop-fm1 issue 269). M-VAVE's own table fixes it: see the [historical panel patch](../reference/teachie-beachie-sloop3/changes-to-sloop-3.4.2.patch). Check the target driver and panel revision before copying a table.

## Checks for a change and for release

1. Pack and validate the affected lesson and its rendered screens. Check the fit’s storage and application budgets after runtime changes.
2. Exercise the changed behavior with scripted panel input or the native harness. Also compare the computer-led and standalone paths if both are supported.
3. Before release, run the fit’s documented regression suite, play the installed pack through completion and reboot. Check independent playback with USB disconnected where the emulator allows it. Say whether the test executed the packaged target binary, a native build of the sources, or a host-side fixture.

Then a person, on a real FM-1. The robot always turns exactly the clicks written and never overshoots, so it does
not find what a hand finds.

## Enable assisted lesson authoring

One small test lesson can be enough for a new fit. The [video workflow](LESSONS.md#make-a-lesson-from-a-video) runs on the author’s computer. It adds no video decoder or transcription model to the FM-1.

1. **Reuse the shared files.** Keep [the lesson instructions](../skills/tater-lesson/SKILL.md), [media reference](../skills/tater-lesson/references/media.md) and [media tool](../tools/tater_media.py) together. Preserve the `.agents/skills/tater-lesson` and `.claude/skills/tater-lesson` links. Point assistants directly to the instructions if a checkout loses the links. Keep `build/` ignored.
2. **Describe the fit in `port/AUTHORING.md`.** Link the author guide, vocabulary, packer, checks and safe installation path. State which musical results the player can detect. If it cannot load an export, teach a supported gesture from narration and explain the limitation.
3. **If you support exported music**, document a read-only export path. Inspect files offline, distinguish working edits from saved material, isolate the requested music and report missing sounds. Check the decoded pack against that selection. Explain what a setup overwrites and give the learner a way to decline before it runs.
4. **Try a short narrated example.** Start with supplied captions, then test local transcription if available. Check prompt fit, an incorrect action, success and a safe exit. Compare the actual musical result separately. For collections, verify the correct backing after reordering lessons. Record the limits of the checks and keep raw recordings and evidence private.

For SLOOP, follow [the fitted workflow](../port/AUTHORING.md) and [offline music checks](BUILDING-TATER.md#try-the-music-importer).

## When the firmware's next version comes

1. Update the pinned submodule and reapply the patches, or update the recorded snapshot and its manifest. Review the marked changes and rebuild the stock baseline for the new version.
2. Build and measure application flash, RAM and storage again. If capacity is insufficient, follow [the hardware and storage guide](ROOM.md) and obtain approval for any changes.
3. Review the integration points in `port/SEAMS.md` against the new upstream revision.
4. Run the three checks. Each lesson that stops shows a move that changed. List them before changing any lesson.
5. Show the person the list: the firmware's change, the lessons it touches, your suggestion for each.
