# Building and testing TATER for SLOOP 2.8.5

This repository builds the SLOOP 2.8.5 fit. Develop reusable changes in the [shared TATER kit](https://github.com/davydegravy/tater-fm1), then check them here. To bring TATER to another firmware, start with [Fitting TATER](FITTING.md). To make a lesson for an existing integration, start with [Writing lessons](LESSONS.md).

## Implementation and verification

The framework contains runnable tools and shared player components. Each firmware integration implements its own hardware-facing behavior and documents its supported features, release status and hardware test results. When documenting a fit, distinguish a feature present in code, a tested native build, a packaged target run in an emulator and an observed result on a physical FM-1. Record the revision and test scope. A host test of a USB message handler does not establish physical USB or flash behavior.

## What belongs in each repository

This fit includes reusable C player code in [player/](../player/), Python authoring and playback tools in [tools/](../tools/), and the [Teachie Beachie reference](../reference/README.md). Each firmware integration owns its hardware bindings, supported lesson commands, wire protocol, storage, build and device tests. Build a lesson pack in the repository for the firmware that will receive it.

| Shared framework | Supplied by each firmware integration |
| --- | --- |
| Reading numbered steps, hints and replies from Markdown | Names and meanings of the instrument's tracks, pages, dials, effects and musical actions |
| Layout of cards, strips and outlined controls using the bundled [lesson font](../tools/assets/fonts/) | Drawing the result on its display, reading controls and setting panel lights |
| Course records, scene bounds, gesture matching and sequencing | Playing notes, observing the musical clock, checking a lesson's conditions and setting up its song |
| Encoding and reading the lesson directory and its tagged fields | Finding storage, remembering progress, fitting the player into flash and RAM, and transferring lessons safely |

Keep a Git remote for the shared framework in each integration repository so improvements can travel between them. Checks that depend on a particular instrument’s musical state belong in its integration.

## How a full course is stored

The shared tools support several lesson-pack formats. The following describes the C4 course format and the smaller card format; integrations choose the format their runtime supports.

The [Markdown reader](../tools/tater_author.py) preserves the order of a step's fields, including repeated hints. The [scene compiler](../tools/tater_course_scenes.py) lays out the main screen, each hint and each answer reply separately. A corner strip records its [bounds](../player/scene.h) so the instrument can keep drawing around it.

The full-course format, C4, retains the lesson directory, two font offsets and firmware-specific resource used by the earlier C2 and C3 formats. Each step stores its length, kind and flags, followed by tagged fields with lengths. The fit supplies the instructions for actions such as placing a kick. It checks each instruction against the pages, controls, tracks and storage it supports before executing a setup. The transfer also identifies the intended fit. See the [course writer](../tools/tater_course_stream.py) and [C directory reader](../player/course4_stream.h).


For a smaller fit, reuse the [basic card reader](../player/course.h), [gesture matcher](../player/gesture.h) and [scene validation](../player/scene.h) and support only the fields needed by the test lesson. A fit can wrap these in its own versioned pack. The sender and reader must agree on the envelope, fit identity, validation and progress layout. Sharing Markdown or a scene format does not make finished packs interchangeable.

## Check this fit

Use Python 3, Pillow and a C compiler for these checks. From the repository root, pack the supplied example course and run the focused format and credit checks:

```sh
mkdir -p build
python3 -B port/pack_course.py build/example-course.tater
python3 -B port/experiments/course_schema_check.py
python3 -B port/experiments/course4_schema_check.py
python3 -B port/experiments/credits_check.py
```

[Make a lesson](../port/CREATE-A-LESSON.md) gives the single-lesson command. The [C4 schema regression](../port/experiments/course4_schema_check.py) expects the 30 supplied lessons. The [scene check](../port/experiments/course_scene_check.py) compares the shipped course to its 30 numbered sources. The [panel walk](../port/experiments/course_walk.py) and [unplugged replay](../port/experiments/course_unplugged.py) exercise routes designed for that material. An independent author must test their own prompts and completion conditions.

For a target build, initialize the pinned source with `git submodule update --init firmware`. Follow the [SLOOP fit workflow](../.github/workflows/sloop-fit.yml) for tool versions, dependencies, the patched build, native harnesses, size checks, packaged files and simulated browser installation. Use the [recorded emulator results](../port/COURSE-RESULTS.md) to identify which behavior was exercised on which build. Follow the [physical test procedure](../port/HARDWARE-TRIAL.md) for real USB, panel, sound and persistence checks.

For a change to shared formats, also run `python3 -B -m unittest discover -s tests` **in the main TATER kit**. That suite is maintained there.
