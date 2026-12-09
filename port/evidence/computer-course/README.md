# Computer-led lessons and on-instrument help

The public `begin_hello` client selected each lesson on a fresh fm1-live 0.4.0 instrument over virtual USB using firmware build 48165529359. Before sending the first step it backed up the existing working loop, sections A–D and song order. The test decoded the stock-format `.sloopsong` file and matched every object byte for byte to the initial flash. Panel gestures drove the instrument. The computer polled the firmware's ready state before presenting each subsequent step. [Firmware build](https://github.com/davydegravy/tater-sloop2/actions/runs/48165529359) · [129 observed phases](phases.tsv)

| Lesson and experience | Steps | Firmware phase checks | What the learner did |
| --- | ---: | ---: | --- |
| 2, beginner | 17 | 32 | Put a snare in box 1, selected KICK, then wrote the kick. The step advanced on the written kick. |
| 2, experienced | 15 | 28 | Repeated the same actions with the two beginner cards skipped. |
| 18 | 16 | 34 | Held the previous effect across a step and played a fresh incorrect effect. Only the new requested effect advanced the lesson. |
| 28 | 20 | 35 | Changed the level on the wrong box, then selected and hardened the four requested hats. |

Independent stock-editor reads verified the KICK and SNARE bits for lesson 2. In lesson 28 they verified each hat's presence and level at boxes 4, 8, 12 and 16. In lesson 18 the computer waited for the authored CRUSH hint, chose **Keep trying**, waited again, then chose **Show me**. During the demonstration the instrument reported CRUSH active on the playing mix. It released the effect before marking the step ready.

The standalone player drew the authored STOP hint exactly across all 13,920 pixels of its teaching strip. Its first **Show me** played STOP and released it on time. During the next demonstration a computer claimed the instrument before its timer expired. The LOOP16 effect stopped as soon as the guide switched. The native audio test also checks that CRUSH changes actual left and right samples, the dry signal returns after release, and a learner's panel or MIDI effect retains control during a demonstration. [Hint on the instrument](hint.png) · [Standalone effect trace](local-effects.tsv) · [Native audio and ownership checks](../../experiments/course_state_host.c)

In a separate computer-led case, lesson 25 step 13 requires a recorded three-part order and stopped playback. The music was playing and there was no recorded take. **Move on** left the music playing. Lesson 2 step 16 specifically asks the learner to stop playback. There **Show me** stopped the native transport before the step became ready. [Help and transport trace](help.tsv)

## Reproducing the runs

To reproduce these historical results, check out source commit `95949e9` and use its matched firmware, course and a disposable song flash created by the normal emulator install test. Each run needs a new output directory. The runner retains the actual stock backups, control schedules, USB traces, hint screenshot and phase results locally. [Computer-led runner](../../experiments/course_host_walk.py)

```sh
python3 -B port/experiments/course_host_walk.py "$FM1_LIVE" "$FIRMWARE" "$COURSE" "$SEED" \
  build/computer-course --local-punch --help-fallback
python3 -B port/experiments/course_host_walk.py "$FM1_LIVE" "$FIRMWARE" "$COURSE" "$SEED" \
  build/computer-course-experienced --experienced --lessons 2
```
