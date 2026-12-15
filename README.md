# TATER for SLOOP 2.8.5

**T**utorial **A**uthoring **T**oolkit and **E**xecution **R**untime

## What is TATER?

[TATER](https://github.com/davydegravy/tater-fm1) is an open-source framework for creating, sharing, and taking interactive music lessons directly on the M-VAVE FM-1. TATER for SLOOP 2.8.5 is a version of SLOOP with the TATER lesson player built in, along with tools for creating and distributing lessons for it.

TATER lessons run within the firmware itself, on the FM-1. Lessons can display instructions alongside SLOOP's interface, light up buttons and keys, guide knob adjustments, and provide feedback based on what you're doing. TATER knows when you've pressed a button, adjusted a knob, or successfully completed a step.

Lessons can also include music. You could start with a beat or a partially finished song, learn how it was put together, jam along with it, or add your own parts. The [lesson authoring guide](port/CREATE-A-LESSON.md#use-music-in-a-lesson) explains how to use music in a lesson, including what is involved in preparing a custom score.

When the lesson is over, you can keep playing, experiment with what you've learned, and make something of your own.

## Take a lesson

Install TATER for SLOOP 2.8.5, then add compatible lessons over USB without reflashing. A lesson that requires new runtime features may need a firmware update. Unplug your FM-1 and take your lessons wherever you go.

The [lesson catalog](https://davydegravy.github.io/tater-sloop2/webapp/installer/#lesson-catalog) has three independent packs by **Davy DeGravy**. Choose one in step 2.

- [**Learn How to Make a Song**](https://davydegravy.github.io/tater-sloop2/webapp/installer/?pack=make-a-song#tater-course) covers beats, bass lines, chords, effects and arranging in 30 English lessons. [Teachie Beachie sources](lessons/)
- [**One Step Early**](https://davydegravy.github.io/tater-sloop2/webapp/installer/?pack=one-step-early#tater-course) is a single lesson from a video walkthrough. Build a 96 BPM hip-hop beat or jam on flute over the finished loop. [Lesson and backing loop](lessons/one-step-early/)
- [**Crée ton premier morceau**](https://davydegravy.github.io/tater-sloop2/webapp/installer/?pack=make-a-song-fr#tater-course) propose les 30 leçons de Teachie Beachie en français. Les menus du FM-1 et les noms des réglages restent en anglais. L’envoi remplace les leçons et remet ta progression à zéro. [Sources en français](lessons/fr/)

[Install TATER for SLOOP 2.8.5 and add lessons](port/INSTALL-PAGE.md)

**Save your music first.** Starting some lessons can replace your working loop, saved sections and their order. Use **Song & sections → Export this song** in the SLOOP editor to save music you want to keep. Before changing firmware, follow the [backup and recovery instructions](port/INSTALL-PAGE.md#firmware-and-course). The FM-1 keeps one active lesson pack at a time; sending another replaces the previous lessons and resets their saved position.

## Make a lesson. Please.

I'd love to see people contribute tutorials, walkthroughs, and lessons on specific firmware features.

But I'm equally interested in vibe sessions. I really like watching people on YouTube make music on their FM-1s. It would be even better if I could have that same experience while twiddling knobs and pressing keys on my own FM-1.

New users can learn a lot about a firmware and about making music simply by following along with a more experienced musician doing their thing.

You don't need to be a teacher or a programmer. TATER is designed to work with AI coding assistants like Claude Code and Codex to make creating and sharing lessons as easy as possible.

[Make a lesson for SLOOP](port/CREATE-A-LESSON.md)

You can share a single lesson or a whole course. Use **Share your lesson** on the installer page to submit your work for inclusion in the lesson catalog.

## Turn a video into an interactive lesson

Making a TATER lesson can be as simple as recording a quick video and exporting your music.

1. Make some music on your FM-1 and record a video, talking through what you're doing.
2. Export your music from your FM-1.
3. Give both files to Claude Code or Codex and ask it to create a TATER lesson.

Using TATER's authoring tools, your coding assistant can transcribe your narration, analyze the video, incorporate your music, write the lesson, add hints and test it in an emulator.

You can then try the lesson on your FM-1, ask your assistant to make any changes, and share it with others.

You don't need to prepare a script, make a formal tutorial or know how to program. Just make music and talk through what you're doing.

You don't even need to upload your video to YouTube. TATER includes tools for transcribing and processing videos locally.

This workflow has been tested with TATER for SLOOP 2.8.5. The video-authoring tools are available on the `feature/lesson-authoring` branch. [Make a lesson from a video](https://github.com/davydegravy/tater-sloop2/blob/feature/lesson-authoring/port/AUTHORING.md).

## Do you make YouTube videos?

You can make an interactive companion lesson for your videos and put an installation link right in the description.

Your viewers can watch you make something, then pick up their FM-1 and learn how to make it themselves.

Your lesson can include your name, credits and a short address for your original video on the FM-1. The installer can display clickable links to your videos and YouTube channel.

## Under the potato

For those interested in how it all works:

- [Installation, recovery and lesson publishing](port/INSTALL-PAGE.md)
- [Writing lessons for SLOOP](port/CREATE-A-LESSON.md)
- [Supported lesson commands](port/WORDS.md)
- [Author credits and video links](port/CREATE-A-LESSON.md#add-a-credits-page)
- [Firmware integration](port/README.md)
- [Test results](port/COURSE-RESULTS.md)
- [Build workflow](.github/workflows/sloop-fit.yml)
- [Instructions for AI coding assistants](AGENTS.md)

### Using the lesson player

On the title screen, press **[OCT−] Just play** to open SLOOP or **[OCT+] Start lesson** to see the lesson overview. **Begin** opens the card for the last lesson you started. Choose **Lessons** to browse the list, turn **[SELECT]** to pick a lesson, then choose **Begin** to start playing.

TATER keeps all 14 panel button labels lit on the welcome screen, lesson cards and instruction strips. When a lesson points to a button, it flashes at full brightness above the steady backlight. **Just play** uses your saved SLOOP **LIGHTS** setting. If you have no saved setting, it starts at **HIGH**. Your piano-key **KEYS** setting stays the same.

During a lesson, hold **[OCT−]** and **[OCT+]** together for about 1½ seconds to return to its opening card. After each lesson, **Replay** starts it again and **Next** opens the next lesson's card. After the last lesson, **Next** returns to the title.

### Packing lessons

To pack your own lesson, run this command from the repository root, replacing the paths with your own:

```sh
python3 port/pack_course.py my-course/first-key.tater my-course/01-my-lesson.md
```

See the [lesson authoring guide](port/CREATE-A-LESSON.md) for a complete example, testing and transfer instructions. The GitHub Actions build produces the firmware, its matching example course and the install site.

## License and credit

TATER for SLOOP 2.8.5 is built on [SLOOP 2.8.5](https://github.com/isod89/sloop-fm1/tree/v2.8.5) by the SLOOP project, which is built on [Felucca](https://github.com/hugelton/Felucca). The player and tools come from [TATER](https://github.com/davydegravy/tater-fm1), which grew out of [Teachie Beachie](https://github.com/davydegravy/teachie-beachie-fm1) on SLOOP 3.

SLOOP's firmware code is GPL-3.0-only. Its fonts, sounds, artwork and SDK components carry their own notices. TATER and Teachie Beachie also carry the GPL. [License](LICENSE) · [SLOOP's licensing and credits](https://github.com/isod89/sloop-fm1/blob/v2.8.5/LICENSING.md)

TATER for SLOOP is an independent project, unaffiliated with M-VAVE or the upstream firmware projects.

Long live the potato.
