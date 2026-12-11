# Historical reference for SLOOP 3.4.2

A copy taken on 2026-12-07 from `davydegravy/teachie-beachie-fm1` at commit `4161ce1` (Teachie Beachie 0.2 on SLOOP
3.4.2). It preserves the player and authoring behavior from which TATER grew. Keep the snapshot unchanged. It contains only part of the original firmware. For new SLOOP 2.8.5 lessons, use the [authoring guide](../port/CREATE-A-LESSON.md).

GPL-3.0-only. Teachie Beachie is built on SLOOP 3 by the SLOOP project (`isod89/sloop3-fm1`); the patch below holds
lines of SLOOP's own files around each change.

All paths in this table are relative to the [SLOOP 3.4.2 snapshot](teachie-beachie-sloop3/). The files describe that implementation. For authoring and fitting today, use [Writing lessons](../docs/LESSONS.md) and [Fitting TATER](../docs/FITTING.md).

| Reference files | What they record |
| --- | --- |
| [Integration notes](teachie-beachie-sloop3/TEACHIE-BEACHIE.md) and [firmware patch](teachie-beachie-sloop3/changes-to-sloop-3.4.2.patch) | Changes to SLOOP 3.4.2, display hooks, panel settings, flash tradeoffs and upstream credits. |
| [Course interpreter](teachie-beachie-sloop3/fw/course.inc) and [format definitions](teachie-beachie-sloop3/app/tp_course.h) | The original standalone lesson implementation and firmware-specific teaching vocabulary. |
| [Tools](teachie-beachie-sloop3/tools/), [host interpreter](teachie-beachie-sloop3/tutorial/tp/) and [browser code](teachie-beachie-sloop3/web/) | Original course packing, font generation, memory measurement, USB and installation. Use the target fit’s tooling for a current build. |
| [Lesson format and two examples](teachie-beachie-sloop3/tutorial/lessons/), [tutoring notes](teachie-beachie-sloop3/tutorial/AI.md) and [regression checks](teachie-beachie-sloop3/tutorial/upgrade/) | Reference lesson syntax and tested interactions on SLOOP 3. |

The [original SLOOP 3 course](https://github.com/davydegravy/teachie-beachie-fm1/tree/4161ce105278a488a879e7eae73b8170327b51e3/tutorial) contains the remaining lessons and song. Source, license and font notices in the snapshot stay with it.

The snapshot includes two example lessons. Links inside the historical lesson index point to other lessons and screenshots that live in the [complete source at the recorded revision](https://github.com/davydegravy/teachie-beachie-fm1/tree/4161ce105278a488a879e7eae73b8170327b51e3/tutorial/lessons).
