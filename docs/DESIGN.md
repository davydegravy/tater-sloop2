# TATER design and architecture

For this firmware, the [integration map](../port/SEAMS.md) connects these responsibilities to SLOOP source. [Make a lesson](../port/CREATE-A-LESSON.md) is the starting point for authors.

TATER is a framework for adding interactive lessons to M-VAVE FM-1 firmware. The shared repository provides reusable player components, lesson authoring tools and integration guides. Each firmware integration incorporates the components it needs and provides its own firmware-specific runtime behavior.

Users install a TATER-enabled version of their chosen firmware. Lesson authors work with that integration's supported features and tools. The firmware and lesson packs are separate.

See [Building TATER](BUILDING-TATER.md#implementation-and-verification) for the distinction between shared components and verified firmware integrations.

## The parts

| Component | Shared framework | Firmware integration |
| --- | --- | --- |
| Player | [C readers and input helpers](../player/) validate records and scenes, match gestures and interpret sequence data. | The runtime owns the lesson lifecycle, rendering, panel routing, observations of musical state, audio and persistent storage. |
| From performance to lesson | The [authoring workflow](../skills/tater-lesson/SKILL.md) guides a coding assistant. The [media tool](../tools/tater_media.py) prepares local transcripts and selected frames for review on the computer. | The integration defines how to export and inspect music, resolve sound dependencies and verify what plays. The FM-1 receives the compiled lesson and supported resources. |
| Lesson source | [Python tools](../tools/) read numbered Markdown steps, lay out text and controls, and encode course data. | The packer defines accepted words, checks and resources and writes the wire format the device accepts. |
| Teaching and verification | The kit includes host-side gesture and sequence interpreters and [shared format tests](https://github.com/davydegravy/tater-fm1/tree/main/tests) for the shared formats. | Computer-led lessons, simulated panel actions, display captures, and the means of sending lessons depend on the fit. |

## A fitted copy

Each firmware integration has its own repository.

The repository holds the pinned source under `firmware/`, integration and build records under `port/`, and at least one test lesson under `lessons/`. A contributor can stop with a working small lesson and document enough for others to create more. The [port inventory](../port/README.md) explains what to record.

The firmware and the lesson pack are separate. The sender verifies the intended fit before writing. The runtime checks the pack before making it available. New lesson commands that require new runtime behavior need a compatible firmware update. Changing supported lesson text and steps needs only a new pack.

## Three levels

These are groups of integration work for planning. An integration can implement the capabilities needed for a small test lesson, then expand as contributors need more.

1. **Display and input.** Display a prompt, guide a physical control, handle the press and release, and advance. Choose what reaches the instrument so playable keys sound and lesson choices stay separate.
2. **Page and parameter state.** Bind the page and controls actually used. A value-based step can check the displayed result. A counted turn checks direction and progress. The [hook guide](HOOKS.md#the-rule-for-knobs) explains which approaches the current fits use.
3. **Musical state and setup.** Add only the checks and setups the lesson needs. Examples include recognizing a chord as it sounds, opening a page, loading a score or clearing a track. Each fit documents the side effects on the learner’s music.

## What is the same on every FM-1 firmware, and what is not

The physical controls are shared: fourteen panel buttons, sixteen white and eleven black keys, four numbered knobs, SELECT, ALGORITHM and PRESETS. MASTER is a separate volume control. Printed labels can be shared in lessons, but input IDs, active pages, the effects of a knob turn, lighting policy and safe flash regions must be established on the chosen firmware. A lesson author can use a coding assistant or edit the Markdown directly.

## The font

The [bundled font](../tools/assets/fonts/) contains two sizes of Google Sans. The reusable packers use its metrics to lay out lesson screens and include font data with the lesson. The fit draws those screens. Font metrics and control outlines must agree between the packer and the renderer, including for a held button or a partially filled knob. Native instrument pages and the startup screen have their own rendering and may use different lettering. A web installer may have its own font assets. Keep the font license and trademark notice with redistributed assets.

## The limits

A fit needs firmware source that can be built and modified, space for the application, enough RAM in the right pools, and persistent storage that can be written without damaging user data. Updaters and factory reset code can touch areas outside the application. [Measure each region](ROOM.md) on the target and validate it against the stock flash layout. The contributor must approve any feature removal.

The repository for each fit records its upstream revision, toolchain and tests. Recheck the affected lesson behavior and compatibility when updating upstream. A successful emulator run cannot establish physical sound, panel timing or flash reliability.
