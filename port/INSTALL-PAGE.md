# Install page for TATER for SLOOP 2.8.5

The generated site includes the SLOOP installer and editor, the fitted firmware, its matching lesson file, licences and credits. Both binaries have SHA-256 fingerprints. The page keeps each file with its own fingerprinted name, including in the offline cache. CI links the page to the source commit that built it.

The public installer and editor are served together on GitHub Pages. The installer shows the transparent tater tot artwork, four screenshots from SLOOP 2.8.5 and links to Teachie Beachie for SLOOP 3.4.2 and the TATER toolkit. It uses Teachie Beachie’s lesson colors and locally served Google Sans web font. [Install TATER for SLOOP 2.8.5](https://davydegravy.github.io/tater-sloop2/webapp/installer/) · [Published checksums](https://davydegravy.github.io/tater-sloop2/firmware/SHA256SUMS)

## Firmware and course

With a running SLOOP or stock FM-1, **Install TATER from running firmware** uses SLOOP’s two-stage firmware updater. If an installed m-bootloader already shows **MIDI MODE**, its separate button checks the live MBOOT identity, chip key, flash capacity and chip model. The same firmware supports Puya P25Q80 and UC25HQ80. The host removes the 20 marker bytes before answering logical package reads. A different key or unsupported chip stops that path before the update command. The user confirms the m-bootloader write.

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
