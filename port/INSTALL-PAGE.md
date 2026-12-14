# Install page for TATER for SLOOP 2.8.5

The generated site includes the TATER installer, the SLOOP editor, the fitted firmware, its matching lesson file, licences and credits. Both binaries have SHA-256 fingerprints. The page keeps each file with its own fingerprinted name, including in the offline cache. CI links the page to the source commit that built it.

The installer introduces TATER as a framework for taking and creating lessons on an FM-1. The catalog shows each lesson or course with its optional author credit and links to the matching transfer. Authors can follow the [SLOOP lesson guide](CREATE-A-LESSON.md) and share their work through the GitHub issue link when they have repository access. The TATER kit link is for people making builds for other firmware. Use Chrome or Edge with Web MIDI on HTTPS or localhost. Allow MIDI access when prompted. The matching checksums are included in the build artifacts.

For a [lesson made from a performance](AUTHORING.md), the video, captions and song export are authoring inputs. The installer sends the compiled pack. For a private draft, use the [local sender](CREATE-A-LESSON.md#play-it-on-the-fm-1) without submitting it to the catalog.

## Choose lessons

In step 2, send a whole course as supplied or check **Choose individual lessons or combine courses**. Use **All lessons** or browse by course, creator or lesson. Search narrows the list. Group checkboxes select visible matches in that group. **All lessons** includes the full compatible catalog. The installer keeps catalog and lesson order, shows remaining storage and prevents sending empty or oversized collections. Older formats remain available through the ordinary course selector.

With a collection installed, choose **Start lesson** to open **Lessons**. Turn [SELECT] to highlight **All lessons**, **Browse by course** or **Browse by creator**. Use [OCT+] to open the selection and [OCT−] to go back. Open a creator for their courses, or go straight to their lessons if they have only one course. Lessons without a byline appear under **Other lessons**. Counts represent lessons. Identical short labels share a group, including across separate parts of the collection.

In **All lessons**, [KNOB1] and [KNOB2] still jump between consecutive groups by creator and course. Only **Begin** starts a lesson. The saved lesson is the last one started. The lesson list and opening show the byline when supplied. Individual credit pages stay with the selected lessons. Course-wide credit pages appear only if you include the original final lesson. Full credits and video links remain on the website.

Collections require the updated firmware once. The sender checks for support before asking to replace the installed lessons. The FM-1 stores one pack at a time. Export your music before running a lesson that loads a song. [Build a collection offline](CREATE-A-LESSON.md#combine-lessons-from-several-creators) if you have local packs.

## List a contributed lesson or course

Before listing a contribution, review [what the creator approved for release](AUTHORING.md#prepare-to-share). Check the backing, including muted tracks, and warn in the description if loading it replaces music. Keep private recordings, original exports and backups out of the installer. Link to a public video through [lesson credits](#lesson-credits) if the creator wants one.

Add a record to [the catalog](installer/catalog.json) with a unique ID, title and short description. To show a byline, add the author’s display name and optionally an HTTPS author link. The first entry uses the build’s release pack. For another entry, put its compatible `.tater` file in `port/installer/packs/`. Set `pack` to the filename and `sha256` to the file’s SHA-256 digest. The site builder reads the lesson count from the file and publishes the pack with its own fingerprint. The site lists all authors’ entries and offers the selected pack to the FM-1. Ordinary 30-lesson packs display the original course’s four-part overview. Custom collections always use a generic overview, even with 30 lessons. The FM-1 keeps one active pack at a time.

For example, to list the [one-key lesson](CREATE-A-LESSON.md), copy `first-key.tater` into `port/installer/packs/` (create the directory if needed). Copy its credits sidecar alongside it if one was used. Run `shasum -a 256 port/installer/packs/first-key.tater` and add this object **after** the release entry in the JSON array. Replace the digest placeholder with the 64 hexadecimal characters printed by the command. Use lowercase letters, digits and single hyphens for the ID.

```json
{
  "id": "first-key",
  "title": "Play the first key",
  "description": "Find the first white key and play it.",
  "pack": "first-key.tater",
  "sha256": "REPLACE_WITH_THE_PACK_DIGEST"
}
```

Rebuild the site as described below. Check that this entry shows one lesson, that any author and video links open the right pages, and that selecting it offers its own pack. When you revise it, replace the file and update the digest.

Use a compatible C4 pack for the collection picker. Lesson-specific credits take precedence over course-wide credits, then the catalog byline. Choose distinct short names for browsing. Use `deviceTitle` and `deviceAuthor` for a shorter course title and fallback author on the FM-1, or `device_name` in each credit. Display labels use printable ASCII and shorten to fit. The website keeps full names. Existing collections retain their device labels when combined.

A catalog entry can also include a `series` name, shown in parentheses after the lesson count, and a `parts` list. Each part has a `title`, a one-sentence `description`, and the number of `lessons` in that part. The builder uses those counts to show ranges and checks that they add up to the number of lessons in the pack. The catalog and setup page both display the outline.

## Lesson credits

For a contributed pack such as `my-course.tater`, place its matching `my-course.credits.json` beside it in `port/installer/packs/`. For the release pack, put the matching credits file beside the release binary passed to the site builder. [Create a lesson](CREATE-A-LESSON.md) explains how to write the credits and build both files.

The selected course and each catalog listing link to their own section of the **Lesson credits** page. A contributor can introduce themselves, credit specific lesson numbers or the whole course, and link their YouTube channel or individual videos. The credits page can be read offline. Opening YouTube requires an internet connection. A catalog entry may include a short `origin` note about where the lessons came from, even if no individual author is listed.

## Firmware and course

**Save your music first.** With SLOOP running normally, open its editor and choose **Song & sections → Export this song** to keep the working loop, four saved sections and their order. For an instrument running a different firmware, use its own export tool. Before changing firmware, also make a full flash backup and confirm the recovery route for that unit. A song export and a full flash backup serve different purposes. Keep USB connected throughout each transfer.

The installer has two steps. For the first, connect the FM-1 by USB, start m-bootloader by holding **[PLAY]** at power-on, select **MIDI MODE** with the octave buttons, then press **[PLAY]**. Units that still use the factory bootloader need [m-bootloader installed first](https://github.com/jvitkauskas/m-bootloader#install). The page checks the device identity, protocol, board key, capacity and supported flash model before offering to install. Its confirmation uses the TATER title and refers to the device as an FM-1.

After the firmware transfer, keep USB connected and wait for the TATER title. The second step, **Send lessons to my FM-1**, works with TATER running normally. It remains available to people who already have this version. The installer checks the selected pack, available space and any existing lessons before it asks to send or replace them. Selecting another course replaces the previous lessons and resets their saved position. It never selects a slot that contains a personal sound or kit. Setup finishes when the instrument confirms the lesson transfer. If the transfer is interrupted, reconnect, boot TATER normally and resend the whole pack. Keep the previous pack if you want to restore its lessons later.

If a lesson needs a feature missing from the installed firmware, the installer directs you to step 1. This includes reading collections, recognizing an echo throw, starting with genuinely empty sections, and confirming section loads during free composition. The compatibility check runs before an existing lesson or its saved position can be erased. Packs that use only the earlier instructions can still be sent to the older firmware.

## Rebuild and test

Start from the extracted fitted artifact. The checksums, licences, firmware and course must come from that artifact. Run these commands from the fit repository, with the pinned firmware submodule initialized and Chrome installed for the browser check. To open the generated site without the test harness, run `python3 -m http.server 8725 --bind 127.0.0.1 --directory build/install-site` after building, then open [the local installer](http://127.0.0.1:8725/webapp/installer/).

```sh
python3 port/build_install_page.py artifact/tater-sloop-2.8.5.fwsc \
    artifact/tater-sloop-2.8.5.tater artifact/SHA256SUMS build/install-site
python3 port/experiments/installer_browser.py build/install-site
```

The browser test serves a private copy on loopback and replaces Web MIDI with a simulated FM-1 before the installer starts. It exercises both supported FM-1 hardware variants through m-bootloader, the two-step setup status, confirmation and cancellation, an unsupported device, existing and empty course storage, and interrupted transfers. It compares the transmitted course with every byte of the release file. It compares the firmware reads with the release file after marker removal, including a read that ends in padding. The browser test does not open physical MIDI ports.

The [text-only startup build](https://github.com/davydegravy/tater-sloop2/actions/runs/48440033466) passed the browser fixture in CI. Physical USB, panel and flash checks have a [separate procedure](HARDWARE-TRIAL.md).

[SLOOP 2.8.5](https://github.com/isod89/sloop-fm1/tree/v2.8.5) · [Stock flash chip IDs](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/hal/fm1_flash_id.h) · [m-bootloader MIDI protocol](https://github.com/jvitkauskas/m-bootloader/blob/main/docs/SPEC.md) · [Fitted course sender](send_course.py)

## Check a collection

The site builder validates source packs and fingerprints the collection catalog. The browser checks that fingerprint and builds the selection locally. Both builders use the [same assembler](../tools/collection/collection.mjs). The [SLOOP wrapper](installer/collection-sloop.mjs) uses transfer version 4 with a C4 body, a `T4B1` directory after the fonts and the usual 1,024-byte progress reserve. Command 78 operation 14 must report `0x42` before a sender can start a collection write. The firmware continues to read earlier packs.

Run the first command with Python and Node.js 18 or newer. For the second, set `FM1_LIVE` to the emulator executable, use the matching extracted build in `artifact/` and choose a fresh output directory. It uses disposable emulated flash.

```sh
python3 -B port/experiments/collections_check.py
python3 -B port/experiments/collections_emulator.py "$FM1_LIVE" artifact/tater-sloop-2.8.5.fwsc artifact/tater-sloop-2.8.5.tater build/collection-walk
```

The emulator check preserves the original 30 lesson programs, loads two guest lessons with different music, verifies the saved sections and order in both directions, and checks navigation, credit steps and selection after restart. Browser tests use simulated MIDI. Before a hardware release, follow [the hardware procedure](HARDWARE-TRIAL.md), including backups. Verify transfer, **Just play**, browsing, both arrangements, exit and restart on the instrument. Keep hardware observations local.
