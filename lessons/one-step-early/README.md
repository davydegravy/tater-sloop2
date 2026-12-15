# One Step Early

Lesson and music by **Davy DeGravy** for TATER for SLOOP 2.8.5. This standalone lesson follows Davy’s FM-1 video walkthrough. It uses SLOOP’s built-in 808 kit, Funk Bass, Rhodes and LoFi Flute.

[Choose One Step Early in the installer](https://davydegravy.github.io/tater-sloop2/webapp/installer/?pack=one-step-early#tater-course) · [Editable lesson](01-one-step-early.md) · [Backing loop](backing.sloopsong) · [Lesson pack](../../port/installer/packs/one-step-early.tater)

Sending the pack replaces your installed lessons and resets your progress. Export any music you want to keep before starting. **Load** replaces your working loop, sections A–D and their order. **Keep song** goes straight to the closing card and leaves your music alone.

Listen to the finished groove. After you stop it, choose **Build** to make the beat step by step or **Jam** to play flute over the backing. In Build, listen for the change when you move the kick from step 9 to step 8 and leave the bass in place.

## Rebuild from the source

Use the [lesson-authoring tools](https://github.com/davydegravy/tater-sloop2/tree/15c40779564a8020bd34ddc3ac52ca5ab71cbcb7) for the exported song. From that checkout, set `DIR` to the absolute path of this lesson folder in the main checkout, then run the following commands.

```sh
mkdir -p build
python3 -B port/pack_course.py --song "$DIR/backing.sloopsong" --song-source loop build/one-step-early.tater "$DIR/01-one-step-early.md"
python3 -B port/inspect_song.py "$DIR/backing.sloopsong" --source loop --verify build/one-step-early.tater
```

The backing file contains just the working loop. The pack uses copies of it for sections A–D. [Verification on the released firmware](../../port/COURSE-RESULTS.md#one-step-early)
