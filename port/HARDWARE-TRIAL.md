# First FM-1 trial

**One install covers Hello and the piano-roll NOTE exercise from lesson 8.** The physical trial checks the screen, lights, sound and a real power cycle.

## Before connecting

1. **You identify the instrument.** Power up normally. Read the firmware title and version on the unit, including any private build, before the assistant reads or controls it. A Mac can keep an old MIDI port name. Record the firmware and whether this is an original or newer unit in the private `LOCAL.md`.
2. **The assistant verifies the candidate.** Match `tater-sloop-2.8.5.fwsc` and `hello-and-note-dial.tater` to the accepted build's `SHA256SUMS`. Check the running firmware's directions for switching to another custom firmware and which installer accepts this file on this loader.
3. **Back up the whole flash and your music.** With your permission, the assistant can run the computer-side backup. You connect the USB data cable and operate the unit. Read a fresh whole flash from this FM-1, check its length against the detected capacity and record its SHA-256. Also export your music using the running firmware's own method and check the export opens. Keep the files and their locations private.
4. **Verify the return trip.** Record the tried recovery mode, tool, previous firmware and music restore procedure in `LOCAL.md`. Check that this route remains available from the candidate. An untried route needs its own owner-authorised recovery check first. A SLOOP editor song restores the working loop, sections A–D and their order. Firmware recovery needs the whole-flash backup and matching recovery tools. [Hardware rules](../docs/FITTING.md#on-the-real-fm-1)

## Install only on your explicit request

**The original unit previously used m-bootloader 2.4.** Its entry was to hold [PLAY] while switching on, then choose **MIDI MODE**. Confirm that the unit still shows this loader. It expects the uploader to remove 20 package marker bytes. A raw `.fwsc` sent directly returns “bad package”.

**The candidate passed the local sender’s offline check.** The stock SLOOP uploader expects its own update loader. The Teachie Beachie page selects its own firmware. The file-selecting sender verified the trial package’s header, entry table, flash bounds, unit key and payload checksums. It removes the 20 markers from the 610,076-byte package, leaving 610,056 bytes for the loader. This check ran without MIDI. The tester confirmed installing the first TATER image on the original FM-1. Recovery to its preceding firmware and installation of the revised title image still need physical verification. Once the fresh backups and return path are verified, you ask for the install and personally press Install or confirm the transfer in the chosen sender. [Original trial hashes](evidence/note-dial/README.md) · [Updated title-screen firmware](ROOM.md#simplified-title-and-completion-cards) · [Tagged SLOOP installer](../firmware/tools/fm1_install.py)

After restart, the title reads **Tater** above **for Sloop 2.85**. Press [OCT+] for **Start lesson**, or use [OCT−] to go straight to SLOOP. With your permission the assistant can send the matching course. The sender prefers empty USR2 for a new course. When all slots hold other material, you choose what to free. **Starting either lesson replaces your working loop and saved sections A–D.** Unplug USB for the standalone trial. [Course sender](send_course.py)

## At the instrument

| You do this | Watch or listen for this |
| --- | --- |
| Press [OCT+] for **Start lesson**. Follow Hello through the melody game. | The marked controls and blinking lights agree. During the four-bar [PLAY] step, listen to the drum balance and for sound breaking up while the screen changes. Check the fast run, too. |
| At **Lesson complete**, press [OCT+] for **Next lesson**. Tap [SEQ]. Play and release the third white key. | TRACKS starts on bass. NOTES opens at 1/16. With STEP ADVANCE ON, release moves NOTE to 2. With it OFF, NOTE stays at 1. Use your existing setting. |
| Turn [KNOB1] to 4 and wait without playing. Turn past 4, then come back. | At 4 the frame fills and the third white key blinks. Past 4 the fill switches sides and the key stops blinking. At 4 again the full frame and blink return. The instruction still waits. |
| Press the third white key at 4. Follow the bottom prompt. Turn [KNOB1] until the left-hand NOTE column reads **2/16**. | Writing the note clears the box-4 instruction. The last turn completes the exercise without playing a key. If the dial skips straight from 3 to 1, check the LEN column at 1/16. Turn [KNOB3] until LEN reads 1 STEP, then turn [KNOB1] one click right. |
| Choose **Just play**, switch the FM-1 fully off and power it up without USB. Press [OCT+] for **Start lesson**. | From the welcome screen, it reopens the NOTE exercise at its beginning. Its first instruction asks for [SEQ]. |

**Record each panel separately.** Compare the lesson paper, text, frame fill and four track colours with that unit's known-good display at the same brightness. On the original unit, record readability and colour separation. On the newer unit, also check for washed-out colours. Its result stays pending until tried on that panel. The tagged LCD driver leaves voltage and gamma at panel defaults. [LCD startup](../firmware/firmware/src/lcd.c) · [Newer-panel issue](../docs/first-test/SLOOP-2.8.5.md)

The assistant can record your words with the exact prompt and compare them with the emulator. If you request rollback, use the verified private recovery route and check that your original music opens. Within SLOOP, stop playback before restoring a song. After a SLOOP editor backup restore you may need to send the pack and select the lesson again. [Hello screens and sound](HELLO-RESULTS.md) · [Song recovery](evidence/hello/host.md)
