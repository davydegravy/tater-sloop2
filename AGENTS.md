# Working on TATER for SLOOP 2.8.5

Read `LOCAL.md` if present. It holds local tools, device information, backup locations and the owner's preferences. Keep it outside Git. These instructions apply equally to Claude Code, Codex and other coding assistants.

| What the person wants | Where to start |
| --- | --- |
| Work from an idea, video or music export | [Lesson authoring](skills/tater-lesson/SKILL.md) and [SLOOP import and review](port/AUTHORING.md). |
| Create a lesson or course | [Make a lesson](port/CREATE-A-LESSON.md), [SLOOP lesson words](port/WORDS.md) and the particular lesson source. A standalone tutorial, walkthrough, musical exercise or vibe session can be one lesson. |
| Help with a confusing step | Read the exact lesson, step and notes. Confirm the visible page, control and expected result against the [SLOOP guide](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/GUIDE.md) or the relevant binding. Ask what the learner sees if you need it. |
| Publish someone's work | [Install and publish](port/INSTALL-PAGE.md). Keep the submitted source, pack, approved author credit and music attribution together. The catalog can list independent contributors. |
| Work on SLOOP firmware or the player | [Fit index](port/README.md), [architecture](docs/DESIGN.md), [SLOOP integration points](port/SEAMS.md), [memory and storage](port/ROOM.md) and the [build and test workflow](.github/workflows/sloop-fit.yml). |
| Adapt shared code or start a different fit | [Shared components and their checks](docs/BUILDING-TATER.md) and the [fitting guide](docs/FITTING.md). One small working lesson can be a complete integration. |

## Working with authors and learners

Use the firmware's printed controls. In learner-facing text put every knob, button and numbered key in brackets so it draws with its outline. Show the page and value a learner needs. Choose a strip position that keeps them visible. Test a wrong action as well as success. Include explanation and a closing cheat sheet where useful. A musical exercise can also leave the player room to improvise.

Check [the supported vocabulary](port/WORDS.md) before proposing a setup, action, hint or completion condition. If it cannot express a lesson, explain the limitation and the implications of changing the runtime. An ordinary lesson or credit edit only requires repacking and sending. The included course is an example. Do not silently add new entries to it or assume the author wants to build a whole course.

## Working from a performance

Start with the [creator guide](port/AUTHORING.md) and [local media instructions](skills/tater-lesson/references/media.md). Require narration for video, including a voiceover or the creator’s transcript of their explanation. Accept an idea or an export on its own. Prefer existing captions. Default to Standard, use Off for no frames and Detailed for difficult moments. Review selected cues only and reuse the cache. Verify narrated control names and values. Ask about consequential gaps.

Inspect the export offline with `port/inspect_song.py`. Resolve the working loop versus saved music, missing sounds and intended selection before packing. [Check the music](port/AUTHORING.md#write-and-pack) in both the source pack and any collection. Test the decline route as well as playback. Keep recordings, original exports, cues and review output private. Obtain the author’s approval for the exact material to publish.

## Hardware, privacy and source

- Confirm authorization before installing tools, committing, pushing or writing to the instrument. Firmware installation needs an explicit request, a full flash backup, a separate export of the owner's music and a known, tested recovery route. The owner presses Install. See [physical testing](docs/FITTING.md#on-the-real-fm-1).
- A pack transfer replaces the active lessons and resets the selection. Starting a lesson can also replace music. Tell the owner which operation is about to happen and what to save. Never choose a personal sound or kit to erase. Leave the instrument alone for documentation or offline testing.
- Keep machine details in `LOCAL.md`, raw hardware notes in ignored `port/HARDWARE-TEST-NOTES.md`, and photos and captures with personal data under ignored `build/`. Publish only a scoped verification result and any public credits supplied by the author.
- Review unfamiliar upstream code before building it. Keep SLOOP pinned, carry changes in the integration, mark upstream edits with TATER, and preserve the firmware, framework, reference and font licences and attribution. Obtain the owner's approval before removing a stock feature.
- Read only the paths needed for the job. Record the firmware and pack revisions and distinguish pack validation, native tests, packaged-target emulator tests, browser tests with simulated MIDI, and observations on a physical FM-1. A CI build or simulated transfer alone cannot verify a real instrument. [Recorded evidence](port/COURSE-RESULTS.md).
