# Saving the loop before clearing its drums

In a single emulator boot of released SLOOP 2.8.5, the front panel successfully stored HOUSE ONE's working section C into section A, cleared track 4, and recalled A. The test read all 64 drum boxes through the stock editor at each checkpoint. It compared each lane's presence, level and ratchet data. [Readback results](results.json)

| Physical control in the emulator | Working loop |
| --- | --- |
| Hold SAVE and tap white key 3 to load C | 72 drum hits across 64 boxes |
| Hold SAVE and tap white key 5 twice to replace A, then press PLAY | Section A now holds the four-track loop |
| Hold REC on drum track 4 for 2.7 seconds | Zero drum hits in all 64 boxes while playback continues |
| Stop, hold SAVE and tap white key 1 to load A | The same 72 drum hits return, including their original levels and ratchets |
| Press PLAY, then stop | The final saved working project and stored A contain matching tracks |

The original and recalled drum data returned SHA-256 `5b4232c24decc4948e7064a2f2354ae35c308e2e7c60225396a57f184b5d5285`. The test also compared the unchanged B, C and D objects and the song order against the fitted score. The working loop and A were checked again from the disposable flash image after autosave. The same native editor reads were also taken on the fitted lesson, reached using the panel only. Its three checkpoints returned 72, 0 and 72 hits, with an identical opening and recalled grid, including the levels and ratchets. The revised step 7 returns to TRACKS before REC clears the drums, including when the learner allowed SAVE to open SONG earlier. [Reproduce the check](../../experiments/section_recall_emulator.py)
