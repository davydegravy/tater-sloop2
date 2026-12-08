# The NOTE dial on TATER for SLOOP 2.8.5

The same firmware runs all 23 steps of **Hello** and the **box-4 piano-roll exercise from lesson 8** on the simulated FM-1. The dial exercise runs with the instrument leading itself or the computer leading. Both passed with SLOOP's saved STEP ADVANCE preference on and off. The full eighth lesson and the physical trial are still ahead. [Hello screens and music](HELLO-RESULTS.md) · [Test lesson source](fixtures/02-note-dial.md)

![Six actual FM-1 emulator screens approaching box 4, turning past it, returning, and playing a bass note](evidence/note-dial/overview.png)

| What the learner does | What SLOOP and the lesson do |
| --- | --- |
| Turn toward box 4 | The frame fills from the left using the number shown under NOTE. Turning through different pitches in the same chord leaves the number and fill in place. |
| Reach 4, then wait | The frame fills completely. The third white key blinks while the box is empty. The prompt keeps waiting. |
| Turn past 4 | The key light goes out. The fill switches to the right, shrinks as the learner moves farther away, and grows again on the return. |
| Write a bass note in box 4 | SLOOP records the note. With advance off, NOTE stays at 4. With advance on, it moves to 5. The lesson recognizes the written note either way. Writing in box 5 alone or extending a tied note across box 4 leaves the prompt waiting. |
| Turn to NOTE 2 on the final prompt | This prompt asks only for a number. It finishes at 2 with no new note. |

The combined pack puts the short exercise immediately after Hello for the hardware trial. The learner presses **Next lesson** after Hello. The pack remembers that selection after a restart. The exercise prepares one bar of HOUSE ONE, empties bass, mutes lead and chords, and leaves the drums playing when the learner starts the transport. The complete four sections and their order are still available. [Standalone runs and stock data](evidence/note-dial/README.md) · [Computer-led runs](evidence/note-dial/host.md)

The hardware trial led to a clearer final prompt. Its strip now sits at the bottom so the **NOTE** heading and its **2/16** readout are fully visible. The figure above records the original trial. [Updated final screen](evidence/title-screen/note-readout.png) · [Updated build](https://github.com/davydegravy/tater-sloop2/actions/runs/48157318905)

## What was verified

- Screenshots and panel light measurements came from the emulator. The stock NOTE numbers and written note starts were checked separately. The 8,400 pixels of the resting box-4 strip match the original lesson artwork. All 56 sampled emulator strips matched the expected fill for the displayed value. [Display comparison](evidence/note-dial/presentation.md)
- The separate five-step control pack and the original Hello-only pack both completed in both modes on this firmware. Existing screenshots matched pixel for pixel. Incompatible firmware refused the new combined pack before touching the course slot. [Older courses](evidence/note-dial/legacy.md) · [Format and transfer checks](evidence/note-dial/formats.md)
- The application uses 578,704 bytes and has **2,860 bytes free**. The combined course is 21,443 bytes and includes the song, lesson font and progress area. [Room measurements](ROOM.md) · [Tested build](https://github.com/davydegravy/tater-sloop2/actions/runs/47991394371) · [Repeat build with identical firmware and course files](https://github.com/davydegravy/tater-sloop2/actions/runs/47991781938)

The next milestone is one physical installation covering both Hello and the dial. Before that trial, identify the firmware currently on the instrument, take a fresh whole-flash and music backup, and verify the way back to that firmware. The owner authorizes the installation separately. [First hardware trial](HARDWARE-TRIAL.md)
