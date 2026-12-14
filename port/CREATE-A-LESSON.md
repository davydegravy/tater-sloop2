# Make your first FM-1 lesson

You can make a tutorial, a walkthrough, a musical exercise or a jam for someone to play along with. A single lesson is enough. You can also group several into a course.

## Start with a performance

Open this repository in Codex or Claude Code. Give it your narrated video and the `.sloopsong` you exported from SLOOP. Try asking in your own words.

> Make a lesson from this video and my working loop. Play the finished groove first. Let someone build the beat or skip ahead and jam with it. Keep my sounds. Test both paths and let me hear a preview before we install anything.

[Make a lesson with a coding assistant](AUTHORING.md) covers recording, exporting, captions, local transcription and reviewing your lesson. You can also start with just an idea or an export. No YouTube upload is required.

## Write the steps yourself

Each lesson is an editable Markdown file. You decide what the learner sees, which controls light up and what lets them move on. Try the one-key lesson below or go straight to [an example that plays your music](#use-music-in-a-lesson).

You need Python 3 and a copy of this repository with the tools used below. To play the result on an instrument, you also need a compatible build of TATER for SLOOP 2.8.5. [Installer instructions](INSTALL-PAGE.md)

## Edit a short lesson

From the repository root, create a folder with `mkdir -p my-course`. Save the complete example below as `my-course/01-my-lesson.md`. The commands here use a macOS or Linux shell.

```markdown
# Lesson 1: Play the first key

## Steps

1. **Card:** Play the first white key.
   - **OCT+:** Go
2. **Strip:** Play the first white key: [1].
   - **Do:** tap box 1
3. **Card:** _Cheat sheet / Key [1] is the first / white key on the left.
   - **OCT+:** Done
```

The strip sits over the instrument screen. The `Do` line makes the first white key blink and advances the lesson when the learner taps it. Square brackets draw the printed control name or key number inside an outline. [Lesson format](../docs/LESSONS.md) · [Actions this firmware understands](WORDS.md) · [One example course](../lessons/)

## Build the course file

```sh
python3 port/pack_course.py my-course/first-key.tater my-course/01-my-lesson.md
```

The packer checks the instructions, lays out the screens and reports **3 steps** when it writes `first-key.tater`. To include more lessons in the same file, number their headings consecutively from 1 and pass the Markdown files to the same command in that order.

With no source arguments the packer builds the included 30-lesson course. You can leave those files untouched. The format accepts 1–63 numbered lessons with printable ASCII titles, subject to the space available. Each lesson can have up to 127 steps including generated credit pages. All lessons, screen layouts, fonts, the song resource and reserved progress space must fit the 81,408-byte slot payload. The packer reports the total.

## Use music in a lesson

A lesson can give someone a band to play with. For example, a setup can load a section, mute a part and let the learner supply it on the FM-1. A walkthrough can instead leave the current song alone and ask someone to play their own pattern. For a vibe session, give a short musical cue, leave room to explore, then offer a deliberate way to continue.

In [Hello](../lessons/01-hello.md), find `song HOUSE ONE section C` to see a working setup. The [SLOOP vocabulary](WORDS.md) describes track, playback and musical checks. By default the packer embeds the [four-track score](../songs/house-one.json) using the [SLOOP resource encoder](house_one.py), even in the one-key example. **Sending the pack stores the resource. Running a song setup loads it into SLOOP.** A setup can replace the working loop, saved sections A–D and their order. Tell learners before that happens and give them a chance to export their music in the SLOOP editor under **Song & sections → Export this song**.

### Try your own loop

[Export your song](AUTHORING.md#give-the-assistant-your-music) and keep the original private. Run the commands below from the repository root in a macOS or Linux shell. Set `SONG` to your export’s path. Use a fresh folder under the ignored `build/` directory. Extraction won’t overwrite an existing file. If you want to try the example without an FM-1, [make a sample export](../docs/BUILDING-TATER.md#try-the-music-importer) first.

```sh
SONG="/path/to/your/export.sloopsong"
mkdir -p build/groove
python3 -B port/inspect_song.py "$SONG"
python3 -B port/inspect_song.py "$SONG" --source loop --extract build/groove/backing.sloopsong
```

Save this as `build/groove/01-groove.md`. Change the listening cue to something in your loop. **Keep song** skips the setup entirely. **Load** replaces the learner’s working loop, saved sections A–D and song order. Leaving the lesson won’t bring the old song back.

```markdown
# Lesson 1: Hear the groove

## Steps

1. **Card:** _Hear the groove / Load replaces your / loop, sections A-D / and their order. // Export first to keep / your music.
   - **OCT-:** Keep song → go to 5
   - **OCT+:** Load
2. **Setup:** song BACKING section A
3. **Strip:** Press [PLAY]. / Listen for the bass.
   - **Do:** press PLAY
   - **Until:** playing
   - **Wait:** 2 bars
4. **Strip:** Tap [PLAY] to stop.
   - **Do:** press PLAY
   - **Until:** stopped
5. **Card:** [PLAY] starts and / stops the loop.
   - **OCT+:** Done
```

Pack just this lesson and check the music in the result against the original export.

```sh
python3 -B port/pack_course.py --song build/groove/backing.sloopsong build/groove/groove.tater build/groove/01-groove.md
python3 -B port/inspect_song.py "$SONG" --source loop --verify build/groove/groove.tater
```

The selection copies your working loop into A–D and makes a single four-bar A entry. The example waits for two bars of playback before asking the learner to stop. It checks that playback starts and stops. It can’t tell whether a listener picked out the bass.

If you only need a pack, you can skip extraction and replace `--song build/groove/backing.sloopsong` with `--song "$SONG" --song-source loop`. [Choose the source](AUTHORING.md#inspect-and-select) explicitly if you want a saved section or the arrangement. A complete saved song with a matching working loop can otherwise include all four sections. The importer checks native SLOOP 2.8.5 projects and checksums. Audio, video and MIDI files cannot be used directly as scores.

[Review both choices in the emulator](AUTHORING.md#review-in-an-emulator) or follow [the transfer instructions](#play-it-on-the-fm-1) with `build/groove/groove.tater`. Keep a separate copy of your editable lesson and selected music before cleaning the build folder.

You can also supply a JSON score following [this example](../songs/house-one.json). The JSON encoder uses its four track roles and voice template. Change the notes, tempo, sections and order within those limits. `BACKING` requires `--song`. Older `HOUSE ONE` instructions also use the supplied score. Review lesson wording if you change that music. Credit the people who made the music and sounds and check permission to share them.

## Combine lessons from several creators

Build each lesson or course as usual, starting at lesson 1. Each source pack can use its own song. For different songs within a collection, pack those lessons separately. Give each pack a short title and an optional public author name. Use [credits](#add-a-credits-page) for per-lesson bylines, introductions and video links. Keep each `.credits.json` beside the corresponding pack.

The [installer](INSTALL-PAGE.md#choose-lessons) combines published lessons. To assemble a collection locally, save an array like this as `my-course/collection.json`. Paths are relative to that file.

```json
[
  {"id":"first-key", "title":"First key", "author":"Alex", "pack":"first-key.tater"},
  {"id":"groove", "title":"Groove", "author":"Sam", "pack":"../build/groove/groove.tater"}
]
```

```sh
python3 -B port/collection.py my-course/collection.json build/mix.tater
python3 -B port/inspect_song.py "$SONG" --source loop --verify build/mix.tater --lesson 2
```

Use Node.js 18 or newer. This example uses both packs above. The last command checks that lesson 2 in the combined pack still carries the selected working loop. The builder keeps lesson order, renumbers the lessons and stores identical music once. The 63-lesson limit, 65,535-byte limit on the directory and lesson records, and 81,408-byte slot all apply. Large courses or songs can fill the slot first. Choose fewer lessons if necessary. Check assumptions about earlier lessons or song state. Text that mentions original lesson numbers stays unchanged.

Use `build/mix.tater` instead of `my-course/first-key.tater` in the send command below. Collections require firmware with collection support. Keep the originals so you can send them again. Each transfer replaces the installed pack and its progress.

## Add a credits page

Credits are optional. Use them to introduce yourself, credit a collaborator or point learners to a YouTube video. Start with the [example credits file](fixtures/credits/example.credits.json). Replace the example artist and video ID with your own before sharing it.

```sh
cp port/fixtures/credits/example.credits.json my-course/first-key.credits.json
python3 port/pack_course.py my-course/first-key.tater my-course/01-my-lesson.md
```

The packer reads the same-named `.credits.json` beside the output. To use a file from another folder, pass `--credits PATH` before the output path. The packer copies the validated file beside the pack. Share **both files** with the catalog editor. The FM-1 only needs the `.tater` file. To build without credits again, remove or rename the accompanying JSON file before packing.

Add one entry to the `credits` array for each contributor. Only `name` is required.

| Field | What the learner sees |
| --- | --- |
| `name` | The name you choose to share. For a name outside the FM-1 font, also supply a short `device_name` using printable ASCII. The installer keeps the original spelling. |
| `about` | A short introduction in your own words. |
| `lessons` | A list such as `[1, 3]` gives those lessons their own credits. Omit this field for a course-wide credit, shown once at the end of the last lesson. |
| `channel` | An optional YouTube channel link, such as `https://www.youtube.com/@your-handle`. |
| `videos` | An optional list of objects, each with a `title` and a direct YouTube video `url`. |

The FM-1 shows these pages after your authored steps, including any cheat sheet. The learner presses **[OCT+]** to read each page and continue to the usual lesson-complete screen. Video cards show a short YouTube address a learner can type on another device. The FM-1 does not play videos. Published course credits on the installer have clickable links and keep the original introduction and video titles when their lettering is unavailable on the FM-1.

## Play it on the FM-1

With the matching TATER firmware already installed, connect by USB and start TATER normally. Leave m-bootloader for firmware installation. Export any song you want to keep before trying lessons that change musical state. Use the command below to install a personal course. It replaces the installed lessons and resets their saved position. The web installer sends packs from its lesson catalog. To restore a published course later, select it on the installer and choose **Send lessons to my FM-1**.

Set up the MIDI sender once, then print the port names your computer sees.

```sh
python3 -m venv my-course/.venv
my-course/.venv/bin/python -m pip install mido python-rtmidi
my-course/.venv/bin/python -c "import mido; print('Inputs', mido.get_input_names()); print('Outputs', mido.get_output_names())"
```

Replace the two quoted names below with the exact FM-1 input and output from those lists. Running this command sends the course.

```sh
my-course/.venv/bin/python port/tater_midi.py send my-course/first-key.tater \
  --input 'your FM-1 input' --output 'your FM-1 output'
```

After the sender reports success, unplug USB, choose **Start lesson**, then choose **Begin** on both the overview and the lesson title. Choose **Go**, tap the first white key and check that the cheat sheet appears. To try another edit, pack the Markdown file again and resend it.

## Optional computer-led playback

For a connected playthrough, send the pack first and leave TATER running normally. Use the same input and output names as above. The host checks the mounted pack, saves the current song to the backup directory and leads the selected lesson over USB. Keep a separate export for unplugged play.

```sh
my-course/.venv/bin/python port/tater_midi.py lead my-course/first-key.tater \
  --lesson 1 --input 'your FM-1 input' --output 'your FM-1 output' \
  --backup-dir my-course/backups
```

## Test and share

For this example, first tap another key and confirm that the strip stays up. Tap [1], read the cheat sheet and finish. Try Replay, then Just play. For work that uses a strip, turn the knob or play while the strip is visible, and check that the SLOOP value or drum name you need stays readable. Test any help, song setup or save choice in a disposable song. Power-cycle after selecting a lesson and check that the choice survives. Distinguish checks on an emulator from checks on a physical FM-1.

For a video-based lesson, follow the [private review and sharing checklist](AUTHORING.md#prepare-to-share). A link to the finished video is optional. Keep your raw footage and full export out of the submission.

To share, use **Share your lesson** on the installer. Send the editable source or its link, the compatible pack, title, description, music attribution and any credits sidecar. A maintainer can then [list the lesson or course](INSTALL-PAGE.md#list-a-contributed-lesson-or-course). Submitting the link does not publish it automatically.
