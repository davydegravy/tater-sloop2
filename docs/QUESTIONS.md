# Firmware integration questions

The [SLOOP 2.8.5 decisions](../port/ANSWERS.md) already answer the fitting questions for this repository. Use the interview below for a new fit or an unresolved change in scope.

These questions establish the decisions needed to bring TATER to a firmware. Record the answers in `port/ANSWERS.md` with dates. A working integration with a small test lesson is a valid contribution; writing or publishing a course is optional.

If you are working with a coding assistant, it should establish the answers it can from the firmware source and build results before asking you.

## How to ask

Guidance for coding assistants:

- **One question at a time.** Wait for the answer before the next.
- **Homework first.** Each question below says what to find out yourself before asking. Never ask what the
  firmware's own files can tell you.
- **Give your recommendation** and the reason in one sentence. "Yes, do that" must be an easy answer.
- **Offer two to four choices** where there are choices, the one you recommend first.
- **Plain words.** If the honest answer needs a number, give the number and say what it means for the learner.
- **A question already answered** in `port/ANSWERS.md` or `LOCAL.md` is not asked again.
- **If they do not know,** say what you would pick and why, and go on. Write down that it was your pick.

## Before the fitting starts

**1. Which firmware, and which version of it?**
*Homework:* none. *Then, at once:* find its repository, its license, its latest release and how it is built. Stop
and say so if there is no source, or if the license does not allow changing and sharing it.
*Recommend:* the latest full release, not a beta, unless they are sure.

**2. What is the scope of this integration?**
A basic working integration with one test lesson, or additional features requested by lesson authors? If the contributor also wants to author lessons, ask about the intended audience. Otherwise, skip that question.

**3. What should the test lesson verify?**
For an integration alone, choose one observable action and a clear result. For a course, ask for its learning goals ("make a beat", "save a song", "design a sound").
*Homework:* read the firmware's manual first, so you can offer a list to pick from.
*Why:* it decides which pages the lessons visit, and so which words the fit needs at level 3.

**4. Do you have an FM-1 to try this on, and what does it run today?**
*Why:* a build or emulator result can be reported on its own. Call hardware behavior verified only for the revision and scenario actually tried. *Then ask:* is there a backup of it? If not, the first
job on the FM-1 is the backup (`docs/FITTING.md`, "On the real FM-1"). *Write the facts into `LOCAL.md`,* not into
the repository. *Then ask when* they want the first trial on it: as soon as a card shows, or after more works on the
simulated FM-1. Fewer installs is a fair wish: group what is tried into each one.

**5. Where should the stock and fitted builds run?**
*Homework:* read the firmware's build notes; say exactly what would be installed, where, and how big it is. Keep
tools inside the repository's folder where that is possible, not installed on the system.
*Recommend:* reuse a reproducible upstream build or a pinned CI runner when practical. Ask before installing tools locally. Record dependencies and artifact checksums so the contributor can reproduce the build.

## After the firmware builds unchanged

**6. What should be left out to make room?**
This one has its own guide: `docs/ROOM.md`. Ask it only after measuring. If there is room already, say so and skip
it.

**7. Where do the lessons live on the FM-1?**
*Homework:* find how the firmware stores what a person sends it (samples, files, presets), how big each place is, and
what the person loses if lessons take one. *Ask:* "The lessons can take sample slot 8. You could then load seven
samples of your own, not eight. Is that all right?"

**8. How far should the first version go?**
*Recommend:* one small lesson that exercises real firmware behavior, with physical testing as a separate milestone (`docs/DESIGN.md`, "Three
levels"). Say what each level adds in terms of what a lesson can do.

**9. What is it called, and what does the start screen say?**
The fitted firmware's name, and the words of the card a learner sees first ("Ready for a lesson?" / "Just play").
*Keep:* the firmware's own name and credit on the start screen and the install page.

## Before the lessons

For an integration-only contribution, answer questions 10 and 11 only if the test lesson needs them. Establish safe handling of existing music (12) and the intended distribution method (13) for every integration. Lesson authoring, a course and a public web installer are optional.

**10. New lessons, or lessons brought from somewhere?**
If adapting existing lessons: which ones, and may their steps change where the firmware differs? Preserve the author's credits and check the applicable permissions.

**11. What music do the lessons use?**
Music supplied by the author, an existing jam, a demo, or the learner's own music? A test lesson may not need any musical resource. Ask before creating or changing the author's music.

If the goal includes [lessons from performances](LESSONS.md#make-a-lesson-from-a-video), check how to read a song safely, which working edits and saved parts an export contains, and which sounds live elsewhere. Establish whether the author wants learners to rebuild a part or play over it. A narrated walkthrough can use existing controls even if this firmware has no song importer.

**12. What may a lesson do to the learner's own music?**
*Homework:* find where the firmware keeps a person's work (a working loop, sections, projects), what a lesson's setup
would replace, and what survives switching off. *Ask:* may a lesson replace it, with a warning on the start card and
the install page, or must it be kept? *Say* what keeping it would cost. A firmware with one song on the device and
no projects has nowhere else to put it.

**13. How will it be shared?**
Private development, or public sharing through a repository, command-line sender or web installer? Who maintains the integration and handles reports?
*Say:* a public page needs the license named and the source reachable.

## The shape of `port/ANSWERS.md`

```markdown
# The answers

## 1. The firmware
2026-12-08. "SLOOP 2.8.5, the last full release."
Found: isod89/sloop-fm1, tag v2.8.5, GPL-3.0-only, builds with ./build.sh.

## 2. Scope
2026-12-08. "A working integration with one test lesson."
```

One heading per question, the date, their words in quotation marks, then what you found or did because of it. When an
answer changes, add the new one under the old with its date. Do not erase the old.
