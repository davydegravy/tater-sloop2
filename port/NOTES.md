# First-test notes

## 2026-12-07 · Unchanged SLOOP 2.8.5

The published package and the existing local copy have the same SHA-256,
`b0446effb840740a3aa5c386ce004e79334e4f833d48d82a9eb5edbfde92ae67`.
In fm1-emu 0.4.0, the published package showed the TRACKS page with four tracks at 90 BPM at 2,000 ms.
Pressing [PLAY] at 2,200 ms started the transport. At 3,150 ms the display showed the play triangle and beat 1.2.
This run used fresh emulator state and no MIDI device or saved flash file.
[Published release](https://github.com/isod89/sloop-fm1/releases/tag/v2.8.5)

The GitHub Actions workflow uses SLOOP's stock build and host tests. It invokes the two shell scripts through
`sh` because the tag stores them without the executable bit. It selects `FELUCCA_SLICE=0`, as the tagged
`build-sloop.ps1` does. The workflow compares the rebuilt package byte for byte, retains both build and test logs,
and prints the available application space. The upstream build log gives RAM use and reports if it fell back to a
text boot logo. The logs and the comparison belong to the run that produced them.

The compiler archive fetched from JieLi matched the independently documented SHA-256. The SDK tag resolved to
`d179b4484759423312073f5fbb232501aa491047`. All three files fetched at that commit matched the hashes in
SLOOP's `tools/build.py`. The SDK's license file says Apache-2.0. The workflow checks the hashes before building
and keeps the SDK license with the firmware artifact.
[Compiler archive checksum](https://dtnprt.github.io/chocolate/firmware/build/) ·
[SDK at the pinned revision](https://gitee.com/Jieli-Tech/fw-AC79_AIoT_SDK/tree/d179b4484759423312073f5fbb232501aa491047) ·
[Upstream licensing](https://github.com/isod89/sloop-fm1/blob/v2.8.5/LICENSING.md)

The workflow passed local YAML and shell syntax checks. Still pending at preparation time: the GitHub build,
upstream tests, byte comparison, and emulator check using the downloaded build artifact.
