# Make your first FM-1 lesson

A TATER lesson is a Markdown file. You write what the learner sees, which controls light up and what lets them move on. A course can contain just one lesson. For this example you need Python 3 and a copy of this repository. To play it on an instrument, you also need TATER for SLOOP 2.8.5 installed on the FM-1. [Download the source](https://github.com/davydegravy/tater-sloop2/archive/refs/heads/main.zip) · [Install TATER for SLOOP 2.8.5](https://davydegravy.github.io/tater-sloop2/webapp/installer/)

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

## Play it on the FM-1

Connect by USB and start TATER normally. Use the command below to install a personal course. It replaces the installed lessons and resets their saved position. The web installer sends packs from its lesson catalog. To restore a published course later, select it on the installer and choose **Check FM-1 and send lessons**.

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

To share it, send the lesson link, title and your preferred author credit through the installer’s [lesson submission link](https://davydegravy.github.io/tater-sloop2/webapp/installer/#create-lessons).
