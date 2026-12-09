# Make your first FM-1 lesson

A TATER lesson is a Markdown file. You write what the learner sees, which controls light up and what lets them move on. A course can contain just one lesson. For this example you need Python 3 and a copy of this repository. To play it on an instrument, you also need TATER for SLOOP 2.8.5 installed on the FM-1. [Download the source](https://github.com/davydegravy/tater-sloop2/archive/refs/heads/main.zip) · [Installer instructions](INSTALL-PAGE.md)

## Edit a short lesson

Open a terminal in the repository folder and copy the five-step example. The commands below use a macOS or Linux shell.

```sh
mkdir -p my-course
cp port/fixtures/01-control-check.md my-course/01-my-lesson.md
```

Open the copy in a text editor. Change its first line to `# Lesson 1: Play the first key`. Give step 1 a short welcome and keep its **Go** choice. Use these two steps in place of steps 2 through 5.

```markdown
2. **Strip:** Play the first white key: [1].
   - **Do:** tap box 1
3. **Card:** _Cheat sheet / Key [1] is the first / white key on the left.
   - **OCT+:** Done
```

The strip sits over the instrument screen. The `Do` line makes the first white key blink and advances the lesson when the learner taps it. Square brackets draw the printed control name or key number inside an outline. [Lesson format](../docs/LESSONS.md) · [Actions this firmware understands](WORDS.md) · [The 30 shipped lessons](../lessons/)

## Build the course file

```sh
python3 port/pack_course.py my-course/first-key.tater my-course/01-my-lesson.md
```

The packer checks the instructions, lays out the screens and reports **3 steps** when it writes `first-key.tater`. To include more lessons in the same file, number their headings consecutively from 1 and pass the Markdown files to the same command in that order.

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

The FM-1 shows these pages after your authored steps, including any cheat sheet. The learner presses **[OCT+]** to read each page and continue to the usual lesson-complete screen. Video cards include a short YouTube address that works away from the computer. Published course credits on the installer have clickable links and keep the original introduction and video titles when their lettering is unavailable on the FM-1.

## Play it on the FM-1

Connect by USB and start TATER normally. Use the command below to install a personal course. It replaces the installed lessons and resets their saved position. The web installer sends packs from its lesson catalog. To restore a published course later, select it on the installer and choose **Send lessons to my FM-1**.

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

To share it, send the lesson link, title and your preferred author credit through **Share your lesson** on the installer page.
