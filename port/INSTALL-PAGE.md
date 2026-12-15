# Install page for TATER for SLOOP 2.8.5

[Open the TATER installer](https://davydegravy.github.io/tater-sloop2/webapp/installer/) · [Read the backup and recovery steps first](#firmware-and-course)

The generated site includes the TATER installer, the SLOOP editor, the fitted firmware, its lesson packs, licences and credits. The firmware and each lesson pack have SHA-256 fingerprints. The page keeps each file with its own fingerprinted name, including in the offline cache. CI links the page to the source commit that built it.

The installer introduces TATER as a framework for taking and creating lessons on an FM-1. The catalog shows each lesson or course with its optional author credit and links to the matching transfer. Authors can follow the [SLOOP lesson guide](CREATE-A-LESSON.md) and share their work through the GitHub issue link when they have repository access. The TATER kit link is for people making builds for other firmware. Use Chrome or Edge with Web MIDI on HTTPS or localhost. Allow MIDI access when prompted. The matching checksums are included in the build artifacts.

## Choose a lesson pack

Step 2 lists three separate packs by Davy DeGravy. The installer stays in English. Select a pack to see its description, credits and any course outline. You can share the resulting address. Opening a link selects the pack without sending it.

| Pack | Contents |
| --- | --- |
| [Learn How to Make a Song](https://davydegravy.github.io/tater-sloop2/webapp/installer/?pack=make-a-song#tater-course) | The original 30 English lessons, selected by default |
| [One Step Early](https://davydegravy.github.io/tater-sloop2/webapp/installer/?pack=one-step-early#tater-course) | One English lesson from a video walkthrough with its own backing loop. [Source and music](../lessons/one-step-early/) |
| [Crée ton premier morceau](https://davydegravy.github.io/tater-sloop2/webapp/installer/?pack=make-a-song-fr#tater-course) | All 30 lessons in French. The [original French link](https://davydegravy.github.io/tater-sloop2/webapp/installer/?lang=fr#tater-course) still works. |

If your FM-1 already runs this version of TATER for SLOOP 2.8.5, use step 2 alone. The instrument holds one pack. Sending a pack replaces the previous lessons and resets the selected lesson to 1. To return to the English course, choose **Learn How to Make a Song** and send it again.

**Pour jouer en français**, choisis **Crée ton premier morceau** puis **Send lessons to my FM-1**. L’envoi remplace le cours et remet ta progression à zéro. Les menus et les commandes du FM-1 restent en anglais. Avant de commencer, exporte ta musique dans l’éditeur SLOOP avec **Song & sections → Export this song**. Certaines leçons remplacent ta boucle, les sections A à D et leur ordre. Sur l’écran TATER, appuie sur **[OCT+]** pour **Start lesson**, puis pour **Begin** sur les deux écrans suivants.

## List a contributed lesson or course

Keep the submitted lesson source, music attribution and permission to publish with the contribution. Add a record to [the catalog](installer/catalog.json) with a unique ID, title and short description. Use `author` for the approved public name and optionally `authorUrl` for an HTTPS link. The optional `language` is a display name. These fields apply only to that pack. The catalog generates the step 2 choices, browse entries, credits and direct links in the same order. A new submission needs no HTML or JavaScript changes.

The first entry uses the build’s release pack. For another entry, put its compatible `.tater` file in `port/installer/packs/`. Set `pack` to the filename and `sha256` to the file’s SHA-256 digest. The site builder reads the lesson count from the file and publishes the pack with its own fingerprint. The site lists all authors’ entries and offers the selected pack to the FM-1. On the current firmware, packs with exactly 30 lessons display the original course’s four-part overview. Other pack sizes use the generic overview. The FM-1 keeps one active pack at a time.

For example, to list the [one-key lesson](CREATE-A-LESSON.md), copy `first-key.tater` into `port/installer/packs/` (create the directory if needed). Copy its credits sidecar alongside it if one was used. Run `shasum -a 256 port/installer/packs/first-key.tater` and add this object **after** the release entry in the JSON array. Replace the digest placeholder with the 64 hexadecimal characters printed by the command. Use lowercase letters, digits and single hyphens for the ID.

```json
{
  "id": "first-key",
  "title": "Play the first key",
  "author": "Example author",
  "language": "English",
  "description": "Find the first white key and play it.",
  "pack": "first-key.tater",
  "sha256": "REPLACE_WITH_THE_PACK_DIGEST"
}
```

Replace the example name with the credit supplied by the contributor. Rebuild the site as described below. The resulting link ends in `?pack=first-key#tater-course`. Check that this entry shows one lesson, that any author and video links open the right pages, and that selecting it offers its own pack. When you revise it, replace the file and update the digest.

A catalog entry can also include a `series` name, shown in parentheses after the lesson count, and a `parts` list. Each part has a `title`, a one-sentence `description`, and the number of `lessons` in that part. The builder uses those counts to show ranges and checks that they add up to the number of lessons in the pack. The catalog and setup page both display the outline.

## Lesson credits

For a contributed pack such as `my-course.tater`, place its matching `my-course.credits.json` beside it in `port/installer/packs/`. For the release pack, put the matching credits file beside the release binary passed to the site builder. [Create a lesson](CREATE-A-LESSON.md) explains how to write the credits and build both files.

The selected course and each catalog listing link to their own section of the **Lesson credits** page. A contributor can introduce themselves, credit specific lesson numbers or the whole course, and link their YouTube channel or individual videos. The credits page can be read offline. Opening YouTube requires an internet connection. A catalog entry may include a short `origin` note about where the lessons came from, even if no individual author is listed.

## Firmware and course

For manual installation, [download the TATER for SLOOP 2.8.5 firmware (.fwsc)](https://github.com/davydegravy/tater-sloop2/releases/download/tater-sloop-2.8.5/tater-sloop-2.8.5.fwsc). [GitHub Releases](https://github.com/davydegravy/tater-sloop2/releases) also has the SHA-256 checksum, source and licensing information. All three packs use the same firmware. Once TATER is running, [send a course in step 2](https://davydegravy.github.io/tater-sloop2/webapp/installer/#tater-course).

**Save your music first.** With SLOOP running normally, open its editor and choose **Song & sections → Export this song** to keep the working loop, four saved sections and their order. For an instrument running a different firmware, use its own export tool. Before changing firmware, also make a full flash backup and confirm the recovery route for that unit. A song export and a full flash backup serve different purposes. Keep USB connected throughout each transfer.

The installer has two steps. For the first, connect the FM-1 by USB, start m-bootloader by holding **[PLAY]** at power-on, select **MIDI MODE** with the octave buttons, then press **[PLAY]**. Units that still use the factory bootloader need [m-bootloader installed first](https://github.com/jvitkauskas/m-bootloader#install). The page checks the device identity, protocol, board key, capacity and supported flash model before offering to install. Its confirmation uses the TATER title and refers to the device as an FM-1.

After the firmware transfer, keep USB connected and wait for the TATER title. The second step, **Send lessons to my FM-1**, works with TATER running normally. It remains available to people who already have this version. The installer checks the selected pack, available space and any existing lessons before it asks to send or replace them. Selecting another course replaces the previous lessons and resets their saved position. It never selects a slot that contains a personal sound or kit. Setup finishes when the instrument confirms the lesson transfer. If the transfer is interrupted, reconnect, boot TATER normally and resend the whole pack. Keep the previous pack if you want to restore its lessons later.

If a lesson needs a feature missing from the installed firmware, the installer directs you to step 1. This includes recognizing an echo throw, starting with genuinely empty sections, and confirming section loads during free composition. The compatibility check runs before an existing lesson or its saved position can be erased. Packs that use only the earlier instructions can still be sent to the older firmware.

## Read the installer counts

On the SLOOP dashboard, `firmware-download` counts clicks on either the installer’s own firmware file or the GitHub mirror. It does not confirm that the file was saved or installed. GitHub counts only requests for its release asset, including ones started directly on GitHub. For a new firmware build, update the release URL and SHA-256 in `port/build_install_page.py` together. Unmatched builds link only to their own packaged file.

Only the public installer at `https://davydegravy.github.io/tater-sloop2/webapp/installer/` and its `index.html` address send counts. Local copies, the editor and the credits page send none.

- In [TATER for SLOOP 2.8.5](https://tater-sloop2.goatcounter.com/), look for the installer path to see visits. Filter for `install-done` to see completed firmware transfers. Filter for `lessons-sent/` to see successful sends by catalog ID. Sending all 30 lessons of Learn How to Make a Song gives one `lessons-sent/make-a-song` event.
- In [TATER Lessons](https://tater-lessons.goatcounter.com/), filter for `sloop2/` to see which sections people reached, which packs they chose and which links they followed for credits, writing and sharing. Each section counts once per page load. The default selection counts only if someone explicitly chooses it. Filter for `sloop2/send-done/` to see completed sends. Both dashboards show the same successful transfers, so use either total on its own.

The `install-` and `send-` events distinguish a button press (`attempt`), approval in the dialog (`confirmed`), cancellation (`cancelled`), an error (`failed`) and success (`done`). An attempt can fail before the dialog opens. A retry is a new attempt. Firmware success means the loader finished the transfer. Lesson success means the FM-1 confirmed the save. The page cannot tell whether a learner later started or finished a lesson.

The installer uses [GoatCounter’s counting endpoint](https://www.goatcounter.com/help/pixel) without loading an external script. Visits include the page title and path and, when available, the referring website’s origin. Events use fixed labels and public catalog IDs. The installer omits cookies, URL queries, device details, music and progress. Offline use and blocked requests can make totals lower than actual use. Transfers never wait for a count.

## Rebuild and test

Start from the extracted fitted artifact. The checksums, licences, firmware and course must come from that artifact. Run these commands from the fit repository, with the pinned firmware submodule initialized and Chrome installed for the browser check. To open the generated site without the test harness, run `python3 -m http.server 8725 --bind 127.0.0.1 --directory build/install-site` after building, then open [the local installer](http://127.0.0.1:8725/webapp/installer/).

```sh
python3 port/build_install_page.py artifact/tater-sloop-2.8.5.fwsc \
    artifact/tater-sloop-2.8.5.tater artifact/SHA256SUMS build/install-site
python3 port/experiments/installer_browser.py build/install-site
```

The browser test serves a private copy on loopback and replaces Web MIDI with a simulated FM-1 before the installer starts. It exercises both supported FM-1 hardware variants through m-bootloader, the two-step setup status, confirmation and cancellation, an unsupported device, existing and empty course storage, and interrupted transfers. It compares the transmitted course with every byte of the release file. It compares the firmware reads with the release file after marker removal, including a read that ends in padding. The browser test does not open physical MIDI ports.

The same browser test intercepts the counting requests, checks both dashboards’ event names and rejects the requests to simulate a blocker. It checks that the narrow localhost run sends no counts. No test data goes to GoatCounter.

GitHub Pages serves the root of the `gh-pages` branch. The build on `main` produces the tested `install-site` artifact. Publishing is a separate step. Use the contents of that artifact with a `.nojekyll` file at the root. Keep the firmware, lessons, credits and checksums from the same build together.

The [text-only startup build](https://github.com/davydegravy/tater-sloop2/actions/runs/48440033466) passed the browser fixture in CI. Physical USB, panel and flash checks have a [separate procedure](HARDWARE-TRIAL.md).

[SLOOP 2.8.5](https://github.com/isod89/sloop-fm1/tree/v2.8.5) · [Stock flash chip IDs](https://github.com/isod89/sloop-fm1/blob/bac9c05ea7627449405aa10e48da21d75b6c8c56/firmware/hal/fm1_flash_id.h) · [m-bootloader MIDI protocol](https://github.com/jvitkauskas/m-bootloader/blob/main/docs/SPEC.md) · [Fitted course sender](send_course.py)
