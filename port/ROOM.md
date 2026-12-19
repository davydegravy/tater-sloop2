# Room for TATER on SLOOP 2.8.5

For the [text-only startup build](https://github.com/davydegravy/tater-sloop2/actions/runs/48440033466) at `106e816`, the application uses **578,260 of 581,564 bytes**, leaving **3,304 bytes** including the 1,024-byte reserve. The example course uses **74,356 of 81,408 slot bytes**, including progress, or 74,388 bytes in transit with its 32-byte header. A new lesson pack has its own size. The measurements below record the stock firmware and specific earlier builds.

Measured 2026-12-07 on the unchanged SLOOP 2.8.5 build. The download from build `47945359469` at `b855a2a`
matched the published release byte for byte. The 610,076-byte stock package has SHA-256
`b0446effb840740a3aa5c386ce004e79334e4f833d48d82a9eb5edbfde92ae67`.
Start the five-step control lesson with all of SLOOP’s features enabled.
[Stock build and size report](https://github.com/davydegravy/tater-sloop2/actions/runs/47945359469)

| What needs room | Stock 2.8.5 measurement | What it allows |
| --- | ---: | --- |
| Player code and constants | 571,820 of 581,564 bytes used | 9,744 bytes free. The player and all changes to SLOOP can add up to 8,720 bytes while leaving the requested 1,024 bytes spare. |
| Player variables | 59,340 of 98,304 bytes used in ordinary RAM | 38,964 bytes free. Ordinary static player variables go here. Teachie Beachie used 557 bytes for its variables. |
| Lessons, song, font and start picture | 81,408 usable bytes in each of four sample slots | The thirty-lesson reference course and picture use 74,872 bytes in one slot. After reserving 1,024 bytes to remember progress, 5,512 remain for growth. |

## Code and memory

The stock build used the graphical boot logo and the release’s `FELUCCA_SLICE=0` setting. Reading the application
slot back from the downloaded package independently confirmed the 9,744 unused bytes. A minimum of 1,024 spare
leaves 8,720 bytes for the total increase in the compiled application, including the hooks into SLOOP.

The kit’s estimate for the basic controls is about 5 KB. Its estimate for the player with all three levels is
about 8.5–9 KB on SLOOP 3. That puts the complete course’s player close enough to the limit that the actual
2.8.5 build must decide. No feature cuts or new build switches were made in this stage. Measure the first
linked player with the same release settings. If the margin falls below 1,024 bytes, measure candidate cuts
individually and show the choices before changing the instrument. [Basis for the estimates](../docs/BUILDING-TATER.md)

The linker puts ordinary static state in `.data` and `.bss`. The build also reported 6,612 bytes free in low RAM
(22,772 of 29,384 used) and 10,164 bytes free in the large-buffer pool (333,900 of 344,064 used). The linker assigns
these regions separately. Count the player’s ordinary variables against the 38,964-byte figure. [Stock linker script](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/app.ld)

### Fitted builds · empty-pack start card

Build `47975846255` at `edcac68` added the card, both octave-button choices and the return to SLOOP. Build
`47976931090` at `182f706` kept stock LCD transfers behind the visible card. Both used the stock baseline’s
compiler, boot picture and release settings.

| Region | Stock used | First card used | Card with LCD timing fix used | Added over stock | Free with LCD timing fix |
| --- | ---: | ---: | ---: | ---: | ---: |
| Application flash | 571,820 | 572,644 | 572,692 | 872 | 8,872 |
| Ordinary RAM | 59,340 | 59,356 | 59,356 | 16 | 38,948 |
| Low RAM | 22,772 | 22,772 | 22,772 | 0 | 6,612 |
| Buffer pool | 333,900 | 333,900 | 333,900 | 0 | 10,164 |

The LCD timing fix added 48 application bytes. That intermediate build left 7,848 application bytes for further
changes after keeping the requested 1,024-byte margin. Each fitted package is 610,076 bytes.

| Fitted build | Package SHA-256 |
| --- | --- |
| [First card, 47975846255](https://github.com/davydegravy/tater-sloop2/actions/runs/47975846255) | `50b005a4764f436945e240f564f13bbc13b3feaaf6777cc9a196bfe8886cf7fd` |
| [Card with LCD timing fix, 47976931090](https://github.com/davydegravy/tater-sloop2/actions/runs/47976931090) | `af8fd69465821ee57d1c2ecf9ed76d8808b5099b4b1b80bddb38208be2582e0b` |

### Fitted builds · five-step lesson

| Fitted application | Application bytes | Growth over stock | Flash free | Ordinary RAM used |
| --- | ---: | ---: | ---: | ---: |
| [Panel lights](https://github.com/davydegravy/tater-sloop2/actions/runs/47977379119) | 572,820 | 1,000 | 8,744 | 59,356 |
| [Course storage and transfer](https://github.com/davydegravy/tater-sloop2/actions/runs/47978171772) | 575,392 | 3,572 | 6,172 | 59,404 |
| [Control lesson, both modes](https://github.com/davydegravy/tater-sloop2/actions/runs/47978734880) | 579,268 | 7,448 | 2,296 | 60,076 |
| [Two-line completion screen](https://github.com/davydegravy/tater-sloop2/actions/runs/47979651550) | 579,284 | 7,464 | 2,280 | 60,076 |
| [Computer connection screen](https://github.com/davydegravy/tater-sloop2/actions/runs/47980003152) | 579,352 | 7,532 | 2,212 | 60,076 |

The final package SHA-256 is `afdf74f43b03effbec08caf12c5625d5183cdc987e5249819b83a51bda785bec`.
The flash budget has **1,188 bytes** available after the 1,024-byte reserve. No SLOOP feature was removed.
The fit adds 736 bytes of ordinary RAM, with 38,228 free. Low RAM still has 6,612 bytes free and the
buffer pool has 10,164. The 16,256-byte course file contains a 32-byte header and 16,224 bytes of payload.
The payload includes the 14,910-byte font and the 1,024-byte progress area. [Five-step results](STAGE-4-RESULTS.md)

## Lesson storage

Each sample slot is 81,920 bytes including a 512-byte header. The stock manual identifies USR1 and USR2 as
individual slots. USR3 and USR4 can each hold a sound or work together as one large drum kit. Installing a course
in one verified empty slot leaves three for personal instruments and kits. [Sample slot layout](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/eng_sample.c) · [Instrument guide](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/GUIDE.md)

The Teachie Beachie packer at `4161ce1` was run in memory with the original lessons and HOUSE ONE. The pack
length, header checksum, logo position and blank space were checked against the resulting bytes. Both rows
include both Google Sans sizes. Each row represents one slot. [Reference packer](https://github.com/davydegravy/teachie-beachie-fm1/blob/4161ce1/tools/mkcourse.py)

| Reference material | Pack, including the song and font | Start picture | Blank after packing | Available beyond the 1,024-byte progress reserve |
| --- | ---: | ---: | ---: | ---: |
| “Hello” alone | 17,986 | 17,284 | 46,138 | 45,114 |
| All 30 lessons | 57,588 | 17,284 | 6,536 | 5,512 |

The final four-track course needs a new measurement once it is packed. The reference file is for SLOOP 3.
SLOOP 2.8.5’s stock sample writer accepts sample headers with zones. The fitted sender and firmware identify a
course, recognise an interrupted transfer and preserve both halves of a USR3+4 kit. [Storage tests](evidence/storage/README.md) · [Stock sample writer](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/src/editor.c)

On 2026-12-07 the owner answered “yes” to preferring USR2 when it is empty. That leaves USR1 available for an
instrument and USR3+4 for a large kit. When USR2 is occupied, use another verified empty slot while preserving
both halves of an existing paired kit. The original sender stopped if all four slots were occupied. The command-line sender still does.

For the browser installer the owner requested “I would prefer if they didn't have to choose a slot” and a plain warning that the lessons need space and will overwrite the data in one sound slot. When all four slots contain data and none has a replaceable pack, the editor can still report empty slots. Its sample list only shows recognized sounds. Step 2 now offers one **Overwrite and send** confirmation. Cancel leaves the slots intact.

The browser checks the editor’s backup inventory for sound data. It prefers an unrecognized slot in the order USR4, USR2, USR1, USR3. USR4 lies outside CoralFlower 8.0.1’s music and lesson storage. If all four have sounds, the warning explicitly mentions a sound or drum kit and the destination is USR2, keeping USR3+4 intact. On approval the installer rechecks the fit, pack support, slot states and sample inventory. It sends one whole-slot erase, verifies the acknowledgement and the resulting slot states, then transfers to that same slot. The inventory cannot identify the contents of unrecognized data. A full backup remains important.

## “Hello” with all stock features enabled

| Build | Application used | Free | Above the 1,024-byte reserve | Ordinary RAM free |
| --- | ---: | ---: | ---: | ---: |
| Five-step control lesson | 579,352 | 2,212 | 1,188 | 38,228 |
| Same player, stock art stored losslessly | 572,792 | 8,772 | 7,748 | 25,108 |
| Complete “Hello”, including the original five-step player | 576,800 | 4,764 | 3,740 | 25,028 |

The final package has SHA-256 `d7136506f66f1fb635cf2f309e8a8126e6e8e21fdf8e383f3fdcc490e6d928f2`.
The course has SHA-256 `7732e8f4cf5d4c45b6c287e13f0c3833b562497586d686dfcef567159ac3631b`. Its payload takes 21,182 bytes of the 81,408-byte slot allowance, leaving 60,226 bytes there. Low RAM has 6,612 bytes free and the buffer pool has 10,164 bytes free. [Final build](https://github.com/davydegravy/tater-sloop2/actions/runs/47989175175) · [Lossless art](evidence/stock-art/README.md)

## Piano-roll NOTE exercise with “Hello”

The shared build for the first physical trial uses **578,704 of 581,564 application bytes**. The dial,
top-strip renderer, stock-note reader, setup and format checks add 1,904 bytes to the Hello build. That
leaves 2,860 bytes free, including the required 1,024-byte reserve. All stock features are enabled. The
firmware package SHA-256 is `b03673e73f103a12aaf46a59c8cc34d5f133ccdd4b155a74e1c3325aadc13317`.

| Area | Used | Capacity | Free |
| --- | ---: | ---: | ---: |
| Application | 578,704 | 581,564 | 2,860 |
| Ordinary RAM | 73,292 | 98,304 | 25,012 |
| Low RAM | 22,772 | 29,384 | 6,612 |
| Buffer pool | 333,900 | 344,064 | 10,164 |
| Course payload in one sample slot, including progress | 21,411 | 81,408 | 59,997 |

The combined file is 21,443 bytes including the 32-byte transfer header. Its SHA-256 is
`23598c212687bd6502fac3bf9f4e55632da15822738880943d4a287d8aacbaff`.
[Measured target build](https://github.com/davydegravy/tater-sloop2/actions/runs/47991394371) · [Dial results](NOTE-DIAL-RESULTS.md)

## Simplified title and completion cards

The firmware with the updated cards occupies 578,552 application bytes, leaving **3,012 bytes free**.
It saves 152 bytes compared with the first hardware trial. Ordinary RAM still has 25,012 bytes free.
The title-screen build kept the original course pack. The later bottom-strip change produced a new combined pack (SHA-256 `83c807d5e0045fc735de78e2b9bc7134a9d2a150fcd3576ea509ae32bc34dda7`), with identical firmware. Firmware SHA-256 is
`212769ce133264bd915069da302a2f17437eb96db5521e75265f26ca8ab9d5bb`.
[Build and checksums](https://github.com/davydegravy/tater-sloop2/actions/runs/48157318905)

## First full course

The first 30-lesson fit retained the factory drum kits, sounds, effects and original SLOOP boot picture. That build stored the generated factory tables and artwork losslessly. The current build keeps the kits, sounds and effects and shows a text-only title at startup. The course reserves 1,024 bytes for the remembered lesson.

| Area | Used | Capacity | Free |
| --- | ---: | ---: | ---: |
| Application | 578,488 | 581,564 | 3,076 |
| Ordinary RAM | 95,084 | 98,304 | 3,220 |
| Low RAM | 22,772 | 29,384 | 6,612 |
| Buffer pool | 333,900 | 344,064 | 10,164 |
| Course payload, including progress | 71,343 | 81,408 | 10,065 |

The linked application has 2,052 bytes beyond the required 1,024-byte reserve. The transferable course file is 71,375 bytes with its 32-byte header. [GitHub target build](https://github.com/davydegravy/tater-sloop2/actions/runs/48165529359) · [Course verification](COURSE-RESULTS.md)

## Earlier 30-lesson navigation build

The revised navigation, control outlines and text wrapping use 579,188 of 581,564 application bytes. That leaves **2,376 bytes free**, including the 1,024-byte reserve. Ordinary RAM uses 95,084 of 98,304 bytes. Low RAM uses 22,772 of 29,384 bytes and the buffer pool uses 333,900 of 344,064 bytes.

The course payload, including progress, uses 73,908 of 81,408 bytes in one sample slot, leaving 7,500 bytes. The transfer file is 73,940 bytes with its 32-byte header. [Fitted build](https://github.com/davydegravy/tater-sloop2/actions/runs/48192175077) · [Firmware and course checksums](evidence/full-course/artifacts.txt)
