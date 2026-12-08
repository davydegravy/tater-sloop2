# Title and lesson completion on the FM-1 emulator

Both images show the full 240 × 240 LCD from the fitted emulator with the combined **Hello** and **NOTE dial** course installed. The title uses the version styling requested on the instrument. The firmware underneath is SLOOP 2.8.5. [Target build](https://github.com/davydegravy/tater-sloop2/actions/runs/48156436670)

| Startup | After playing all 23 steps of Hello |
| --- | --- |
| ![Tater for Sloop 2.85 with OCT+ above Start lesson](title-screen.png) | ![Lesson complete with OCT− above Just play and OCT+ above Next lesson](lesson-complete.png) |

The only blinking control on the title is [OCT+]. Pressing it opens Hello. [OCT−] still opens SLOOP with the previous song intact. At the end of Hello, [OCT−] opens SLOOP and [OCT+] enters the NOTE exercise. After that last exercise, the right caption reads **Continue**. Pressing [OCT+] then returns to the same title screen.

The control outlines and the names inside them matched the original Teachie Beachie control artwork pixel for pixel in both halves of the completion screen. The action captions appear beneath the outlines. [Original Teachie Beachie artwork](https://github.com/davydegravy/teachie-beachie-fm1/blob/4161ce1/tutorial/lessons/screens/30-the-final-test.png)

## Reproduce

From the fitted checkout, give the script the path to `fm1-live` 0.4.0, the two files from the target build, and a new output directory. It sends the course to a disposable emulated FM-1, plays Hello, verifies both completion buttons, then plays the second exercise and checks the return to the title. It compares both title and completion images against the checked-in PNGs.

```sh
python3 port/experiments/title_screen_emulator.py "$emulator" \
  "$artifact/tater-sloop-2.8.5.fwsc" "$artifact/hello-and-note-dial.tater" build/title-check
```

The [panel light test](../../experiments/panel_led_emulator.py) checks the welcome light, the empty-course prompt and the stock lights after dismissal.
