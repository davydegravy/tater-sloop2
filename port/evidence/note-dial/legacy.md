# Older courses on the NOTE-dial firmware

The original five-step course and the single-lesson Hello course were taken from their release-candidate artifacts. Their SHA-256 hashes also match the two individual courses shipped alongside the new combined course. The FM-1 emulator, fm1-live 0.4.0, used fresh virtual flash with firmware commit `3bd33b9`. [Dial firmware build 47991394371](https://github.com/davydegravy/tater-sloop2/actions/runs/47991394371)

| Tested file | SHA-256 |
| --- | --- |
| Dial firmware | `b03673e73f103a12aaf46a59c8cc34d5f133ccdd4b155a74e1c3325aadc13317` |
| Five-step course, T2C1 | `89395e1c7389440ba88a3623653acfb9386a0fa1388fbb4643ea9bd72d465878` |
| Hello course, T2C2 | `7732e8f4cf5d4c45b6c287e13f0c3833b562497586d686dfcef567159ac3631b` |

- **Five-step playback.** Standalone with USB disconnected, standalone with read-only observation, and computer-led playback completed all five steps. All 17 historical LCD images matched pixel for pixel. The captured F3 and no-key control both peaked at zero, compared with 5,459 on plain SLOOP. [Playback checks](../../experiments/five_step_emulator.py) · [Five-step screens](../five-step/README.md)
- **Legacy transfers and resume.** Torn payload and header writes both accepted a retry. A smaller course survived reboot. With two lessons, reboot resumed lesson 2 even with an extra partial progress byte. USR3+4 kit halves stayed byte-identical through replacement and removal. The sender chose USR1 with USR2 occupied and performed zero flash operations when all four slots were occupied. [Storage checks](../../experiments/course_usb_emulator.py) · [Sender checks](../../experiments/sender_usb_emulator.py)
- **Hello playback.** The original single-lesson pack completed all 23 steps unplugged and with read-only observation. The computer-led run matched 265 USB request/reply pairs, saved the original working loop, four sections and song order to a SLOOP editor backup, and confirmed that pausing stopped the four-bar timer. [Local test](../../experiments/hello_emulator.py) · [Computer-led test](../../experiments/hello_host_emulator.py)
- **Hello screens.** All 38 saved local LCD images matched the original Hello build’s captures pixel for pixel, including the moving stock screen above the lesson strips. The three computer-led images, the unplugged completion image and the contact sheet matched all five corresponding [published Hello images](../hello/README.md).
