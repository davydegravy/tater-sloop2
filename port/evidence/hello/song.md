# HOUSE ONE, section C

[house-one-section-c.flac](house-one-section-c.flac) is the four-bar loop heard during “Hello.” The simulated FM-1 plays MONO BASS, FM PLUCK, M1 PIANO and the HOUSE drum kit at the authored levels of 100, 92, 78 and 31. The recording is the stereo output of the standalone lesson on [firmware build 47989175175](https://github.com/davydegravy/tater-sloop2/actions/runs/47989175175), with fm1-live 0.4.0.

Two runs started from separate copies of the same virtual flash and followed the same panel inputs. Only one pressed [PLAY]. Their first differing audio frame, 486,688, marks the beginning of playback. Both runs had advanced through the welcome and key exercises before that point. The playing FM-1's saved working loop matched section C byte for byte. Its tempo was 122 BPM and the lead was selected.

The clip contains 347,016 stereo frames at 44,100 Hz, the nearest whole frame to sixteen beats at 122 BPM. That is 7.868844 seconds. Both channels carry distinct audio, with a peak magnitude of 8,997 out of 32,768 in each channel. The left and right RMS levels were 2,331 and 2,305 sample units, respectively. Decoding the lossless FLAC reproduced the trimmed 16-bit PCM byte for byte. The samples retain the emulator's gain and dynamics.

| File or data | SHA-256 |
| --- | --- |
| FLAC | `ada128df9f3a61e0eaf27a98d3082868da191c46983f05909df1345809467348` |
| Decoded interleaved stereo PCM, signed 16-bit little endian | `889bedc96e906f1a98e3c03fbebb73eef847ac130853ff6bc965c4a65e292b97` |

Run from the fit repository with the firmware and pack from the linked build, fresh work directories, and the `flac` command available.

```sh
python3 -B port/experiments/hello_emulator.py "$FM1_LIVE" "$FWSC" "$HELLO_PACK" \
  build/song-proof/seed build/song-proof/evidence --seed-only
python3 -B port/experiments/hello_song_audio.py "$FM1_LIVE" "$FWSC" \
  build/song-proof/seed/installed.bin build/song-proof/section-c.flac build/song-proof/capture
```
