// SPDX-License-Identifier: GPL-3.0-only
import {courseHeader, exchange, sendLessons} from "./course.js";
import {readLoader, checkLoader, writeLoader} from "./boot.js";

export function attachTater(api, spec) {
  const el = id => document.getElementById(id);
  const boot = el("tater-boot"), send = el("tater-send");
  async function fetchChecked(url, hash) {
    const r = await fetch(url, {cache: "no-cache"});
    if (!r.ok) throw new Error(`File download failed (${r.status}). Reload this page.`);
    const bytes = new Uint8Array(await r.arrayBuffer());
    if (await api.sha256hex(bytes) !== hash) throw new Error("File fingerprint mismatch. Reload this page.");
    return bytes;
  }
  async function find(access, probe) {
    const outputs = [...access.outputs.values()].filter(p => p.state !== "disconnected");
    for (const input of access.inputs.values()) {
      if (input.state === "disconnected" || !/fm[- ]?1|felucca|sloop|mboot|m-boot|update|ota|usb.?midi|sinco/i.test(input.name)) continue;
      const named = outputs.filter(p => p.name === input.name || (p.name && input.name &&
        (p.name.includes(input.name) || input.name.includes(p.name))));
      for (const output of named.length ? named : outputs.filter(p => /fm[- ]?1|felucca|sloop|update|ota|usb.?midi|sinco/i.test(p.name))) {
        await input.open(); await output.open();
        const link = new api.Link(input, output);
        try {
          const info = await probe(link);
          if (info) return {link, info};
        } catch (e) { link.close(); throw e; }
        link.close();
      }
    }
    return null;
  }
  async function operate(prefix, handle) {
    if (api.busy()) return;
    const message = value => { el(prefix + "-status").textContent = value; };
    const progress = percent => { el(prefix + "-bar").value = percent; };
    api.lock(true); boot.disabled = send.disabled = true; progress(0);
    try {
      if (!navigator.requestMIDIAccess || !window.isSecureContext)
        throw new Error("Open this page over HTTPS or localhost in Chrome or Edge to use MIDI.");
      const access = await navigator.requestMIDIAccess({sysex: true});
      await handle(access, message, progress);
    } catch (e) { message(e.name === "NotAllowedError" ? "Allow MIDI system-exclusive access, then try again." : e.message); }
    finally { api.lock(false); boot.disabled = send.disabled = false; }
  }
  boot.addEventListener("click", () => operate("boot", async (access, message, progress) => {
    message("Checking m-bootloader MIDI MODE…");
    const device = await find(access, link => readLoader(link, api));
    if (!device) throw new Error("No m-bootloader in MIDI MODE. Follow the power-on instructions above, then try again.");
    try {
      const chip = checkLoader(device.info, spec);
      const pkg = await fetchChecked(spec.firmware, spec.firmwareSHA);
      const image = api.logicalImage(pkg);
      if (!window.confirm(`Install TATER for SLOOP 2.8.5 on the FM-1 with ${chip} flash? Keep USB connected until the write finishes.`)) {
        message("Firmware installation cancelled."); return;
      }
      message(`Writing firmware to the FM-1 (${chip}). Keep USB connected.`);
      await writeLoader(device.link, api, image, spec, progress);
      message("m-bootloader finished the write. Restart into TATER, then send the lessons.");
    } finally { device.link.close(); }
  }));
  send.addEventListener("click", () => operate("tater", async (access, message, progress) => {
    message("Checking the course and the connected FM-1…");
    const bytes = await fetchChecked(spec.course, spec.courseSHA);
    courseHeader(bytes);
    const unit = await find(access, async link => {
      try { const id = await exchange(link, 0, [], 600); return String.fromCharCode(...id) === "\x01sloop-2.8.5\0"; }
      catch { return false; }
    });
    if (!unit) throw new Error("No matching TATER firmware replied. Restart into TATER and check the USB cable.");
    try {
      const slot = await sendLessons(bytes, (op, args) => exchange(unit.link, op, args),
        ({slot, kind}) => {
          const destination = `sample slot ${slot + 1} (USR${slot + 1})`;
          const question = kind === 1 ? `Replace the lessons in ${destination} and reset your lesson progress?` :
                           kind === 2 ? `Retry sending the lessons to ${destination}?` :
                                        `Save the lessons in empty ${destination} on your FM-1?`;
          const approved = window.confirm(question);
          if (approved) message("Sending lessons to your FM-1. Keep USB connected.");
          return approved;
        }, progress);
      message(slot === null ? "Lesson installation cancelled." :
        "Your lessons are ready. Unplug USB and choose Start on the title screen.");
    } finally { unit.link.close(); }
  }));
}
