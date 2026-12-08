# TATER for SLOOP 2.8.5

TATER brings the 30 Teachie Beachie lessons to an M-VAVE FM-1 running SLOOP 2.8.5. Play the instrument while its screen shows the next instruction and its keys light up. The course includes the four-track version of HOUSE ONE.

[Install the firmware and send the course](https://davydegravy.github.io/tater-sloop2/webapp/installer/) · [Lesson list and emulator results](port/COURSE-PORT.md)

On the title screen, press **OCT+** for the lessons. Turn **SELECT** to choose a lesson and press **OCT+** to begin. **KNOB1** switches between the beginner and experienced routes. Press **OCT−** at the title or lesson list to play ordinary SLOOP. During a lesson, hold both octave buttons for about 1½ seconds to return to the list. Next time you switch on, the list opens at the last lesson you started.

Starting a lesson can replace the working loop, sections A–D and their order. To keep a song, open **Song & sections → Export this song** in the SLOOP editor first. The install page also lets you resend the lessons after an editor restore. [SLOOP editor](https://davydegravy.github.io/tater-sloop2/webapp/editor/)

To rebuild just the course after editing a lesson, run `python3 -B port/pack_course.py build/tater-sloop-2.8.5.tater`. The GitHub Actions fitted build produces the firmware, its matching course and the install site. [Authoring instructions](port/WORDS.md) · [Build workflow](.github/workflows/sloop-fit.yml)

## Source and credit

The instrument is SLOOP 2.8.5 by the SLOOP project, built on Felucca. The player and tools come from TATER.
The course and original player come from Teachie Beachie on SLOOP 3. This is an independent fit.
[SLOOP 2.8.5](https://github.com/isod89/sloop-fm1/tree/v2.8.5) ·
[Felucca](https://github.com/hugelton/Felucca) · [TATER](https://github.com/davydegravy/tater-fm1) ·
[Teachie Beachie](https://github.com/davydegravy/teachie-beachie-fm1)

SLOOP's firmware code is GPL-3.0-only. Its fonts, sounds, artwork and SDK components carry their own notices.
TATER and Teachie Beachie also carry the GPL. [License](LICENSE) ·
[SLOOP's licensing and credits](https://github.com/isod89/sloop-fm1/blob/v2.8.5/LICENSING.md)
