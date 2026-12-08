# Computer-led Hello and song recovery

[GitHub Actions build 47989175175](https://github.com/davydegravy/tater-sloop2/actions/runs/47989175175) produced firmware `cc556ac`. Its package SHA-256 is `d7136506f66f1fb635cf2f309e8a8126e6e8e21fdf8e383f3fdcc490e6d928f2`. The `hello.tater` course SHA-256 is `7732e8f4cf5d4c45b6c287e13f0c3833b562497586d686dfcef567159ac3631b`.

The public Python client completed all 23 steps against the responses of fm1-live 0.4.0. The computer selected each step with a presentation command. The instrument exposed actual panel events, elapsed playing time and playback state. Each presentation was followed by an independent state read. The timeline included passing and waiting cases, with 265 real request/reply exchanges including the backup. The headless emulator takes a timed script. A preliminary run read the event cursors; a second run exercised the actual event requests. The Python client then reproduced the exact request sequence against those recorded replies. [Host test](../../experiments/hello_host_emulator.py) · [Observed states and timings](host-observations.tsv)

The original song was already playing when the computer connected. The client saved the song to disk before setup stopped the transport and loaded HOUSE ONE. During the four-bar wait, another [PLAY] press stopped the transport. The clock remained at 957/256 beats at both 2.831 and 10.231 seconds after the prompt started. A later [PLAY] resumed the song. The client stayed on the prompt at 2,124/256 beats and advanced at 4,096/256 beats. It also rejected a right key pressed before the five-note demonstration finished and held across the end. That A4 went down at 1,742 ms and came up at 2,178 ms, across the 1,900 ms end of the demonstration. [Held-key event](held-echo.tsv) The stock MIDI output included A4 B4 C5 D5 E5 before the learner's extra held A4. The three-note demonstration and both 24-note fast runs produced matching MIDI Note On and Note Off sequences, and the silent key on step 20 produced none.

The bordered control card, the three-note melody card and the completion screen matched the unplugged player's 240 × 240 LCD pixel for pixel. [Step 3](host-step-3.png) · [Step 14](host-step-14.png) · [Completion](host-complete.png)

Before the first setup, the computer saved the current working loop, sections A–D and SONG order to a stock-editor-compatible `.sloopsong` file. All five projects in this test held different markers. A separate round trip replaced the song with another loop and order, leaving sections B and D empty. After restoring the backup and restarting the emulator, all five original projects and the order matched byte for byte. Corrupting the last section in the file stopped recovery before the first USB request. The lesson normally leaves HOUSE ONE available at the end. An explicit restore puts the learner's song back. [Recovery test](../../experiments/host_backup_emulator.py)

## Using the saved song

When leading a mounted course, the MIDI client prints the path of the backup before presenting step 1. It defaults to the untracked `backups/` directory in the fit. The stock SLOOP editor’s own song-file reader opened this backup and verified five projects and 36 arranger bytes. Use **Load song** to restore it. For the Python client, supply the saved file and the exact MIDI port names. Stop playback before restoring a song.

```sh
python3 port/tater_midi.py lead hello.tater --input "$MIDI_INPUT" --output "$MIDI_OUTPUT"
python3 port/tater_midi.py restore-song "$SAVED_SONG" --input "$MIDI_INPUT" --output "$MIDI_OUTPUT"
```

## Reproduction

Use a distinct-marker seed made on the exact fitted firmware, with the matching course installed. The local acceptance test creates it under its output directory. Supply a new output directory on each run. All three tests use disposable virtual flash.

```sh
python3 port/experiments/hello_emulator.py "$LIVE" "$FWSC" "$PACK" build/hello-seed build/hello-evidence --seed-only
python3 port/experiments/hello_host_emulator.py "$LIVE" "$FWSC" "$PACK" build/hello-seed/installed.bin build/hello-host build/hello-evidence --pictures
python3 port/experiments/host_backup_emulator.py "$LIVE" "$FWSC" build/hello-backup --seed build/hello-seed/installed.bin
```
