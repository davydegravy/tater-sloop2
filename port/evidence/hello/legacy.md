# Running the original five-step course on the “Hello” firmware

[Actions build 47989175175](https://github.com/davydegravy/tater-sloop2/actions/runs/47989175175) at `cc556ac` passed the five-step player, storage and sender tests in fm1-live 0.4.0. The test used the original Stage 4 pack, SHA-256 `89395e1c7389440ba88a3623653acfb9386a0fa1388fbb4643ea9bd72d465878`. Each test started with a fresh virtual flash containing the target firmware.

| Check | Observed |
| --- | --- |
| Older lessons | An unplugged, timed-LCD run completed all five steps. A second local run exposed the expected read-only state. The original computer-led player completed the same lesson, including the claim/start race, stale releases and the fallback font on an empty device. |
| Screens and sound | All 17 images, including both players’ screens and the contact sheet, matched the [original Stage 4 evidence](../five-step/README.md) pixel for pixel. Compared with plain SLOOP’s F3 peak of 5,459, both the captured tap and the no-key control had a peak of zero. |
| Transfers and progress | Interrupted payload and final-header writes both recovered. A smaller replacement mounted after reboot. A two-lesson fixture resumed at lesson 2, including after an incomplete progress byte. Removing the pack restored the empty-course screen. |
| Existing instruments | Both USR3+4 drum-kit halves stayed byte-identical during install, retry, replacement and removal. With USR2 occupied the sender selected USR1. Four occupied slots produced zero flash operations. |
| Sending a new course to older firmware | The current sender tried “Hello” on Stage 4 firmware `cdf4097` with a working format-1 course already installed. It sent only CAPS and FORMATS. The old firmware reported an unsupported command, the sender stopped, and the emulator recorded zero flash writes. The entire flash retained SHA-256 `f6c3edcf87ab1c740f693ab38ecad598df4634289134a3ac321d67180af67c55`. |
| Upgrading on current firmware | The new firmware returned `14 0 1 2` (command 14, success, formats 1 and 2). The public sender replaced the old USR2 course with “Hello”, every real USB write was acknowledged, and a fresh boot mounted the exact new pack. USR1 and both drum-kit halves stayed byte-identical. |

The final build also matched the Stage 4 boot logo, USB rescue, empty welcome, TRACKS and envelope page at all 57,600 pixels in the [timed stock-art check](../../experiments/stock_art_emulator.py).

The tested firmware SHA-256 is `d7136506f66f1fb635cf2f309e8a8126e6e8e21fdf8e383f3fdcc490e6d928f2`. It uses 576,800 bytes of application flash, leaving 4,764 free and 3,740 above the reserve. Ordinary RAM use is 73,276 bytes, leaving 25,028.

The [storage test](../../experiments/course_usb_emulator.py) retains a usable format-1 course in `storage/flash.bin` after the shorter replacement. To repeat, use the two-lesson fixture and storage command in the [Stage 4 storage procedure](../storage/README.md) with this build as the fitted target, then run the following from the fit root. Point `V1_COURSE` at the Stage 4 artifact and `V2_COURSE` at this build’s `hello.tater`.

```sh
python3 port/experiments/five_step_emulator.py "$FM1_LIVE" "$STOCK_FW" "$HELLO_FW" \
  "$PROOF/storage/flash.bin" "$PROOF/player" "$PROOF/screens" --compare-screens port/evidence/five-step
python3 port/experiments/sender_usb_emulator.py "$FM1_LIVE" "$HELLO_FW" "$V1_COURSE" "$PROOF/sender"
python3 port/experiments/course_format_emulator.py "$FM1_LIVE" "$STAGE4_FW" "$V1_COURSE" \
  "$V2_COURSE" "$PROOF/formats" --current-firmware "$HELLO_FW"
```
