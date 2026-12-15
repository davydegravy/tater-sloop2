# Make a lesson with a coding assistant

You can turn a narrated FM-1 performance into a lesson without typing out the notes or learning the lesson format. Open TATER for SLOOP 2.8.5 in Codex, Claude Code or another coding assistant. Give it the paths to your recording and exported song on your computer.

> Here’s my video and the song I exported. Use the loop I was playing, including my sounds. Let someone hear it once. Give them a choice between building the beat with me and jumping straight to playing along. Show me the screens, let me hear the result and keep it private.

A short walkthrough, one musical exercise or a few cues for a jam can be a whole lesson. You can also start with an idea or just your music. If your assistant needs directions, point it to [the lesson workflow](../skills/tater-lesson/SKILL.md) and this guide.

## If you record a video

1. **Talk as you play.** Video lessons need narration. You can record a voiceover afterward. Name the track or page, the controls you touch and any important values. A script is optional.
2. **Explain what you’re listening for.** “I moved the kick one step earlier so it leads into the bass” tells the assistant what to help someone hear. Let the music play for a few bars. Keep your voice audible above it.
3. **Keep the display and controls visible.** A steady shot makes it easier to check a knob label or see which key you used.

When I made lessons from videos, I shot the footage in **4K at 30 fps** and used **Astra 6.3** with **Extra High** reasoning.

No YouTube upload is needed. If you already have captions of your narration, include an SRT, VTT or SBV file or a copied transcript with timestamps that match this cut of the video. Otherwise the assistant can use FFmpeg and whisper.cpp on your computer. It may need your permission to install tools or download a speech model. No transcription API key is needed.

| Ask the assistant | What happens |
| --- | --- |
| “Make a lesson from this take.” | **Standard**, the default, checks a frame at selected moments in the narration. |
| “Skip the frames.” | **Off** uses the narration, your music and the SLOOP controls. An untimed transcript works here too. |
| “Take a closer look at the effect change.” | **Detailed** checks up to three frames per selected cue. A close crop can help read the display. |

The tools process media locally. Your coding assistant may send the excerpts it reads to its model provider. Decide what you’re comfortable sharing before giving it access. You can give it a transcript and an export without a video.

## Give the assistant your music

1. Leave SLOOP 2.8.5 running normally. If you’re using TATER, choose **Just play**. Stop playback and connect by USB. You don’t need m-bootloader for a song export.
2. In the SLOOP editor choose **Song & sections → Export this song**. Keep the original `.sloopsong` private. It can contain other songs saved in A–D.
3. Say which music to use. **“Use the loop I’m hearing now”** includes the current edit, even if you never saved it to a section. **“Use section C”** takes that saved version. **“Use the arrangement”** follows the saved order and leaves out the working edit.

One export is usually enough. A second can help if you want to teach an earlier pattern or sound that you changed during the performance. The file can’t tell us how you moved a knob live or supply the audio in a personal sample slot.

## Review the result

Ask to see the lesson screens and hear a preview. Does the bass come in where you expected? Is there room to play? Tell the assistant about any change in ordinary words, such as “Leave my drums in and let me make the bassline.” It can reuse the transcript, pictures and notes for another pass.

When you’re ready, [send your private pack](CREATE-A-LESSON.md#play-it-on-the-fm-1) with compatible TATER firmware running normally. Sending replaces the installed lessons and resets their position. **Choosing Load in the example also replaces your loop, sections A–D and their order.** Export first if you want them back. Try the exit and each musical path on your FM-1 before sharing.

## For the assistant

Work in a fresh ignored folder under `build/`. Keep the originals intact. Follow [local media processing](../skills/tater-lesson/references/media.md) for preparation, cue selection, cropping, caching and reporting. Use supplied captions first. For English narration start with a local `base.en` model when available. A vocabulary prompt can help with names like SLOOP or FM-1, but can also bias transcription.

Keep short notes linking each important cue to what the creator said, what the export contains and what you verified in the [SLOOP controls](WORDS.md) or a frame. A final pattern gives you the notes. It doesn’t establish which gestures made them. If an uncertainty changes what you’ll teach, ask the creator. Never turn a guess about an earlier state into a required step.

### Inspect and select

Run from the repository root. For a complete example, use [Try your own loop](CREATE-A-LESSON.md#try-your-own-loop) to set `SONG`, extract the selected backing and save the five-step lesson. The inspector reads files offline. Start with a summary and request individual tracks only when useful.

```sh
python3 -B port/inspect_song.py "$SONG"
python3 -B port/inspect_song.py "$SONG" --source loop --track 1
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

Start with [the five-step example](CREATE-A-LESSON.md#try-your-own-loop). Use its pack and verification commands. For a single loop or section, `song BACKING section A` opens the copy in A. For an arrangement choose the intended starting letter. Track aliases are positional. Bass, lead, chords and drums refer to tracks 1–4, whatever sounds are on them.

For a longer lesson, let the learner hear the groove before choosing a path. A **Build** path can clear just the part they’ll recreate using supported [setups](WORDS.md). A **Jam** path can keep the backing and leave space to improvise. Put the warning and a **Keep song** exit before the first destructive setup on every path. Use `Do` for guidance and a supported `Until` for a result. A note-start check can accept the wrong pitch. Offer a listening cue when the player can’t verify what matters.

Pass all numbered files in order for a course. An optional [credits file](CREATE-A-LESSON.md#add-a-credits-page) beside the output, such as `groove.credits.json`, supplies approved names and links. A source pack has one backing. Build separate packs for distinct songs, then [assemble a collection](CREATE-A-LESSON.md#combine-lessons-from-several-creators). Run `--verify` again with `--lesson` and the new one-based position for each imported song. This checks the decoded projects and order. Check creator, course and lesson order separately in the browser.

### Review in an emulator

Use Python 3 with Pillow, `fm1-live` 0.4.0 and a matching [packaged firmware build](../docs/BUILDING-TATER.md#check-this-fit). The harness imports `firmware/tools/fm1pkg_make.py`. In a Git checkout, run `git submodule update --init firmware` if that file is missing. Set `EMU` to the executable and `FW` to the verified `.fwsc`. Use fresh output directories. These commands use disposable virtual flash and the five-step example above. No FM-1 needs to be connected.

```sh
python3 -B port/experiments/course_walk.py "$EMU" "$FW" build/groove/groove.tater build/review/load \
  --sources build/groove --preview --check-sections --wrong '1:4:tap box 3'
python3 -B port/experiments/course_walk.py "$EMU" "$FW" build/groove/groove.tater build/review/keep \
  --sources build/groove --preview --answer '1:1:left'
```

- **Load** starts playback. Tapping [3] at step 4 must leave the learner on that step until they stop playback with [PLAY]. `--check-sections` compares the final saved sections and order with the pack. It doesn’t check the working mix.
- **Keep song** takes the left answer at step 1, skips the load and goes to step 5. Omit `--check-sections` for this route. Compare the starting and final song in disposable flash when verifying preservation.
- **Review** the successful run under `build/review/load/lesson-01/run-1/` or the later retry. Check the step PNGs, `panel.tsv`, `preview.wav` and `review.json`. Look for hidden controls, clipped text, accidental advances and stuck waits. Check the other route under `keep/`.

For your own lesson, adapt the step numbers, answers, wrong inputs and expected musical state. Keep only the corresponding numbered `01-*.md`, `02-*.md` and subsequent sources in the source folder. The harness rebuilds the source pack with its credit cards. Test individual packs before combining them. Exercise hints and other branches separately. Scripted input can test a route through a jam, but a musician needs to judge how it feels.

For a lesson that starts an unaltered working loop with [PLAY], compare a stretch before any learner edits or other input. The command below independently loads the input loop via the virtual editor. It needs a preview with three uninterrupted seconds of music and audible sound near the start.

```sh
python3 -B port/experiments/compare_loop.py "$EMU" "$FW" "$SONG" \
  build/review/load/lesson-01/run-1 build/comparison --seconds 3
```

Review `direct.wav` and the preview as well as onset, level difference and waveform correlation. Different initial phases or effects can change samples. No correlation threshold proves musical equivalence. For deliberate differences such as an empty lead track, compare the expected setup and listen to the changed part independently. A saved-section check does not verify the working mix.

## Prepare to share

Keep a private, editable copy outside the temporary build tree. Prepare a separate folder containing only the files the creator wants to distribute.

- Numbered lesson sources, the selected backing and a verified `.tater` pack.
- A title, a short description, approved credits and any music or sound attribution. YouTube channel and original video links are optional.
- The firmware version, pack digest, tests performed and remaining limitations. Distinguish file checks, emulator results and what someone actually tried on an FM-1.

Keep footage, full exports, backups, transcripts, extracted frames and review logs private. Get approval before a transfer and separately before publishing. Follow the [installation precautions and catalog instructions](INSTALL-PAGE.md).

For the assistant’s private review record, count questions and revisions. Use the media tool’s `report` for local processing time and recorded frame views. Add human time and model tokens only when measured. Keep packing and emulator time separate.
