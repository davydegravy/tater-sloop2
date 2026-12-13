# Make a lesson with a coding assistant

Open this repository in Codex or Claude Code. Ask for a TATER lesson in your own words. If your assistant does not pick up the workflow, ask it to read [the lesson instructions](../skills/tater-lesson/SKILL.md) and this page.

> I made this loop. Use the bass and drums from my export. Show the learner how to play the part I demonstrate, then give them time to improvise. Keep the lesson private and show me the screens first.

You can also start with a musical idea, an export alone or a brief description of a technique. A single lesson is fine. A guided jam can have just a few cues.

## If you record a video

Talk through your actions, even during an informal session. No script needed. Name the track or page, the controls you touch, any important values and what you want the listener to hear. Leave a little room for the music. Keep your voice clear above it. A steady view of the screen and controls makes small details easier to check.

Give your assistant the local recording and, if available, timed captions. You can add a voiceover to an existing performance. YouTube is optional. Ask for “no frames” to use narration alone, or “take a closer look” for difficult passages. Standard checks a few moments selected from the narration. Local transcription needs FFmpeg and whisper.cpp with a downloaded model. Existing captions skip Whisper. Review any uncertain words with the assistant.

## Give the assistant your music

With SLOOP 2.8.5 running normally, stop playback. Open the SLOOP editor and choose **Song & sections → Export this song**. Leave the music on the instrument as you want it heard. The first export is usually enough. Another export can document an earlier stage of a complex performance.

The file can include other music saved in A–D. Tell the assistant whether you want the current loop, a particular section or the arrangement. You do not need to fill empty sections to share a loop. Keep your original export private. Check any custom sounds with the assistant. A song file alone cannot provide the audio in a personal sample slot.

## For the assistant

Use an ignored build directory for private work. Keep originals untouched. For video, follow [local media processing](../skills/tater-lesson/references/media.md). Useful vocabulary includes SLOOP, FM-1, press PLAY, SEQ, pluck and the verified names of the sounds. A vocabulary prompt can bias transcription. Never treat that prompt as evidence.

### Inspect and select

Run from the repository root. Set SONG to the creator's export. The inspector reads files offline. It never opens a device port.

```sh
python3 -B port/inspect_song.py "$SONG"
python3 -B port/inspect_song.py "$SONG" --source loop --track 1
mkdir -p build/draft
python3 -B port/inspect_song.py "$SONG" --source loop --extract build/draft/backing.sloopsong
```

The summary lists tempo, swing, track lengths, divisions, stored preset indices, mix levels, onset counts, known dependencies and order. Preset labels come from the pinned firmware submodule when present. A label identifies the base sound. The track can contain edits. Use `--track 1` through `4` for individual pitches, chords, step spans, hit levels, repeats, timing, parameter locks and raw named track parameters. Use `--track all` only when needed. Step spans describe programmed length. The engine, gate, transposition and envelopes also affect what is heard. Inspect only the selected project if the creator already specified it.

| Source | Music included in the resource |
| --- | --- |
| `loop` | Current working project only. |
| `A`, `B`, `C` or `D` | One occupied saved section only. |
| `arrangement` | Order and the saved sections it plays. References to missing sections fail. Other slots repeat the first played section. |
| `all` | All four saved sections and their order, including any unused sections. Use only when all four are intended for the lesson. |

The player expects four sections. A single selection fills A–D with identical copies and uses one four-bar A entry. Its pattern lengths do not change. Saved arrangements exclude the working edit. Each selected native project is preserved whole, including muted tracks, dormant steps and automation. Inspect this material before sharing. A derived export has a neutral name and excludes original file metadata. Extraction requires a fresh path. Never include a full instrument backup.

A missing custom sample, drum kit or FM6 bank patch can change playback. The packer stops on detected external references. Explain the exact dependency. Get the creator's decision before changing their sound. Drum sound tweaks and native project bytes survive packing. Unstored edits, live punch effects and the actual samples in user slots cannot be recovered from a song file. Do not assume the saved state documents the order of performance gestures.

### Write and pack

Follow [Make a lesson](CREATE-A-LESSON.md) and [SLOOP words](WORDS.md). For a selected loop use `song BACKING section A`. For an arrangement use the intended letter. Track aliases are positional. Bass, lead, chords and drums refer to tracks 1–4, regardless of their actual sounds. Use `Do` for guidance and a supported `Until` when the state matters. An onset check can accept the wrong pitch. Include a warning and a chance to decline before any setup replaces music. Check how to exit on the current player.

```sh
python3 -B port/pack_course.py --song build/draft/backing.sloopsong build/draft/demo.tater build/draft/01-*.md
python3 -B port/inspect_song.py "$SONG" --source loop --verify build/draft/demo.tater
```

Supply all numbered files in order for a course. The matching demo.credits.json adds the approved author and optional channel and video cards. A source pack has one backing. Build separate packs for distinct songs, then [assemble a collection](CREATE-A-LESSON.md#combine-lessons-from-several-creators). Verify the selected music again with `--verify build/mix.tater --lesson 2` for the second collection entry. Check creator, course and order in the browser.

### Review in an emulator

Use a matching firmware package, fm1-live and the test dependencies in [the fit guide](README.md). Set EMU and FW to the executable and firmware package. Use a fresh output path. Include a wrong gesture suitable for the actual task. In this example step 5 expects another key. Omit `--check-sections` if the lesson intentionally edits saved sections or never loads music.

```sh
python3 -B port/experiments/course_walk.py "$EMU" "$FW" build/draft/demo.tater build/review \
  --sources build/draft --preview --check-sections --wrong '1:5:tap box 3'
```

This exercises a source pack in disposable virtual flash. Use one numbered file per lesson. The harness follows the scripted route, including generated credit cards. It cannot judge improvisation. Use supported Robot actions for a test performance. Inspect the final successful run under build/review/lesson-01/run-1 or the later retry. Review the step PNGs, panel trace, preview.wav and review.json. Look for covered labels, clipping, accidental advances and stuck waits. Check hints and alternate routes separately. A few special timings and branching lessons can need dedicated tests.

For a lesson that starts an unaltered working loop with [PLAY], compare a stretch before any learner edits or other input. The command below independently loads the input loop via the virtual editor. It needs a preview with three uninterrupted seconds of music and audible sound near the start.

```sh
python3 -B port/experiments/compare_loop.py "$EMU" "$FW" "$SONG" \
  build/review/lesson-01/run-1 build/comparison --seconds 3
```

Review direct.wav and the preview as well as onset, level difference and waveform correlation. Different initial phases or effects can change samples. No correlation threshold proves musical equivalence. For deliberate differences such as an empty lead track, compare the expected setup and listen to the changed part independently. A saved-section check does not verify the working mix.

Prepare an editable private candidate with the selected backing, sources, pack, credits and [catalog information](INSTALL-PAGE.md). Include tested version, hashes, evidence, known limitations and attribution. Keep the original recording, unrelated music and raw reports local. Follow [installation precautions](INSTALL-PAGE.md#firmware-and-course) before asking the owner to try it. Get explicit approval before transfer or publication.
