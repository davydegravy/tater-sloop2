# Writing lessons

Open this repository in Claude Code, Codex or another coding assistant. You can start with a narrated video, an exported song, a description of a technique or a Markdown file. A tutorial, walkthrough, exercise or vibe session can stand on its own.

## Make a lesson from a video

> Here’s my narrated SLOOP session and the song I exported. Let the learner hear my loop, build the rhythm one step at a time and then improvise over it. Use my sounds. Check the result against my export and show me the screens before we install it.

Follow [Make a lesson with a coding assistant](../port/AUTHORING.md) to record your session, export the working loop or saved sections and choose how closely to review the video. You can supply captions or have the assistant transcribe locally. Narration is required for the video route. You can make a lesson without a video or a song export.

The assistant writes the same editable steps you can write yourself. [Make your first lesson](../port/CREATE-A-LESSON.md) includes a one-key example and [a lesson that plays your own loop](../port/CREATE-A-LESSON.md#use-music-in-a-lesson). Use the [SLOOP vocabulary](../port/WORDS.md) to check which gestures and musical results the player recognizes. Supported changes need only a new pack.

## A lesson file

Save this as `01-one-key.md`. This three-step example uses ordinary card and key-tap instructions.

```markdown
# Lesson 1: Play one key

## Steps

1. **Card:** Play one key.
   - **OCT+:** Start
2. **Card:** Tap [5], the fifth white key.
   - **Do:** tap C4
3. **Card:** You played the fifth key.
   - **OCT+:** Done
```

Start with `# Lesson 1: Title`, a `## Steps` heading and consecutively numbered steps. A full card can introduce an idea or provide instructions. A strip leaves the instrument visible while the learner acts. In display text, put a printed control in brackets, such as `[5]`, `[BLACK 2]` or `[KNOB2]`. Separate lines with ` / ` and paragraphs with ` // `. Keep steps short and let the SLOOP packer check the actual font width, wrapping and space for choices.

A **Do** names an action. **Until** can require a result the instrument can observe. A lesson about turning a knob might check the displayed value. A lesson about playing a chord might wait for the right notes and for the learner to release the key. Check [SLOOP lesson words](../port/WORDS.md) for when a state check is enough and when the learner must perform a fresh gesture. Metadata and author notes outside Steps are separate from screen text.

Use `Strip`, `Strip top` or `Strip corner` to leave part of the instrument’s screen visible. Other optional features include `Setup`, `Wait`, `Big`, `Reply`, `Play` and `Echo`, branching answers, quizzes, hints and demonstrations. Follow the [SLOOP vocabulary](../port/WORDS.md) for phrases, music resources, gestures and checks. A setup can load accompaniment and leave a part open for the learner. Explain any setup that can overwrite the current song or saved sections. Use the [credits sidecar](../port/CREATE-A-LESSON.md#add-a-credits-page) if an author name or video should appear on the FM-1. A link in an author note alone does not create a device card.

## Pack, test and install

With `01-one-key.md` saved in the repository root, build a playable pack from there. This command runs offline and does not touch the FM-1.

```sh
mkdir -p build
python3 -B port/pack_course.py build/one-key.tater 01-one-key.md
```

Pass additional Markdown files in lesson order to build a course. Omitting all sources selects the supplied 30 lessons. The [SLOOP author guide](../port/CREATE-A-LESSON.md) explains music resources, optional credits and USB transfer. For an imported song, [verify the backing](../port/AUTHORING.md#write-and-pack) and [check the sound and screens](../port/AUTHORING.md#review-in-an-emulator) before trying the pack on hardware. Check a [collection](../port/CREATE-A-LESSON.md#combine-lessons-from-several-creators) again after combining it.

1. Pack locally. Review the rendered prompts on the target display or emulator, including held controls and space for answers. Check that the visible part of the native screen shows what the learner needs.
2. Play the lesson from the pack. Try a wrong input, then the correct one. Check that it advances, releases sounding notes, finishes, and exits to normal play. For computer-led lessons, test the same pack using the SLOOP MIDI sender’s `lead` command.
3. With the owner’s permission, install matching fitted firmware if needed, using the [SLOOP installation and backup instructions](../port/INSTALL-PAGE.md#firmware-and-course). With that firmware running normally, send the pack using its sender. Firmware installation and pack transfer are separate operations. On this fit, sending even a single lesson replaces the active pack and resets the selected lesson to 1. Keep the previous pack if you want to restore its lessons. An interrupted replacement may require resending the whole pack.
4. With the owner’s approval, try on hardware and report what was actually tested. Keep raw observations in ignored `port/HARDWARE-TEST-NOTES.md` and attachments under `build/`.

## What makes a lesson good

These are practical suggestions for making lessons easy to follow, not rules about what a lesson must teach. A guided jam can be as useful as a structured tutorial.

- **Keep instructions short and clear.** Use natural sentences and the control labels shown on the firmware. Keep each prompt focused on what the learner needs to do next.
- **Name a button as the FM-1 prints it.** Count keys from the left: `[5]` is the fifth white key, `[BLACK 2]` the
  second black key.
- **Make actions and hints specific.** Name the controls and targets clearly so the learner does not need to remember an earlier prompt.
- **Guide knob adjustments.** Give the direction when a particular movement matters; for value-based steps, make the target value clear.
- **A strip never covers what it points at.** When a strip names something on the screen, look at the picture: put
  the strip at the top if the thing is at the bottom.
- **Use a result check when the result is the lesson.** If the learner is practicing a particular gesture, say so and use a check that requires it.
- **Make the change one that can be heard.** One click of a knob often changes nothing anyone can hear.
- **Use music as part of the lesson.** A lesson may guide someone through recreating a jam, provide accompaniment, or leave parts open for experimentation. When an exercise is about making a particular part, give the learner the opportunity to make it.
- **Follow the firmware's own way** of doing a thing first; where it has several, the easiest one for the learner.
- Keep learner and tester details out of lesson sources. Use only the author’s chosen public details in optional credits.

## When a lesson needs a new word

Each firmware integration has a set of supported lesson commands, including its available state checks and setup operations.

If a step needs a check or a setup that is not in `port/WORDS.md`, do not invent it in the lesson. First look for an existing supported dial, page, movement or musical check in that fit’s vocabulary. If there is none, stop and tell
the person: adding an unsupported command can require a runtime change ([firmware hooks](HOOKS.md), level 3), additional memory, and a compatible firmware update. The packed lesson and the firmware must match.

## As a tutor

For coding assistants helping a learner: do not assume you can see their screen. Ask which lesson and step they are on, find
it in the lesson's file, and read its notes first. Say what the lesson says, then explain it another way if that did
not land. Do not do the step for them unless they ask: some fits offer a hint or demonstration on the instrument. When an
explanation works, offer to put it in the lesson as a hint, so the next learner has it with no assistant.
