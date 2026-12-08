# “Hello” on TATER for SLOOP 2.8.5

The first of Teachie Beachie's thirty lessons runs from start to finish on the simulated FM-1. One run boots with USB disconnected. In the other, the computer presents each of the 23 steps and uses the instrument's replies to decide when to advance. All tests used disposable emulator flash. The [lesson](../lessons/01-hello.md) changes “5 tracks” to “4 tracks” on the two screens that mention the track count.

[See the lesson screens](evidence/hello/steps.png) · [Hear four bars of HOUSE ONE](evidence/hello/house-one-section-c.flac) · [Course and firmware build](https://github.com/davydegravy/tater-sloop2/actions/runs/47989175175)

| What the learner sees or hears | What was verified |
| --- | --- |
| HOUSE ONE opens at section C with the lead selected. | The four adapted sections contain the original bass, lead, chord and drum parts. The tempo is 122 BPM. A–D, the working loop and the order survived reboot. [Song and capture](evidence/hello/song.md) |
| A lower strip asks the learner to press [PLAY] and listen for four bars. | The local player was still waiting at MIDI clock pulse 383 and had advanced by pulse 387, bracketing the four-bar boundary at 384. In the computer-led test the transport stopped for more than nine seconds. Elapsed musical time held still until playback resumed. The step advanced at 16 played beats. [Computer-led trace](evidence/hello/host.md) |
| The instrument plays three notes, five notes, then the 24-note fast phrase twice. | Real note-on and note-off messages followed the authored pitch order and timing. A correct key pressed during the demonstration did not answer the echo. The learner's key on the **Faster** card stayed silent. [Local run and restart checks](evidence/hello/README.md) · [Note trace](evidence/hello/melody-notes.tsv) |
| Held control names invert and SLOOP keeps drawing behind the strips. | The 19 unedited scenes matched the original Teachie Beachie screenshots across 996,000 pixels. The other two matched independently rendered four-track versions. [Screen comparison](evidence/hello/presentation.md) |
| A computer-led lesson saves the learner's song first. | A stock-editor-compatible backup captured a distinct working loop, four distinct sections and the arranger. Restoring it after the lesson and rebooting recovered the original bytes. The disconnected lesson leaves HOUSE ONE installed. [Backup and recovery](evidence/hello/host.md) |

## Build and room

Firmware source `cc556ac` occupies **576,800 of 581,564 application bytes**, leaving **4,764 free**. Ordinary RAM has 25,028 bytes free. All stock features remain enabled. The largest saving came from compressing SLOOP's font, panel icons and boot picture and expanding them once before the first screen. The expanded bytes, stock boot screen and USB rescue screen matched the earlier build. [Room measurements](ROOM.md) · [Artwork comparison](evidence/stock-art/README.md)

The separate course file is 21,214 bytes, including both font sizes, the 3,562-byte song and the 1,024-byte progress area. Rebuild it from this branch with the command below. The final Actions artifact also includes the original five-step course and the font license. The old course remains playable in both modes. [Compatibility and storage results](evidence/hello/legacy.md)

```sh
mkdir -p build
python3 port/pack_lesson.py build/hello.tater lessons/01-hello.md
```

The next first-test milestone is the piano-roll NOTE dial in lesson 8. Its frame must follow the displayed step when the learner overshoots and returns, and the card must wait until a note is actually written. Physical screen, sound and power-cycle checks follow that emulator demonstration. [First-test order](../docs/first-test/SLOOP-2.8.5.md)
