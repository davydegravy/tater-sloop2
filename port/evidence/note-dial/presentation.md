# The piano-roll NOTE strip

Lesson 8’s box-4 cue occupies the first 35 rows of the 240×240 LCD. All 8,400 pixels of its resting strip match the ninth screen in the original lesson’s contact sheet. The KNOB1 frame has 84 interior columns. As the dial moves, each filled column swaps the colors of the letters and background. The key 3 frame and the surrounding instruction keep their colors. [Original lesson artwork](https://github.com/davydegravy/teachie-beachie-fm1/blob/4161ce1/tutorial/lessons/screens/08-a-bass-line-in-boxes.png)

The numeric-only test also fits in 35 rows. Both prompts leave room for SLOOP’s NOTE digit at x=4, y=44. A stock drawing operation that crosses the strip boundary displays its original source row 35 at LCD row 35. The native LCD test checks both top and bottom strip boundaries with distinct source pixels in every row. [Clipping test](../../experiments/start_card_host.c)

The same renderer reproduced four original KNOB2 frames from Teachie Beachie’s separate two-knob exercise. All 55,680 pixels matched at empty, one-third, two-thirds and full. This includes the original darker edge antialiasing on the empty side once any column fills. [Original frame exercise](https://github.com/davydegravy/teachie-beachie-fm1/blob/30a368d/tutorial/upgrade/framecheck.py)

## Fitted emulator captures

Run `47991394371` at revision `3bd33b9` matched the entire teaching strip in 56 captured LCDs, or 470,400 pixels. The local walks supplied 40 images across both STEP ADVANCE settings. The hosted walks supplied 12, and the two-pitch chord checks supplied four. The comparison includes approaching, reaching, passing, and returning to NOTE 4, leaving the NOTES page, and approaching NOTE 2 from above. The key 3 lamp’s bright and dark phases produced identical teaching-strip pixels. [Local overview](overview.png) · [Hosted frames, STEP ADVANCE on](host-on-frames.png) · [Hosted frames, STEP ADVANCE off](host-off-frames.png)

With automatic advance on, a local step begins when the learner presses the key in box 1. Releasing the key moves NOTE to 2 and fills 28 of the 84 columns. A computer-led step sent after that release starts at 2 with an empty frame. At NOTE 3 those two starts yield 56 and 41 filled columns respectively. Both reach 84 at NOTE 4 and fill from the right when the dial passes it. Turning between C4 and E4 inside one box leaves the entire strip identical.

## Reproduce

In the fitted repository, set `reference` to the original `tutorial/lessons/screens/08-a-bass-line-in-boxes.png`. Its SHA-256 is `29c6eae7cdab9d360da89fd9aa7a26cdea6180af9a4cc8ca02cb670065278575`. The command checks the upstream artwork and signed fills in the fitted C renderer. Add `--framecheck "$original_worktree"` to include the four original KNOB2 captures produced by the SLOOP 3 exercise.

```sh
python3 -B port/experiments/note_dial_scene_check.py "$reference"
```

After the emulator walks, point `proof` and `host_proof` at the directories containing their LCD PNGs. This checks each complete strip against the current NOTE digit read independently from SLOOP’s screen.

```sh
python3 -B port/experiments/note_dial_scene_check.py "$reference" \
  --local "$proof/local-off" --local "$proof/local-on" \
  --host "$host_proof/host-off" --host "$host_proof/host-on" \
  --sample 170 "$host_proof/chord-host-off/chord-C4.png" \
  --sample 170 "$host_proof/chord-host-off/chord-E4.png" \
  --sample 127 "$host_proof/chord-host-on/chord-C4.png" \
  --sample 127 "$host_proof/chord-host-on/chord-E4.png"
```
