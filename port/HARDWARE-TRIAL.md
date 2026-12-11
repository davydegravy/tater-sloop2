# Testing on an FM-1

Firmware installation and selected lessons have been tried on a physical FM-1 during development. The recorded all-30 playthrough was on the emulator. There is no claim here that all steps in the current pack, USB recovery, or both supported flash variants have passed on physical units.

Use the [current course checks](COURSE-RESULTS.md#try-it-on-a-real-fm-1) after installing the firmware and sending its matching lessons. They cover the lesson picker, the drum grid, the piano roll, saving a section and returning to the course after a restart.

The [install guide](INSTALL-PAGE.md) describes the two update modes and saving your work before you start. The [recovery guide](../docs/FITTING.md#on-the-real-fm-1) covers backing up the instrument and returning to the previous firmware.

For another trial, record the exact firmware build, pack digest, hardware variant if known, starting song and actions tested. Use a disposable song after exporting anything you want to keep. Check readable strips and button lights, playback timing and sound, a wrong and a correct input, exit to normal play, and selection after a power cycle. Check any intended change to a loop or saved section against the lesson's promise. Preserve a full flash backup and tested recovery route before flashing.

Keep raw observations in the ignored `port/HARDWARE-TEST-NOTES.md` and personal captures under ignored `build/`. Only a concise result tied to the tested revision belongs in a shared report.
