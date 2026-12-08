# Room for TATER on SLOOP 2.8.5

Measured 2026-12-07 on the unchanged SLOOP 2.8.5 build. The downloaded firmware matched the published release
byte for byte. Start the five-step control lesson with all of SLOOP’s features enabled. The first build with the
player will give its actual cost on this firmware. [Stock build and size report](https://github.com/davydegravy/tater-sloop2/actions/runs/47945359469)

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
these regions separately. Count the player’s ordinary variables against the 38,964-byte figure. [Stock linker script](../firmware/firmware/app.ld)

### First fitted build · empty-pack start card

The GitHub build at `edcac68` includes both octave-button choices, the empty-course reply and the screen
restoration. It used the same compiler, original boot picture and release settings as the stock baseline.
[Build and downloaded package](https://github.com/davydegravy/tater-sloop2/actions/runs/47975846255)

| Region | Stock used | Fitted used | Added | Free after the card |
| --- | ---: | ---: | ---: | ---: |
| Application flash | 571,820 | 572,644 | 824 | 8,920 |
| Ordinary RAM | 59,340 | 59,356 | 16 | 38,948 |
| Low RAM | 22,772 | 22,772 | 0 | 6,612 |
| Buffer pool | 333,900 | 333,900 | 0 | 10,164 |

The remaining application allowance is 7,896 bytes after keeping the requested 1,024-byte margin. The
610,076-byte fitted package has SHA-256 `50b005a4764f436945e240f564f13bbc13b3feaaf6777cc9a196bfe8886cf7fd`.

## Lesson storage

Each sample slot is 81,920 bytes including a 512-byte header. The stock manual identifies USR1 and USR2 as
individual slots. USR3 and USR4 can each hold a sound or work together as one large drum kit. Installing a course
in one verified empty slot leaves three for personal instruments and kits. [Sample slot layout](../firmware/firmware/src/eng_sample.c) · [Instrument guide](../firmware/GUIDE.md)

The Teachie Beachie packer at `4161ce1` was run in memory with the original lessons and HOUSE ONE. The pack
length, header checksum, logo position and blank space were checked against the resulting bytes. Both rows
include both Google Sans sizes. Each row represents one slot. [Reference packer](https://github.com/davydegravy/teachie-beachie-fm1/blob/4161ce1/tools/mkcourse.py)

| Reference material | Pack, including the song and font | Start picture | Blank after packing | Available beyond the 1,024-byte progress reserve |
| --- | ---: | ---: | ---: | ---: |
| “Hello” alone | 17,986 | 17,284 | 46,138 | 45,114 |
| All 30 lessons | 57,588 | 17,284 | 6,536 | 5,512 |

The final four-track course needs a new measurement once it is packed. The reference file is for SLOOP 3.
SLOOP 2.8.5’s stock sample writer accepts sample headers with zones. The fitted sender and firmware still need to
identify their own course, distinguish an empty slot from an unrecognised one and demonstrate a transfer beside an
existing USR3+4 kit in the emulator. [Stock sample writer](../firmware/firmware/src/editor.c)

On 2026-12-07 the owner answered “yes” to preferring USR2 when it is empty. That leaves USR1 available for an
instrument and USR3+4 for a large kit. When USR2 is occupied, use another verified empty slot while preserving
both halves of an existing paired kit. If all four slots are occupied, stop and let the learner choose what to free.
