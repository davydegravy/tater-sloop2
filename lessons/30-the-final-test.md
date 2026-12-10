# Lesson 30: The final test

- **Part:** 4, make a song (the piece of the learner's own, and the end of the course)
- **The idea:** a whole song from nothing, with no lights and no hints.
- **The learner does:** starts empty or keeps an existing song, then builds toward at least three sections, all four tracks,
  some effects and a song of at least three entries. The final listen uses the working loop if any section in the order is empty. Saving is optional.
- **Got it when:** they decide their song is finished. The learner is the judge: the lesson names
  the goal and does not hold anyone back.
- **Song:** no demonstration song is loaded. Start empty creates a fresh song with SLOOP's starting sounds. Keep song continues the current song.
- **Style in the end:** the learner picks

## Steps

1. **Card:** _Your song / Start empty erases / your loop, all saved / sections and their order. // To keep them all, / choose Keep song.
   - **OCT-:** Start empty → start empty song
   - **OCT+:** Keep song → stop; page TRACKS
2. **Card:** _The final test / Make your own song. / No blinking lights. / No hints.
   - **OCT+:** Go
3. **Card:** Make a whole song: / 3 sections or more. / Use all 4 tracks. / Add some effects. / Play 3 sections / in a row.
   - **OCT-:** Cheat sheet → go to 4
   - **OCT+:** Next → go to 8
4. **Card:** _Your first beat / Play, stop: [PLAY]. / Pick a drum: a black key. / A box: a white key. / Tempo: [SELECT]. / Undo: [EDIT] + [OCT-]. / Mute: [GLO] + [1] to [4].
   - **OCT-:** Back → go to 3
   - **OCT+:** Next
5. **Card:** _Notes and chords / Track: [ALGORITHM]. / Sound: [PRESETS]. / Record live: [REC]. / Key and chords: [SEL]. / Piano roll: [SEQ]. / Level: [KNOB2].
   - **OCT-:** Back → go to 4
   - **OCT+:** Next
6. **Card:** _Effects and sound / Effects: hold [FX] + a key. / Filter: [FX] + [KNOB1]. / Echo, reverb: [FX]. / Fill: [GLO] + [10]. / Wobble: [LFO]. / Arpeggio: [ARP].
   - **OCT-:** Back → go to 5
   - **OCT+:** Next
7. **Card:** _Make a song / Hold [SAVE], then tap: / [1]-[4] twice: load A-D. / [5] to [8]: save A to D. / Keys in a row: a chain. / [14]: record. [13]: mode. / On SONG, [SAVE] saves.
   - **OCT-:** Back → go to 6
   - **OCT+:** Next
8. **Card:** _When you're done / If playing, tap [PLAY]. / Hold [SAVE]. Tap [16], / the last white key. Let go. / SONG opens. / Tap [OCT+] to finish.
   - **OCT+:** Start
9. **Strip corner:** Done? [SAVE]+[16] / Stop. Tap [OCT+] *(confirm section loads)*
   - **Until:** page is SONG and stopped
   - **OCT+:** Finish
   - **Robot:** press SEQ, tap A3, press HOME, turn ALGORITHM right 1, press SEQ, tap A4, press HOME, turn ALGORITHM right 1, press SEQ, tap C5, press HOME, turn ALGORITHM right 1, press SEQ, tap box 1 5 9 13, press HOME, hold FX, turn KNOB 2 right 5, let go, hold SAVE, tap box 5 5, let go, press SEQ, tap box 3 11, press HOME, hold SAVE, tap box 6 6, let go, press SEQ, tap box 7 15, press HOME, hold SAVE, tap box 7 7, let go, press SAVE, turn KNOB 4 left 16, turn KNOB 4 right 2, turn KNOB 1 left 16, turn KNOB 2 left 3, turn KNOB 1 right 1, turn KNOB 2 left 3, turn KNOB 2 right 1, turn KNOB 1 right 1, turn KNOB 2 left 3, turn KNOB 2 right 2, press SAVE, answer right
10. **Strip:** Saved? [OCT+] to go on. / Tap [HOME]. Hold [SAVE]. / Tap A [5], B [6], C [7] or D [8] *(confirm section loads)*
    - **OCT+:** Next
11. **Card:** Is your song finished? // The goal: 3 sections, / 4 tracks, some effects, / and 3 sections in a row. // You decide.
    - **OCT-:** Not yet → go to 3
    - **OCT+:** Yes
12. **Setup:** page TRACKS; song mode if ready; play
13. **Strip:** Your song. / [OCT+] when it's done.
    - **OCT+:** Done
14. **Setup:** stop
15. **Card:** _Cheat sheet / Hold [SAVE] and tap / [5] to [8] to save A to D. / AGAIN? Tap to replace. / Open the SLOOP editor. / Under Song & sections, / choose Export this song.
    - **OCT+:** Next
16. **Card:** The course is done. // Now you can make / a song from nothing, / on your own. // The FM-1 is yours now.
    - **OCT+:** Done

## Notes for the AI assistant

The opening choice leaves the current song alone until Start empty is selected. Start empty clears the working loop and all four saved sections, including their on-flash copies. It starts the order with a single entry for A. Keep song retains the working loop, stored sections and order, including any demonstration music still on the instrument. The later Not yet choice returns to the goal without rerunning either setup. Saving A, B, C or D during composition leaves the learner in the free step. The small corner reminder stays on screen. On the SAVE layer, the first tap on an occupied A–D asks TAP AGAIN TO LOAD and labels its tile “load?”. Tap the same key again within three seconds to recall it. An empty slot leaves the working loop alone. While playing, the confirmed tap starts the chain, and further section keys in the same SAVE hold append normally. Holding [SAVE] and tapping [16], the last white key, opens SONG directly from TRACKS or the sequencer. Release [SAVE]. Only a fresh [OCT+] on the stopped SONG screen signals readiness. Capture it before the stock load confirmation. On other pages and while playing, leave the learner's octave controls available. This exercise offers neither hints nor a demonstration to the learner. The robot is a test performer.

On SONG, tapping SAVE while stopped persists the playing order. Saving the current working section at step 10 is optional. If it was already saved, tap [OCT+] to go on. This leaves every saved section alone. To save changes, tap [HOME], hold [SAVE], and tap just the white key for the intended section: [5] for A, [6] for B, [7] for C or [8] for D. If SLOOP shows its save message (for example, AGAIN: A), keep holding [SAVE] and tap that same key within three seconds only if you want to replace that section. Release [SAVE] and tap [OCT+] when ready. The learner judges the result and can return to the goal card for another pass. To keep a separate file including all four sections and the order, use Song & sections → Export this song in the editor.

[Native song controls](../firmware/GUIDE.md#14-song-mode-sections-chains-songs) · [Original lesson](https://github.com/davydegravy/teachie-beachie-fm1/blob/4161ce105278a488a879e7eae73b8170327b51e3/tutorial/lessons/30-the-final-test.md)
