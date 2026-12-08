# HOUSE ONE’s SLOOP 2.8.5 sounds

[house-one-voices.fun6](house-one-voices.fun6) is an empty, native 3,816-byte project captured from a fresh, unmodified SLOOP 2.8.5 emulator. Its MONO BASS, FM PLUCK and M1 PIANO parameters and HOUSE drum kit come from stock factory presets. No user project was used. The capture script selects each preset through SLOOP’s normal editor messages, selects the lead, reads backup object 0 and checks the returned length and CRC. The project SHA-256 is `a04d294e3b9664b755722d40314508550b96f9f23437a55abf4e0277133695af`. [SLOOP license and attribution](../../firmware/LICENSING.md)

[house-one.json](../../songs/house-one.json) carries the notes and levels of Teachie Beachie’s original song. SLOOP 2.8.5 has three synth tracks and one drum track, so the four-track score omits the pad. It retains all the original bass, lead, chord and drum notes in A–D. [Teachie Beachie song at the reference revision](https://github.com/davydegravy/teachie-beachie-fm1/blob/4161ce1/tutorial/songs/house-one.json)

The packer uses the tagged SLOOP editor’s MIDI import rules. Starts and ends are rounded to sixteenth notes. Chords share one step, sustained notes continue with ties until the next attack, and each drum lane has its own velocity level. A sixteenth-note pickup within a longer bass note starts on its authored step. The score sets the project to 122 BPM and carries the A B C C D C order. The four native section images total 15,264 bytes. A stock 36-byte song order and the byte differences between successive sections fit into 3,562 bytes in the course. Each decoded section retains its own stock checksum.

Run these from the fit repository. The first command regenerates the disposable stock capture when needed. The second rebuilds the song asset directly from the checked-in files and also writes a SLOOP editor song for inspection.

```sh
python3 -B port/assets/capture_house_voices.py "$FM1_LIVE" "$STOCK_FWSC" build/new-voice-capture build/house-one-voices.fun6
python3 -B port/house_one.py build/house-one.t2song --editor-song build/house-one.sloopsong
```
