# Stock drum sounds in the full-course firmware

SLOOP’s 32 factory synth kits and eleven DSP tables expand from immutable firmware data before audio starts. The stock render loop and its original table lookups stay in use. Sound and art checks ran on December 8, 2026.

| Measurement | Result |
| --- | --- |
| Native C decoder against upstream generated drum data, kit names, styles, crush settings and eleven DSP tables | All 21,646 bytes equal |
| Native C decoder against stock font, icons and boot picture | All 13,107 bytes equal |
| Stock C renderer, one isolated two-second hit for each of 16 lanes in 32 kits | 180,617,216 PCM bytes equal, SHA-256 `6efeec23aba58de5eedf120843fd64689e6e0918f82b73cc4250d011c49b897f` |
| Emulator USB audio, [target 48164189571](https://github.com/davydegravy/tater-sloop2/actions/runs/48164189571) against SLOOP 2.8.5 | All 32 kit writes acknowledged, all 512 hit windows produced audio, zero USB audio underruns. Per-kit fitted/stock RMS ratios 0.9997–1.0021 |

The [target 48164468750](https://github.com/davydegravy/tater-sloop2/actions/runs/48164468750) repeated the same 512-hit comparison with the same RMS range and zero underruns. All 19,919,744 raw USB audio bytes matched the preceding fitted candidate. Its firmware SHA-256 is `b6a12f3a1fcb85d237ae6b4fe5e6328155d4a939cfb7f248e77e3d4c32627be8`.

The final [target 48165529359](https://github.com/davydegravy/tater-sloop2/actions/runs/48165529359) recorded all 512 hits again with zero underruns. Every one of the 19,919,744 stereo USB audio bytes matched build 48164468750. The generated installer links to its [exact source commit](https://github.com/davydegravy/tater-sloop2/tree/95949e9747529c12a9bb4b538a797d447531aa4c). The firmware and course hashes served by its install page match the release artifact, respectively `5901a41e185eb9e89227cdf333b7cfdfadccbab09ea4f19873ae6e1905df0896` and `16a12ca71c9f7d6f57afb8908060b3ff91c415854b541fa44da52e634f6232dc`.

The emulator starts from disposable flash with physical MIDI disabled. Two virtual USB endpoints carry the editor’s native kit selection, ordinary GM note messages and the 44.1 kHz stereo output. Each capture starts with an empty slot configuration. The fitted build enters the stock instrument through OCT−. The waveform measurement aligns each boot to its first kick, then compares signal energy for each kit. The separate isolated native renders verify each lane’s precise PCM, including its decay. The first five sampled stock kits use the original sample path. Listening through a physical FM-1 is a separate check.

## Reproduce

Start at the fit repository root with an unused directory for the prepared source. Generate headers and run the native checks with the host compiler.

```sh
sh port/prepare-fit.sh build/audio-source
(cd build/audio-source && python3 -c 'import sys; sys.path.insert(0,"tools"); import build; build.generate()')
python3 port/experiments/stock_art.py build/audio-source
python3 port/experiments/course_room.py firmware
python3 port/experiments/course_audio.py firmware build/audio-source/build/gen
```

Run the USB audio comparison with fm1-live 0.4.0 and the fitted package from the Actions artifact. The script writes raw stereo PCM and the instrument’s USB replies in the new output directory.

```sh
python3 port/experiments/course_audio_emulator.py /path/to/fm1-live \
    firmware/docs/firmware/sloop-2.8.5.fwsc artifact/tater-sloop-2.8.5.fwsc build/kit-audio
```
