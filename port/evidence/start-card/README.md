# Stage 4 start-card regression

The firmware under test was built from `cdf4097b9da3cd78023f2b8c862cee14250b2b39`. The package SHA-256 was
`afdf74f43b03effbec08caf12c5625d5183cdc987e5249819b83a51bda785bec`.
[Fitted Actions build 47980003152](https://github.com/davydegravy/tater-sloop2/actions/runs/47980003152)

The stock comparison was the byte-identical rebuild of the published SLOOP 2.8.5 release. Its package SHA-256
was `b0446effb840740a3aa5c386ce004e79334e4f833d48d82a9eb5edbfde92ae67`.
[Stock Actions build 47945359469](https://github.com/davydegravy/tater-sloop2/actions/runs/47945359469)

## Default palette

[OCT+] opened **No lessons loaded** on a fresh boot. Both [OCT-] **Just play** exits matched stock SLOOP
pixel for pixel at 3,290 ms on TRACKS and at 4,050 ms after [PLAY].
[Start card](start-card.png) · [No lessons loaded](empty-course.png) · [TRACKS](just-play-tracks.png) ·
[Playing](playing.png)

The note played after dismissing the card matched stock at its original octave. A separate [OCT-] press lowered
the next note by one octave. Stock and fitted recordings matched across all 187,904 stereo frames at 44.1 kHz.

With transfer timing enabled, the LCD matched the original start card at 2,000, 2,700, 3,100 and 3,550 ms
while the playback key was exercised. After dismissing the card, the playing indicator at 4,700 ms matched stock.

## Reproduce the default-palette checks

From the repository root, point the first argument at the macOS arm64 fm1-emu 0.4.0 batch executable. The output
directory must be new. Each invocation starts with fresh virtual flash.

```sh
python3 port/experiments/start_card_emulator.py /path/to/fm1-emu \
  build/baseline-47945359469/artifact/sloop-2.8.5-rebuilt.fwsc \
  build/control-player-47980003152/artifact/tater-sloop-2.8.5.fwsc \
  build/control-player-47980003152/start-card-regression
```

## Nonblack custom theme

Stock and fitted firmware each accepted the stock editor's Theme upload and saved it to a separate, newly
created virtual flash file. After reboot, both routes back to TRACKS matched the themed stock screen
pixel for pixel. With LCD timing enabled, the transport area and background matched stock through both
routes at all six playing captures. Full screens matched stock through both routes at 3,920, 3,980, 4,110 and
4,170 ms. In the direct exit, the white playhead underline was one step farther along on tracks 2 and 3 at
4,050 ms and on tracks 3 and 4 at 4,230 ms. Each frame had 64 changed pixels, all within those two tracks'
old and new 8 × 2 playhead underlines. The exit via **No lessons loaded** matched stock at all six playing captures.
[Themed TRACKS](themed-just-play-tracks.png) · [Themed playback at 3,920 ms](themed-playing.png)

To reproduce, use fm1-live 0.4.0's virtual USB connection and a separate new `--flash` file for each firmware.
Send the three Editor backup-object 11 messages below during a 3,250 ms shot. Each reply has the same command
and object, with result byte `00`. The background is RGB565 `0x2b6b`. [USB shot helper](../../experiments/usb_emulator.py)

| Time (ms) | USB MIDI message (hex) |
| ---: | --- |
| 2,250 | `f07d464c24000b28000000001c3e130a02f7` |
| 2,450 | `f07d464c24010b00000000000054484d3252454700524553534941207d4a51710b794d7f437f7f2b6e37237e32237b6b2b7f7f000a0040283f3ef7` |
| 2,650 | `f07d464c24020bf7` |

Reboot each shot from a copy of that firmware's seeded flash. Enable `FM1_LCD_TIMED=1` and leave USB
unplugged. Fitted shots dismiss with `2800:OCTDN,2970:OCTDN^`. For the empty-course route, prepend
`2200:OCTUP,2280:OCTUP^`. Capture TRACKS at 3,290 ms. For playback captures, add `3500:PLAY,3570:PLAY^`
to the stock and fitted schedules. Crop the panel at `(370, 42, 850, 522)` and reduce it to 240 × 240
pixels with nearest-neighbor sampling. Hardware verification is pending.
