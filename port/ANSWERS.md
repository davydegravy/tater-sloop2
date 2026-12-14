# Integration decisions for SLOOP 2.8.5

| Decision | Reason and implementation |
| --- | --- |
| Pin upstream SLOOP 2.8.5 | [Upstream source](https://github.com/isod89/sloop-fm1/tree/bac9c05ea7627449405aa10e48da21d75b6c8c56) is a submodule at `bac9c05ea7627449405aa10e48da21d75b6c8c56`. [The build script](prepare-fit.sh) applies the fit to a build checkout. Keep upstream licence, attribution and recovery paths. |
| Preserve stock features and user instruments | Measure application flash and each RAM region. Compress stock artwork losslessly. Keep the application reserve and use a compatible existing lesson slot or an empty sample slot. If no safe slot is available, stop. [Storage decisions and budgets](ROOM.md) |
| Keep lessons replaceable without reflashing | Store one active pack. Sending a replacement resets the lesson selection. The selected lesson is remembered across normal restarts. A backup restored with SLOOP's editor can require resending the pack. |
| Permit setups that teach with music | Explain when a lesson will replace the working loop, sections A–D or their order. Export the owner's music first. A beginner's lesson can simply watch ordinary panel actions without changing the song in a setup. |
| Separate firmware, lesson and publishing work | A contributor can share one lesson or a course, with optional author and video credits. A [narrated performance and exported song](AUTHORING.md) can become a lesson using the same player. The included course uses a four-track example arrangement. It is one possible use of the player. [Authoring](CREATE-A-LESSON.md) |
| Test in stages | The linked target, emulator, simulated MIDI installer and physical FM-1 answer different questions. [Course results](COURSE-RESULTS.md) and [hardware precautions](HARDWARE-TRIAL.md) explain the evidence and the remaining checks. |

The [first-test record](../docs/first-test/QUESTIONS-BEFORE-STARTING.md) preserves the original scope. It does not authorize publishing or writing to a device.
