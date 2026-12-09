# All 30 lessons on SLOOP 2.8.5

All 30 lessons in build 48192175077 reached their completion screen in fm1-live 0.4.0 on December 8, 2026. The runner rebuilt the course from its lesson files and compared it byte for byte with the course from that firmware build. All 30 lessons also ran with the emulator’s USB cable disconnected. For each lesson the final LCD matched the connected run pixel for pixel. [Firmware build](https://github.com/davydegravy/tater-sloop2/actions/runs/48192175077) · [Firmware, course and initial flash SHA-256](artifacts.txt) · [Disconnected results](unplugged.tsv)

| Measurement | Result |
|---|---:|
| Lessons reporting local DONE | 30 / 30 |
| Numbered steps in the course | 550 |
| Distinct steps captured in the firmware state polls | 532 |
| Automatic setup steps that finished between polls | 18 |
| Learner-facing steps missing from the polls | 0 |
| Gesture groups checked against the listening step and phase | 255 |
| Answer-button presses checked against the choice phase | 194 |
| Events counted by the firmware during the runs | 2,442 |

Each lesson started with a separate flash copy containing its remembered lesson number. From the title, the runner chose **Start lesson**, then **Begin** on the course overview and **Begin** on the lesson’s opening card. The runner checked the firmware state recorded immediately before each scheduled gesture or answer. Each input had to reach its intended lesson, step and listening phase. The walkthrough included the explanation cards, the manual hi-hat exercise in lesson 3, the reference cards in lesson 30, and each lesson’s closing cheat sheet. Lesson 25 took two timing replays to align its section change with the next bar. [Per-lesson results](panel-walk.tsv) · [Panel runner](../../experiments/course_walk.py)

To reproduce from the fitted repository root, use the fm1-live executable and matching firmware and course files. Choose fresh output directories. The first command sends the course over virtual USB to a fresh emulator flash. The second replays the recorded movements with USB disconnected and compares the completion screens.

```sh
python3 -B port/experiments/course_walk.py "$FM1_LIVE" \
  "$FIRMWARE" "$COURSE" build/full-course-walk --jobs 5
python3 -B port/experiments/course_unplugged.py "$FM1_LIVE" \
  "$FIRMWARE" "$COURSE" build/full-course-walk/seed/installed.bin \
  build/full-course-walk build/full-course-unplugged --jobs 5
```
