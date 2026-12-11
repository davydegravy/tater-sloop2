# Hardware and storage constraints

For SLOOP 2.8.5, use the [measured budgets and slot layout](../port/ROOM.md). The SLOOP 3 example at the end describes a different firmware.

Integrating TATER requires application flash, RAM and persistent lesson storage. Some firmware can accommodate the player without removing features. Measure the target first. Any feature removal requires the contributor's approval.

<a name="the-three-rooms"></a>
## Hardware and storage capacity

| Resource | What the player needs | How to measure available capacity |
|---|---|---|
| **Application flash** | The target application and any embedded assets. Linker and package overheads vary by target. | Compare the same sections in unchanged and fitted builds. Separate the boot stub, application and package padding. |
| **RAM** | Static state, render and transfer buffers, and any reserved pool headroom. | Inspect ordinary RAM, RAM-resident code, NOINIT and buffer pools separately. Free bytes in one may be unusable in another. |
| **Lesson storage** | The full validated payload, its font and resources, headers and independently writable progress. | Measure real packs. Check erase-sector boundaries, user content, redundant object copies, reset and updater behavior. |

Measure pack and progress storage separately. For sample-backed storage, refuse slots with personal sounds or kits. For a reserved flash region, check the entire address range against stock objects, redundant copies, updater scanning and erase paths. Reject layouts that can be mistaken for an updater record. Verify that interrupted transfers and progress writes cannot touch adjacent data.

Measure all three on the firmware **built unchanged**, before any of TATER is in it. Write the numbers into
`port/ROOM.md`. Leave a margin rather than filling application flash to the last byte. Future firmware updates may need more space. Ask for at least 1 KB spare after the integration.

**Estimating application flash from a package before building.** As a target-specific example, for the pinned SLOOP 2.8.5 package the application sits in a slot of
581,564 bytes, filled up with `FF`. Reading a `.fwsc` package back gives the image's size: take out the 20 marker
bytes (byte 47 of each of the first 20 blocks of 48), find `flash.bin` at `0x400`, undo the SFC cipher on the area
from `0x4000` with the chip key, take the slot at `0x120`, drop the `FF` at its end. Check this against the
firmware's own packaging tool before trusting it for another firmware.

<a name="finding-what-could-go"></a>
## Identifying optional features

Look for parts that are **whole** (they come out with one switch), **not needed by a lesson**, and **big enough to
matter**. Start from the linker's map, sorted by size, grouped by source file. The usual candidates:

- a visualiser, a screen saver, a start-up animation;
- an importer that brings things over from an older version at the first start;
- a demo song or demo data built into the code;
- a second language;
- a developer's console, or a test mode;
- a game or an extra hidden behind a button;
- sounds, engines or kits few people use. Be careful here: this is the instrument itself.

For each candidate, **measure, do not guess:** build the firmware without it and compare the sizes.

Leave a part out with a compile switch (`TATER_NO_VISUALIZER`) around the firmware's own code, which stays in place.
The firmware's next version then merges cleanly, and the choice can be undone by removing the switch. Mark each place
with a comment that says `TATER` and what it is for.

## How to ask

For coding assistants proposing feature removals: show one table, then ask one question. Everything in the table is in the person's words for the thing, as the FM-1
shows it, not the name of a source file.

**Illustrative example only.** The figures are not current requirements or measurements for your target. Use the results of your own builds.

```
The lessons need about 9,000 bytes of room. This firmware has 9,744 free, so it fits with about 700 to spare.
That is too tight: I would like 1,000 spare at least. Here is what could be left out:

| What | Room it gives back | What you and a learner lose |
|---|---|---|
| The visualiser (HOME on the main screen) | 6,200 | The moving picture. HOME then does nothing there. |
| The start-up animation | 1,100 | The logo no longer draws itself in; it just appears. |
| The demo song | 3,400 | A new FM-1 starts empty. The lessons bring their own song. |

I would leave out the start-up animation: it is the smallest loss and it is enough. Which would you like?
```

Rules for the asking:

- **Say first whether anything must go at all.** If there is room, say so and ask nothing.
- **Say what is lost in terms of the instrument,** one plain sentence each. If a lesson might have wanted the part
  (a lesson about the visualiser), say that too.
- **Recommend the smallest loss that is enough,** and say why.
- **"Nothing" is an answer.** Then offer what fits in the room there is: level 1 alone, or fewer words at level 3. If
  even that does not fit, say that this firmware cannot take TATER as it is, and stop.
- **Never leave out more than was agreed.** If the room runs out again later, come back and ask again with new
  numbers.
- **Never remove something to save yourself work.** Room is the only reason.

## Writing it down

`port/ROOM.md` holds, with dates:

1. the application flash, RAM and storage capacity measured on the unchanged firmware, and how they were measured;
2. the table that was shown;
3. the person's choice, in their words;
4. each switch, the files it touches, and the measured capacity after the change;
5. the final resource usage after integrating the player.

Document removed features in the integration's README and installation instructions so users know what is different from the upstream firmware.

<a name="what-teachie-beachie-left-out-of-sloop-3"></a>
## Historical example: SLOOP 3.4.2

As an example, from `reference/teachie-beachie-sloop3/TEACHIE-BEACHIE.md`: SLOOP's visualiser (`TP_VISUALIZER`), what
SLOOP 3 brings over from SLOOP 2.8 at its first start (`TP_SLOOP28_PROJECT`, `TP_SLOOP28_DATA`), and the start
screen's animation (`TP_SPLASH_MOVES`). After all of it, 2,672 bytes of code room were free, where SLOOP's own 3.4.2
had 1,912. The lessons, their font and the start picture are not in the code room at all: they sit in a sample slot.
