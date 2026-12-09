# Install page for TATER for SLOOP 2.8.5

The generated site includes the SLOOP installer and editor, the fitted firmware, its matching lesson file, licences and credits. Both binaries have SHA-256 fingerprints. The page keeps each file with its own fingerprinted name, including in the offline cache. CI links the page to the source commit that built it.

The installer introduces TATER as a framework for taking and creating lessons on an FM-1. The catalog shows each lesson or course with its optional author credit and links to the matching transfer. Authors can follow the [SLOOP lesson guide](CREATE-A-LESSON.md) and share their work through the public GitHub issue link on the page. The TATER kit link is for people making builds for other firmware. [Public installer](https://davydegravy.github.io/tater-sloop2/webapp/installer/) · [Published checksums](https://davydegravy.github.io/tater-sloop2/firmware/SHA256SUMS)

## List a contributed lesson or course

Add a record to [the catalog](installer/catalog.json) with a unique ID, title and short description. To show a byline, add the author’s display name and optionally an HTTPS author link. The first entry uses the build’s release pack. For another entry, put its compatible `.tater` file in `port/installer/packs/`. Set `pack` to the filename and `sha256` to the file’s SHA-256 digest. The site builder reads the lesson count from the file and publishes the pack with its own fingerprint. The site lists all authors’ entries and offers the selected pack to the FM-1. On the current firmware, packs with exactly 30 lessons display the original course’s four-part overview. Other pack sizes use the generic overview. The FM-1 keeps one active pack at a time.

## Firmware and course

With a running SLOOP or stock FM-1, **Install TATER for SLOOP 2.8.5** uses SLOOP’s two-stage firmware updater. If an installed m-bootloader already shows **MIDI MODE**, its separate button checks the live MBOOT identity, chip key, flash capacity and chip model. The same firmware supports Puya P25Q80 and UC25HQ80. The host removes the 20 marker bytes before answering logical package reads. A different key or unsupported chip stops that path before the update command. The user confirms the m-bootloader write.

After TATER starts, **Check FM-1 and send lessons** checks which course formats the firmware supports and where there is room for the lessons. The FM-1 has four sample slots for personal sounds and drum kits. On a first installation the sender prefers sample slot 2 (labeled **USR2** in SLOOP) if it is empty. It can restart interrupted transfers and asks before replacing an existing course and resetting its saved lesson. With all four sample slots in use by personal sounds or kits, it directs the learner to the editor. It sends the header, 256-byte pages and commit in order. It reports success after the firmware validates and mounts the pack. Starting a lesson can replace the working loop and sections A–D. The page links to SLOOP’s backup editor.

## Rebuild and test

Start from the extracted fitted artifact. The checksums, licences, firmware and course must come from that artifact. Run these commands from the fit repository, with Chrome installed for the browser check.

```sh
python3 port/build_install_page.py artifact/tater-sloop-2.8.5.fwsc \
    artifact/tater-sloop-2.8.5.tater artifact/SHA256SUMS build/install-site
python3 port/experiments/installer_browser.py build/install-site
```

The browser test serves a private copy on loopback and replaces Web MIDI with a simulated FM-1 before the installer starts. It exercises SLOOP’s two update stages, both supported chip identities through m-bootloader, a mismatched key, unknown chip, cancellation, changed or full sample slots, interrupted course transfer and a retry. It compares the transmitted course with every byte of the release file. It compares the firmware reads with the release file after marker removal, including a read that ends in padding. The browser test does not open physical MIDI ports.

The first 30-lesson candidate from [build 48162506579](https://github.com/davydegravy/tater-sloop2/actions/runs/48162506579) passed this browser fixture in Chrome on December 8, 2026.

[SLOOP 2.8.5](https://github.com/isod89/sloop-fm1/tree/v2.8.5) · [Stock flash chip IDs](../firmware/firmware/hal/fm1_flash_id.h) · [m-bootloader MIDI protocol](https://github.com/jvitkauskas/m-bootloader/blob/main/docs/SPEC.md) · [Fitted course sender](send_course.py)
