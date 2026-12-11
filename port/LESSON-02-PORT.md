# Sixteen boxes on SLOOP 2.8.5

The [current lesson](../lessons/02-sixteen-boxes.md) teaches the drum grid using SLOOP’s fourth track. The [course inventory](COURSE-PORT.md) links the original lesson and identifies the changes made for this firmware. The [early porting worksheet](https://github.com/davydegravy/tater-sloop2/blob/106e81643e61b80a7e05af8423a963b4fc983fd4/port/LESSON-02-PORT.md) records an earlier draft and prototype limitations.

## What was verified

The stock and fitted emulator runs distinguished auditioning a kick on TRACKS from writing it in the grid. The [panel capture](evidence/sixteen-boxes/panel.md) shows what happened when the learner changed lanes. In the later full-course test, a snare in box 1 left the kick prompt waiting. Choosing KICK and writing the hit advanced it. See the [wrong-drum readback](evidence/early-lessons/wrong-drum.tsv) and [course results](COURSE-RESULTS.md).

## Stock emulator music check

On 2026-12-08, fm1-live 0.4.0 started with fresh virtual flash and the published SLOOP 2.8.5 firmware (SHA-256 `b0446effb840740a3aa5c386ce004e79334e4f833d48d82a9eb5edbfde92ae67`). The stock editor loaded the four HOUSE ONE sections and song order, then a one-bar working copy of C with bass selected. All four tracks had 16 steps at 122 BPM. Bass, lead and chords contained 5, 4 and 5 note starts and were muted. The drum track was empty. [Reproducible probe](experiments/sixteen_boxes_song.py) · [Reference Hello capture](evidence/hello/song.md)

The probe added KICK in boxes 1, 5, 9 and 13 plus free-play box 7. With the sequencer running, it unmuted the three synths using GLO and their white keys. The editor reported running transport and the transition from three muted tracks to none. All five kicks survived the band entrance and a stop. Saved sections A–D and song order matched the original four-section arrangement byte for byte.

| Stereo capture | RMS, signed 16-bit PCM units |
| --- | ---: |
| Empty drums, three synths muted | 0.00 |
| Kicks before the band | 929.46 |
| Kicks alone over the later comparison interval | 938.30 |
| Kicks and the three synths over that same interval | 2,340.48 |

The kick-only and band recordings matched sample for sample in the three-second window preceding the entrance. This exercises the stock musical behavior through the editor and panel. This stock probe did not run the lesson player. The [fitted course results](COURSE-RESULTS.md) document the later integrated test.

From the fit checkout, give the probe the emulator, published firmware and a fresh output directory. It generates its own HOUSE ONE flash through the stock editor.

```sh
python3 -B port/experiments/sixteen_boxes_song.py "$FM1_LIVE" "$STOCK_FWSC" \
  build/sixteen-boxes-song
```
