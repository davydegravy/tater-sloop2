# Hello on the 240 × 240 LCD

“Hello” has 23 authored steps. The original capture sequence shows 21 of them. Step 1 prepares HOUSE ONE. Step 21 plays the fast phrase while keeping the preceding **Faster / Faster / FASTER** card on the LCD. The [fitted lesson](../../../lessons/01-hello.md) changes the track count on step 9 and step 11 to four. SLOOP 2.8.5 also has the 153 sounds and 37 kits named in the original lesson. [Fitted screen sequence](steps.png) · [SLOOP 2.8.5 sound list](https://github.com/isod89/sloop-fm1/blob/v2.8.5/README.md)

The screen comparison uses the 21 captures from Teachie Beachie at commit `4161ce1`. It compares all 240 × 240 pixels on full cards and the bottom 240 × 35 pixels on strips. SLOOP 2 draws the 205 rows above each strip. The 19 unchanged scenes match the original across all 996,000 compared pixels, including framed keys, the black-key glyph, title underlines, paragraph gaps and Google Sans edge shades. On the other two scenes the edits fall inside the line containing the track count. Both complete corrected images match the host-rendered reference. The **Faster** card stays identical through step 21. [Original screenshots](https://github.com/davydegravy/teachie-beachie-fm1/blob/4161ce1/tutorial/lessons/screens/01-hello.png)

With LCD timing enabled and USB disconnected, holding [OCT+] on step 3 filled both framed mentions of the button. All 57,600 pixels matched the native rendering of the held state. The answer label at the foot of the card kept its outline. The host check also exercises the white-key, black-key and [PLAY] frames. [Held button on the LCD](held-oct-plus.png)

The emulator package was built from `cc556ac`, and the packed lesson with its font, song, 23 step records and progress area is 21,214 bytes. Its compiled visual instructions occupy 1,414 bytes. [Actions run 47989175175](https://github.com/davydegravy/tater-sloop2/actions/runs/47989175175)

During the four-bar wait, the timed-LCD captures at 14,500 and 14,900 ms show SLOOP advancing from beat 2.3 to 2.4 at 122 BPM above the same bottom strip. The lesson's 35 rows match each other at every pixel. [Two moments during playback](strip-playback.png)

## Reproduce the comparison

From the fitted repository, set `reference` to the original PNG at `tutorial/lessons/screens/01-hello.png` in Teachie Beachie. Its SHA-256 is `3ff6e069d0efe07200d1195cf640bc4ccfb870f1e939d933c4042a35a7600802`. The first command compiles the target renderer and SLOOP canvas on the host with undefined-behavior checks. The second uses the LCD screenshots produced by the local [emulator run](../../experiments/hello_emulator.py) and captures the held-button check from a fresh copy of its seeded flash. Both commands use the same source PNG.

```sh
python3 -B port/experiments/hello_scene_check.py "$reference"
python3 -B port/experiments/hello_scene_check.py "$reference" \
  --screens "$proof/local" --strip-pair "$proof/strip-playback.png" \
  --capture-held "$live" "$proof/artifact/tater-sloop-2.8.5.fwsc" \
                 "$proof/seed/installed.bin" "$proof/held-oct-plus.png"
```
