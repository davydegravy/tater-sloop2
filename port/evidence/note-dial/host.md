# Computer-led piano-roll check

The public computer client selected lesson 2 in the two-lesson pack. Each STEP ADVANCE setting used a separate emulator flash containing a saved personal song. Before presenting the first step, the client saved a stock-format `.sloopsong`. Its current loop, section objects A–D and order matched the initial flash byte for byte.

| Learner action | STEP ADVANCE off | STEP ADVANCE on | Computer response |
| --- | --- | --- | --- |
| Release the third white key at box 1 | NOTE 1 | NOTE 2 | Present the box-4 instruction |
| Reach box 4 while it is empty | NOTE 4 | NOTE 4 | Keep the instruction visible and blink key 3 |
| Overshoot and write in box 5 | NOTE 5 | NOTE 6 | Keep waiting |
| Turn left back to box 4 | NOTE 4 | NOTE 4 | Blink key 3 again |
| Write in box 4 | NOTE 4 | NOTE 5 | Present the numeric-only instruction |
| Turn to box 2 | NOTE 2 | NOTE 2 | Complete the lesson with box 2 empty |

The LCD captures show the frame filling from the left at NOTE 3 and from the right at NOTE 5. With STEP ADVANCE off, each partial frame covers 56 of 84 columns. With it on, each covers 41 columns because the cue began one box nearer. At NOTE 4 all 84 columns stay filled during both light and dark intervals of the physical key. The other piano keys stayed dark during these samples. The stock editor independently returned MIDI note 33 in bass boxes 1, 4 and 5. The bass track’s starting octave makes this A1 on the instrument, played with the physical A3 key.

In a separate run under each preference, the stock editor placed MIDI 60 and 64 in box 3. Turning the physical knob one more detent changed PITCH from C4 to E4. The stock NOTE glyph stayed at 3, all 8,400 pixels of the teaching strip matched the preceding frame, and key 3 stayed dark. The public client kept waiting on step 4. The two `host-*-chord.tsv` files record the stock and guide observations.

The `host-*-gates.tsv` files record the public poll results. `host-*-guide.tsv` gives the exact command-78 request and reply payloads, in order. Stock backup data is omitted from the published transcripts. `host-*-stock.tsv` contains the final stock TRACK_STEP replies. `host-*-frames.tsv` and the matching PNGs contain the measurements and complete LCD captures.

## Reproduce

The firmware and course came from build 47991394371 of source `3bd33b9`. The firmware SHA-256 is `b03673e73f103a12aaf46a59c8cc34d5f133ccdd4b155a74e1c3325aadc13317` and the course SHA-256 is `23598c212687bd6502fac3bf9f4e55632da15822738880943d4a287d8aacbaff`. Use fm1-live 0.4.0 and the two saved-preference images from the local walkthrough preparation.

```sh
for setting in off on; do
    python3 -B port/experiments/host_note_dial_emulator.py \
        "$emulator" "$firmware" "$course" "$local_run/prefs/$setting.bin" \
        "$new_run/host-$setting" "$new_run/evidence" "$setting"
    python3 -B port/experiments/host_note_dial_emulator.py \
        "$emulator" "$firmware" "$course" "$local_run/prefs/$setting.bin" \
        "$new_run/chord-host-$setting" "$new_run/evidence" "$setting" --chord-only
done
```

fm1-live accepted a timed USB schedule and returned actual replies. The test discovers the input cursor in a preliminary run, then repeats the performance from the same initial flash. It passes every captured request and reply, including the 143 requests in each complete main walk, through the production client in order. Each polled revision must match the active prompt. The computer sends the next presentation only after its predicate succeeds.
