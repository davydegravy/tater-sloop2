# All 30 lessons on SLOOP 2.8.5

On December 8, 2026, all 30 lessons reached the local completion screen in fm1-live 0.4.0 on firmware build 48165529359. The runner recompiled all 30 lesson files and matched the published course byte for byte. It used physical keys, panel buttons and encoder movements in the emulator. [Firmware build](https://github.com/davydegravy/tater-sloop2/actions/runs/48165529359) · [Firmware, course and initial flash SHA-256](artifacts.txt)

| Measurement | Result |
|---|---:|
| Lessons reporting local DONE | 30 / 30 |
| Numbered steps in the published lessons | 540 |
| Distinct steps captured in the firmware state polls | 521 |
| Automatic Setup steps that finished between polls | 19 |
| Learner-facing steps missing from the polls | 0 |
| Gesture groups checked against the listening step and phase | 255 |
| Answer-button presses checked against the choice phase | 184 |
| Events counted by the firmware during the runs | 2,478 |

Each lesson started at the title with an independent flash copy containing its remembered lesson number. The runner pressed OCT+ to open the chooser and OCT+ again to begin. It checked the firmware's lesson, step and listening phase before sending each group of panel inputs. A learner-facing step missing from the normal beginner route fails the run. The polls also enforce that a simulated answer arrived at the active choice, protecting the test against accidentally skipping a stuck step. The default route includes writing the missing hats in lesson 3 and opening the reference cards in lesson 30. Lesson 25 took two timing replays because a live section change waits for a bar boundary. [Per-lesson results](panel-walk.tsv) · [Panel runner](../../experiments/course_walk.py)

To reproduce from the fitted repository root, supply the released fm1-live executable, firmware and course. Use a fresh output directory. The runner installs the course through the USB sender into a disposable emulator flash and retains each panel schedule, USB state trace, phase trace and emulator log.

```sh
python3 -B port/experiments/course_walk.py "$FM1_LIVE" \
  "$FIRMWARE" "$COURSE" build/full-course-walk --jobs 4
```

Focused checks exercise wrong inputs, optional answers, native sound controls and saved sections. [Early lessons](../early-lessons/README.md) · [Middle lessons](../middle-lessons/README.md) · [Late lessons](../late-lessons/README.md) · [Section recall](../section-recall/README.md) · [Computer-led course and help](../computer-course/README.md)
