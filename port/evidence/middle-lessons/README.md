# Lessons 11–23 on SLOOP 2.8.5

The local panel tests use the released fm1-live 0.4.0 emulator with the fitted firmware and its 30-lesson course. Each test starts from a separate copy of the USB-installed course, selects the lesson through the instrument's title and lesson picker, then presses keys and turns encoders. It reads the active step over USB before each action. The trace records the listening phase and the final completion screen. [Panel test](../../experiments/course_walk.py)

All 13 lessons reached the local completion screen on build 48165529359. They contain 221 authored steps. Short automatic transitions sometimes finish between USB polls. The results give both the source step count and the number of steps observed on the instrument. [Results for each lesson](panel.tsv) · [Firmware and course build](https://github.com/davydegravy/tater-sloop2/actions/runs/48165529359)

## Section changes, sound and effects

- **Lesson 16, Four sections.** Saving the two extra kicks to B requires SLOOP's own confirmation. Switching to A while playing removes both extra kicks at the bar boundary. Switching back to B restores them.
- **Lesson 18, Play the effects.** Before each requested effect, a separate test holds a different effect on the panel, lets it go, and reads the current lesson step. All six incorrect effects leave the task active. STOP, 1/16, LP, ECHO, REV and CRUSH each advance their own task. Locking and unlocking FX, then stopping the transport, completes the lesson. [Wrong-effect regression](../../experiments/course_effects_emulator.py)
- **Lesson 21, Shape a sound.** SLOOP's FAT LEAD preset uses the analog engine. Its FLT page puts CUT on KNOB1. Both the low and high cutoff tasks complete through that control.
- **Lesson 22, Wobble and arps.** The guide solos track 1's MONO BASS. The learner uses KNOB2 on LFO DEST, then selects the lead for the arpeggio. Independent audio runs start the native 2.8.5 mixer from exactly the same setup. Changing only the bass's filter modulation depth from 0 to 63 changes the 131,072 stereo frames by 2,201 RMS sample units. [Native setup and audio regression](../../experiments/course_setup_host.c)

Run the native checks with `sh port/experiments/course_state_host.sh fitted/build/gen` after building the fitted firmware. To replay local lessons, run `python3 -B port/experiments/course_walk.py FM1_LIVE FIRMWARE.fwsc COURSE.tater OUTPUT --lessons 11 12 13 14 15 16 17 18 19 20 21 22 23`. The test installs the course into virtual flash and writes its input and state traces under the output directory.
