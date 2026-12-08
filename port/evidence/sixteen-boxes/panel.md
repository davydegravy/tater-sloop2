# Sixteen boxes on the native panel

fm1-live 0.4.0 ran the same panel sequence on released SLOOP 2.8.5 and the TATER title-screen build. Each run used disposable emulator flash. The fitted player entered **Just play**. The stock editor muted tracks 1–3, set 120 BPM and enabled MIDI clock out. The test used the factory 808 kit and a one-bar loop. [Acceptance test](../../experiments/sixteen_boxes_emulator.py)

| What the learner does | What both firmware images did |
| --- | --- |
| From TRACKS, turn ALGORITHM right three clicks. | The editor reported selected track 1 at rest, then 2, 3 and 4 on successive detents. Drums are track 4. |
| Tap the lowest white key, F3. | MIDI channel 10 sent note 36, velocity 100, with a matching note-off. The emulator audio peak was 7,563. A parallel run that skipped the tap measured zero. |
| Tap SEQ, then tap the lowest white key. | The screen highlighted GRID and showed KICK. The top row changed from empty to a hit in box 1. From a fresh boot with the earlier audition omitted, the half-second audio window containing the grid edit peaked at zero. |
| Press PLAY and let the first kick repeat for two bars. | The instrument emitted MIDI Start, traversed the 16 positions twice, and sent 192 MIDI clocks in four seconds. |
| Tap the second black key, then white key 5. | The instrument displayed SOUND SNARE. The editor read only the snare bit on box 5. Tapping 5 again cleared that snare. |
| Tap the first black key, then white keys 5, 9 and 13. | The KICK bit appeared on each box. Repeating key 9 removed its kick, and a further tap restored it. Two taps on key 7 added and removed another kick. |
| Let the four kicks play, then press PLAY to stop. | Two LCD captures showed the play light advance from column 10 to column 11. Playback peaked at 7,626. MIDI Stop and the stopped transport flag agreed. The final screen showed four kicks, also confirmed by reading all 16 boxes. The output peaked at 1 in a half-second window starting two seconds after Stop. |

[Wrong-lane screen](snare-selected.png) · [Final four kicks](four-kicks.png)

The test writes the raw panel images and timestamped editor/MIDI logs into a new output directory. Run it from the fit checkout with local paths to fm1-live and each firmware package.

```sh
python3 -B port/experiments/sixteen_boxes_emulator.py \
  "$FM1_LIVE" "$STOCK_FWSC" "$TATER_FWSC" build/sixteen-boxes-panel
```

| Firmware | SHA-256 |
| --- | --- |
| Stock SLOOP 2.8.5 | `b0446effb840740a3aa5c386ce004e79334e4f833d48d82a9eb5edbfde92ae67` |
| TATER title-screen build | `212769ce133264bd915069da302a2f17437eb96db5521e75265f26ca8ab9d5bb` |
