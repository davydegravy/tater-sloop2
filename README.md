# TATER for SLOOP 2.8.5

TATER is an open-source framework for writing interactive lessons and playing them directly on the M-VAVE FM-1. This build is for SLOOP 2.8.5. The first course, **Learn How to Make a Song**, takes you from a drum beat to a finished song in 30 lessons.

[Install TATER for SLOOP 2.8.5](https://davydegravy.github.io/tater-sloop2/webapp/installer/) · [Write your first lesson](port/CREATE-A-LESSON.md) · [Share a lesson](https://davydegravy.github.io/tater-sloop2/webapp/installer/#create-lessons)

On the title screen, press **[OCT−] Just play** to open SLOOP or **[OCT+] Start lesson** to see the course overview. **Begin** opens the card for the last lesson you started. Choose **Lessons** to browse the list, turn **[SELECT]** to pick a lesson, then choose **Begin** to start playing.

TATER keeps all 14 panel button labels lit on the welcome screen, lesson cards and instruction strips. When a lesson points to a button, it flashes at full brightness above the steady backlight. **Just play** uses your saved SLOOP **LIGHTS** setting. If you have no saved setting, it starts at **HIGH**. Your piano-key **KEYS** setting stays the same.

During a lesson, hold **[OCT−]** and **[OCT+]** together for about 1½ seconds to return to its opening card. After each lesson, **Replay** starts it again and **Next** opens the next lesson’s card. After the last lesson, **Next** shows “That was the last lesson.” for a moment, then returns to the title.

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
