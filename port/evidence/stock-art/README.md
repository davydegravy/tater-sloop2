# Room for “Hello”

The fitted firmware recovered **6,560 bytes of application flash** by storing SLOOP’s stock font bitmaps, panel icons and boot logo as LZ4 blocks. The boot code expands the three arrays into ordinary RAM before either the regular UI or USB rescue can draw. The stock renderers use their original array layout. Decompression finishes before audio starts.

| Resource | Five-step player | Same player with packed art |
| --- | ---: | ---: |
| Application bytes used | 579,352 | 572,792 |
| Free application bytes | 2,212 | 8,772 |
| Application bytes available above the 1,024-byte reserve | 1,188 | 7,748 |
| Ordinary RAM bytes used | 60,076 | 73,196 |
| Ordinary RAM bytes free | 38,228 | 25,108 |
| Free low RAM | 6,612 | 6,612 |
| Free buffer pool | 10,164 | 10,164 |

| Stock array | Original bytes | Packed bytes |
| --- | ---: | ---: |
| Terminus bitmap | 5,376 | 2,148 |
| 86 parameter icons | 3,096 | 1,912 |
| SLOOP graphical splash RLE | 4,635 | 2,313 |
| Total | 13,107 | 6,373 |

The native C decoder, built with the undefined-behavior sanitizer, reproduced all 13,107 original bytes. With LCD transfer timing enabled in fm1-live 0.4.0, the [boot logo](boot-logo.png), [USB rescue](usb-rescue.png), five-step welcome, TRACKS and [envelope page](envelope.png) each matched the preceding fitted build at all 57,600 pixels. The rescue check held the simulated [OCT-] button from power-on. The envelope page exercises the parameter icons.

The package came from [Actions run 47988070311](https://github.com/davydegravy/tater-sloop2/actions/runs/47988070311), revision `d8a22b6`. Its SHA-256 is `9c56f0a3d08fe3eef485d5bd9db3ed45eb8de361adae9edeac88c0396a921fd9`. The comparison is [Actions run 47980003152](https://github.com/davydegravy/tater-sloop2/actions/runs/47980003152).

Run from the fit root, with a fresh output directory.

```sh
sh port/prepare-fit.sh build/art-proof/source
python3 port/experiments/stock_art.py build/art-proof/source
python3 port/experiments/stock_art_emulator.py "$FM1_LIVE" "$PREVIOUS_FW" "$PACKED_ART_FW" build/art-proof/screens
```
