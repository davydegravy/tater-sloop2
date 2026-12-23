// SPDX-License-Identifier: GPL-3.0-only
import {courseHeader, exchange, readCourseSlots, sendLessons} from "./course.js";
import {readLoader, checkLoader, writeLoader} from "./boot.js";

// GoatCounter's pixel endpoint. Only count the published installer, never a
// local preview, a fork or the editor. No third-party script runs with MIDI access.
async function count(site, event) {
  try {
    const page = new URL(document.URL);
    const path = "/tater-sloop2/webapp/installer/";
    if (page.origin !== "https://davydegravy.github.io" ||
        ![path, path + "index.html"].includes(page.pathname) || !navigator.onLine) return;
    const query = new URLSearchParams({p: event ?? path, rnd: Math.random().toString(36).slice(2)});
    if (event) query.set("e", "true");
    else {
      query.set("t", document.title);
      if (/^https?:\/\//i.test(document.referrer)) {
        const from = new URL(document.referrer);
        if (from.origin !== page.origin) query.set("r", from.origin);
      }
    }
    await fetch(`https://${site}.goatcounter.com/count?${query}`, {
      mode: "no-cors", credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store", keepalive: true
    });
  } catch {
    // Offline or blocked statistics must never affect setup.
  }
}

const installCount = event => count("tater-sloop2", event);
const lessonCount = (action, course) =>
  count("tater-lessons", `sloop2/${action}` + (course ? "/" + course.id : ""));

export function attachTater(api, spec) {
  const el = id => document.getElementById(id);
  const boot = el("tater-boot"), send = el("tater-send");
  const setup = el("install");
  const dialog = el("tater-dialog");
  const courseTitle = el("course-title"), courseStep = el("tater-course");
  const statusLine = el("setup-status");
  function stage(name, status, heading) {
    setup.dataset.stage = name;
    const area = el(name === "firmware" ? "setup-intro" : "course-status-area");
    if (area && statusLine.parentElement !== area) area.append(statusLine);
    statusLine.textContent = status;
    const title = heading ?? (name === "lessons" ? "Next, send your lessons"
      : name === "complete" ? "Your lessons are ready" : "2. Send your lessons");
    if (courseTitle.textContent !== title) courseTitle.textContent = title;
    el("learn-next").hidden = name !== "complete";
  }
  function describeLessons(kind) {
    const text = [
      "",
      "A pack is already installed. You can send your chosen pack to replace it.",
      "The last lesson transfer was interrupted. Send your chosen pack again.",
      "The lessons need one sound slot on your FM-1. Back up anything you want to keep before sending."
    ];
    stage("lessons", kind === 0 ? "TATER is installed. There are no lessons on your FM-1 yet. Send your chosen pack." : "TATER is running. " + text[kind]);
  }
  el("dialog-proceed").addEventListener("click", () => dialog.close("proceed"));
  el("dialog-cancel").addEventListener("click", () => dialog.close("cancel"));
  dialog.addEventListener("cancel", event => {
    event.preventDefault();
    dialog.close("cancel");
  });
  function confirmWrite(message, action) {
    el("dialog-message").textContent = message;
    el("dialog-proceed").textContent = action;
    dialog.returnValue = "";
    dialog.showModal();
    el("dialog-cancel").focus();
    return new Promise(resolve => {
      dialog.addEventListener("close", () => resolve(dialog.returnValue === "proceed"), {once: true});
    });
  }
  const courses = spec.courses;
  const choices = el("pack-choices");
  const courseName = course => course.author ? `${course.title} by ${course.author}` : course.title;
  let selected = courses[0];
  function selectCourse(course, explicit = false) {
    if (course !== selected) {
      el("tater-status").textContent = "";
      el("tater-bar").value = 0;
      if (setup.dataset.stage === "complete")
        stage("lessons", "Send your newly selected pack to your FM-1.");
    }
    selected = course;
    for (const input of choices.elements) input.checked = input.value === course.id;
    el("selected-description").textContent = course.description;
    for (const outline of document.querySelectorAll("[data-parts-for]"))
      outline.hidden = outline.dataset.partsFor !== course.id;
    if (explicit) {
      lessonCount("selected", course);
      const url = new URL(location.href);
      url.searchParams.delete("lang");
      url.searchParams.set("pack", course.id);
      url.hash = "tater-course";
      history.replaceState(null, "", url);
    }
  }
  const params = new URLSearchParams(location.search);
  // Preserve the original French link alongside a shareable URL for every pack.
  const requested = params.get("pack") ?? (params.get("lang") === "fr" ? "make-a-song-fr" : null);
  selectCourse(courses.find(c => c.id === requested) ?? selected);
  choices.addEventListener("change", event => {
    const course = courses.find(c => c.id === event.target.value);
    if (course && !api.busy()) selectCourse(course, true);
  });
  installCount();
  el("firmware-download")?.addEventListener("click", () => installCount("firmware-download"));
  // A direct link or a scroll can reach a section without a navigation click.
  if (typeof IntersectionObserver === "function") {
    const views = new IntersectionObserver(entries => {
      for (const {target, isIntersecting} of entries) {
        if (!isIntersecting) continue;
        views.unobserve(target);
        lessonCount("view/" + target.id);
      }
    });
    for (const id of ["tater-course", "create-lessons"]) {
      if (el(id)) views.observe(el(id));
    }
  }
  for (const link of document.querySelectorAll("a[data-lesson-action]")) {
    link.addEventListener("click", () => lessonCount(link.dataset.lessonAction));
  }
  async function fetchChecked(url, hash) {
    const r = await fetch(url, {cache: "no-cache"});
    if (!r.ok) throw new Error("The file could not be downloaded. Reload this page and try again.");
    const bytes = new Uint8Array(await r.arrayBuffer());
    if (await api.sha256hex(bytes) !== hash) throw new Error("The downloaded file does not match this release. Reload the page and try again.");
    return bytes;
  }
  // USB can keep a name from an earlier firmware. Include the SLOOP editor's
  // aliases and generic MIDI device names only for the read-only TATER check.
  function* portPairs(access, lessons = false) {
    const alias = p => lessons && /clipper|composite|m-vave|^(?:usb[ -]?)?(?:midi|audio) device(?: \d+)?$/i.test(p.name);
    const known = p => alias(p) || /fm[- ]?1|felucca|sloop|update|ota|usb.?midi|sinco/i.test(p.name);
    const connected = p => p.state !== "disconnected";
    const inputs = [...access.inputs.values()].filter(connected);
    const outputs = [...access.outputs.values()].filter(connected);
    // Try identifiable FM-1 ports before spending the timeout on generic names.
    if (lessons) {
      const priority = p => /fm[- ]?1|felucca|sloop/i.test(p.name) ? 0 : 1;
      for (const ports of [inputs, outputs]) ports.sort((a, b) => priority(a) - priority(b));
    }
    for (const input of inputs) {
      if (!known(input) && !/m-?boot/i.test(input.name)) continue;
      const named = outputs.filter(p => p.name === input.name || (p.name && input.name &&
        (p.name.includes(input.name) || input.name.includes(p.name))));
      const candidates = named.length ? named : outputs.filter(known);
      for (const output of candidates) yield {input, output};
    }
  }
  async function findLoader(access) {
    for (const {input, output} of portPairs(access)) {
      await input.open(); await output.open();
      const link = new api.Link(input, output);
      try {
        const info = await readLoader(link, api);
        if (info) return {link, info};
      } catch (e) { link.close(); throw e; }
      link.close();
    }
    return null;
  }

  async function openPair(input, output, timeout) {
    let timer;
    try {
      // A disappearing port can leave open() pending. Never attach a reader
      // to a late result once the installer has moved on to another pair.
      return await Promise.race([
        Promise.all([input.open(), output.open()]).then(() => true),
        new Promise(resolve => { timer = setTimeout(() => resolve(false), timeout); })
      ]);
    } finally { clearTimeout(timer); }
  }

  const toggle = el("midi-toggle");
  const panel = el("midi-panel"), test = el("midi-test"), result = el("midi-result");
  const midiIn = el("midi-input"), midiOut = el("midi-output");
  const connectedPorts = ports => [...ports.values()].filter(p => p.state !== "disconnected");
  const portName = p => p.name?.replace(/\s+/g, " ").trim() || "(unnamed)";
  let panelAccess;
  function refreshPanel() {
    const lines = [];
    for (const [select, ports, label] of [[midiIn, panelAccess.inputs, "Input"], [midiOut, panelAccess.outputs, "Output"]]) {
      const previous = select.value;
      const available = connectedPorts(ports);
      select.replaceChildren(new Option("Automatic", ""));
      if (!available.length) lines.push(label + " — none detected");
      available.forEach((port, i) => {
        const name = [portName(port), port.manufacturer].filter(Boolean).join(" · ");
        select.add(new Option(`${i + 1}. ${name}`, port.id));
        lines.push(`${label} ${i + 1} — ${name} (${port.connection === "open" ? "open in browser" : port.state})`);
      });
      if (previous && available.some(port => port.id === previous)) select.value = previous;
      else if (previous) {
        // Never silently fall back to probing other ports after a disconnect.
        const missing = new Option("Disconnected — choose a port", previous, false, true);
        missing.disabled = true;
        select.add(missing);
        result.textContent = "A selected port disconnected. Check your choices and test again.";
      }
    }
    el("midi-details").textContent = lines.join("\n");
  }
  function setDiagnostics(access, open = !panel.hidden) {
    panelAccess?.removeEventListener("statechange", refreshPanel);
    panelAccess = access;
    toggle.hidden = !access;
    panel.hidden = !access || !open;
    toggle.setAttribute("aria-expanded", String(!panel.hidden));
    toggle.textContent = panel.hidden ? "Show MIDI diagnostics" : "Close MIDI diagnostics";
    if (panel.hidden) {
      midiIn.replaceChildren();
      midiOut.replaceChildren();
      result.textContent = "";
      return;
    }
    refreshPanel();
    access.addEventListener("statechange", refreshPanel);
  }
  toggle.addEventListener("click", () => {
    setDiagnostics(panelAccess, panel.hidden);
    if (panel.hidden) stage("lessons", "Automatic detection is on. You can try step 2 again.");
  });
  panel.addEventListener("change", () => {
    stage("lessons", "Test the connection or send your chosen pack.", "Check the connection");
    result.textContent = Boolean(midiIn.value) !== Boolean(midiOut.value)
      ? "Choose both ports or set both to Automatic." : "";
  });

  async function findTater(access, message, selection) {
    let manual;
    if (selection?.input || selection?.output) {
      const input = access.inputs.get(selection.input), output = access.outputs.get(selection.output);
      if (!input || !output || input.state === "disconnected" || output.state === "disconnected")
        throw new Error("Choose both connected FM-1 ports or set both to Automatic.");
      manual = {input, output};
    }
    // The post-install watcher already schedules its own scans. A Send click
    // retries discovery only, before any prompt, slot operation or transfer.
    const attempts = message && !manual ? 4 : 1;
    const deadline = performance.now() + (message ? 10000 : 2000);
    const remaining = () => deadline - performance.now();
    let reason;
    for (let attempt = 1; attempt <= attempts && remaining() > 0; attempt++) {
      if (attempt > 1) {
        message(`Looking for your FM-1 again… Attempt ${attempt} of ${attempts}. Keep USB connected.`);
        await new Promise(resolve => setTimeout(resolve, Math.min(600 * (attempt - 1), remaining())));
        if (remaining() <= 0) break;
      }
      reason = "missing";
      // Re-read both live port lists after each wait. The FM-1 can restart
      // with a new pair of ports while the page stays open.
      for (const {input, output} of manual ? [manual] : portPairs(access, true)) {
        if (remaining() <= 0) break;
        if (reason === "missing") reason = "busy";
        try {
          if (!await openPair(input, output, Math.min(1500, remaining()))) continue;
        } catch (error) {
          if (error.name === "NotAllowedError" || error.name === "SecurityError") throw error;
          continue;
        }
        if (remaining() <= 0) break;
        const link = new api.Link(input, output);
        if (reason !== "different") reason = "silent";
        try {
          const id = await exchange(link, 0, [], Math.min(1500, remaining()));
          if (!link.lost && String.fromCharCode(...id) === "\x01sloop-2.8.5\0") return {link};
          if (!link.lost) reason = "different";
        } catch { /* Try the next available pair. */ }
        link.close();
      }
      if (reason === "different") break;
    }
    if (!message) return null;
    setDiagnostics(access);
    stage("lessons", "Nothing was sent. You can try step 2 again.", "Check the connection");
    const help = {
      missing: "We couldn’t find your FM-1. Connect it directly to your computer with a USB data cable. Turn it on normally, wait for the TATER screen, then try again.",
      busy: "The browser couldn’t open the MIDI connection. Close the SLOOP editor, other installer tabs and any music apps. Reconnect your FM-1 and try again.",
      silent: "TATER didn’t answer. Close the SLOOP editor and other music apps. Restart your FM-1 normally, leave it on the TATER screen and try again. MIDI MODE is only for step 1.",
      different: "A different device or firmware replied. Check that your FM-1 shows TATER for SLOOP 2.8.5 and try again."
    };
    // Include names discovery didn't recognize, without opening any extra ports.
    const names = ports => connectedPorts(ports).map(portName).join(", ") || "none";
    throw new Error(`${help[reason]}\n\nMIDI inputs: ${names(access.inputs)}\nMIDI outputs: ${names(access.outputs)}`);
  }

  let stopWatching = () => {};
  let checkingRestart = null;
  function watchRestart(access, knownLink) {
    stopWatching();
    let active = true, timer, attempts = 0;
    const keyOf = port => port.type + ":" + port.id;
    const portsOf = link => [link.input, link.output].map(keyOf);
    let verified = knownLink ? portsOf(knownLink) : null;
    const states = new Map();
    for (const port of [...access.inputs.values(), ...access.outputs.values()])
      states.set(keyOf(port), port.state);
    async function inspect() {
      if (!active || api.busy() || verified) return;
      const unit = await findTater(access);
      if (!unit) return;
      try {
        const slots = await readCourseSlots(op => exchange(unit.link, op, [], 800));
        if (active && !api.busy() && !unit.link.lost) {
          describeLessons([1, 2, 0].find(kind => slots.includes(kind)) ?? 3);
          verified = portsOf(unit.link);
        }
      } finally { unit.link.close(); }
    }
    function schedule(delay = 300) {
      clearTimeout(timer);
      timer = setTimeout(() => {
        if (active && !api.busy() && !verified) {
          if (checkingRestart) { schedule(); return; }
          // Either USB port can appear before TATER is ready to answer.
          checkingRestart = inspect().catch(() => {}).finally(() => {
            checkingRestart = null;
            if (active && !verified && !api.busy() && ++attempts < 4) schedule(700 * attempts);
          });
        }
      }, delay);
    }
    function changed(event) {
      const port = event.port;
      const key = keyOf(port);
      if (states.get(key) === port.state) return; // An open port also receives statechange.
      states.set(key, port.state);
      if (port.state === "disconnected" && verified?.includes(key)) {
        verified = null;
        stage("lessons", "FM-1 disconnected. Reconnect it and wait for TATER to check your lessons.");
        el("boot-status").textContent = "";
        el("boot-bar").value = 0;
        el("tater-status").textContent = "";
        el("tater-bar").value = 0;
      }
      if (!verified && port.state === "connected") { attempts = 0; schedule(); }
    }
    access.addEventListener?.("statechange", changed);
    stopWatching = () => {
      active = false;
      clearTimeout(timer);
      access.removeEventListener?.("statechange", changed);
    };
    if (!verified) schedule();
  }
  async function operate(prefix, handle) {
    const testing = prefix === "test";
    if (api.busy()) return;
    const track = prefix === "boot" ? action => installCount("install-" + action)
      : action => lessonCount("send-" + action, selected);
    const selection = {input: midiIn.value, output: midiOut.value};
    if (prefix === "boot") setDiagnostics(null);
    if (!testing) track("attempt");
    result.textContent = "";
    toggle.disabled = panel.disabled = true;
    const message = value => { (testing ? result : el(prefix + "-status")).textContent = value; };
    const progress = percent => { el(prefix + "-bar").value = percent; };
    let nextFocus = testing ? test : prefix === "boot" ? boot : send;
    stopWatching();
    api.lock(true); boot.disabled = send.disabled = true;
    for (const part of ["boot", "tater"]) {
      el(part + "-status").textContent = "";
      el(part + "-bar").value = 0;
    }
    const checkingMessage = "Checking the connected FM-1…";
    const checkStage = prefix === "boot" ? "firmware" : "lessons";
    stage(checkStage, checkingMessage);
    choices.disabled = true;
    try {
      if (!navigator.requestMIDIAccess || !window.isSecureContext)
        throw new Error("Open this page over HTTPS or localhost in Chrome or Edge to use MIDI.");
      const access = await navigator.requestMIDIAccess({sysex: true});
      if (panelAccess && access !== panelAccess) setDiagnostics(access);
      if (checkingRestart) await checkingRestart; // One reader per MIDI input.
      nextFocus = (await handle(access, message, progress, track, selection)) ?? nextFocus;
    } catch (e) {
      if (!testing) track("failed");
      if (el("setup-status").textContent === checkingMessage)
        stage(checkStage, "Couldn’t confirm the connected FM-1. See the message in the step you just tried.");
      if (e.name === "NotAllowedError" || e.name === "SecurityError")
        message("Allow this page to use your MIDI device, then try again.");
      else if (["TypeError", "InvalidStateError", "NetworkError"].includes(e.name))
        message("The installer could not finish. Check your connection and try again.");
      else message(e.message);
    }
    finally {
      api.lock(false);
      boot.disabled = send.disabled = false;
      toggle.disabled = panel.disabled = choices.disabled = false;
      // Only the firmware action should move the learner to step 2. A background
      // inventory check (or the learner browsing another part of the page) never does.
      const focus = document.activeElement;
      if (focus === document.body || focus === boot || (!dialog.open && dialog.contains(focus))) {
        if (nextFocus === courseTitle) courseStep.scrollIntoView({block: "start"});
        nextFocus.focus({preventScroll: true});
      }
    }
  }
  boot.addEventListener("click", () => operate("boot", async (access, message, progress, track) => {
    message("Checking m-bootloader MIDI MODE…");
    const device = await findLoader(access);
    if (!device) throw new Error("Your FM-1 did not reply in MIDI MODE. Follow the power-on instructions above, then try again.");
    try {
      checkLoader(device.info, spec);
      stopWatching();
      stage("firmware", "Your FM-1 is ready to install the firmware.");
      const pkg = await fetchChecked(spec.firmware, spec.firmwareSHA);
      const image = api.logicalImage(pkg);
      if (!await confirmWrite("Install TATER for SLOOP 2.8.5 on your FM-1? This replaces its current firmware. Keep the USB cable connected.", "Install firmware")) {
        track("cancelled");
        message("Firmware installation cancelled."); return;
      }
      message("Installing TATER on your FM-1. Keep USB connected.");
      stage("firmware", "Keep USB connected while your FM-1 installs TATER.");
      track("confirmed");
      try {
        await writeLoader(device.link, api, image, spec, progress);
      } catch (error) {
        stage("firmware", "Firmware installation did not finish. Follow the firmware step to try again.");
        throw error;
      }
      track("done");
      message("Firmware sent. Next, send your lessons in step 2.");
      stage("lessons", "Firmware installed. Keep USB connected. When TATER appears on your FM-1, send a lesson pack to finish setup.");
      watchRestart(access);
      return courseTitle;
    } finally { device.link.close(); }
  }));
  test.addEventListener("click", () => {
    if (panel.hidden) return;
    return operate("test", async (access, message, progress, track, selection) => {
      message("Checking for TATER…");
      const unit = await findTater(access, message, selection);
      unit.link.close();
      stage("lessons", "TATER is connected. You can send your chosen pack.");
      message("Connection confirmed. Click Send lessons to my FM-1 when ready.");
    });
  });
  send.addEventListener("click", () => operate("tater", async (access, message, progress, track, selection) => {
    const course = selected;
    const name = courseName(course);
    message(`Checking ${name} and the connected FM-1…`);
    const bytes = await fetchChecked(course.course, course.courseSHA);
    courseHeader(bytes);
    const unit = await findTater(access, message, selection);
    if (!selection.input) setDiagnostics(null);
    try {
      stopWatching();
      stage("lessons", "TATER is running. Send your chosen pack to your FM-1.");
      const slot = await sendLessons(bytes, unit.link,
        async ({kind, hasSound}) => {
          describeLessons(kind);
          let question = `Send ${name} to your FM-1?`, action = "Send lessons";
          if (kind === 1) {
            question = `Replace the pack on your FM-1 with ${name}? This will reset your lesson progress.`;
            action = "Replace pack";
          } else if (kind === 2) {
            question = `Retry sending ${name} from the beginning?`;
          } else if (kind === 3) {
            const contents = hasSound ? "the sound or drum kit in it" : "what’s in it";
            question = `The lessons need space on your FM-1. They’ll use one sound slot and permanently erase ${contents}.`;
            action = "Overwrite and send";
          }
          const approved = await confirmWrite(question, action);
          if (approved) {
            track("confirmed");
            stage("lessons", "Keep USB connected until your FM-1 finishes saving the lessons.", "Sending your lessons");
            message(`Sending ${name} to your FM-1…`);
          }
          return approved;
        }, progress);
      if (slot === null) {
        track("cancelled");
        message("Lesson installation cancelled.");
        watchRestart(access, unit.link);
      } else {
        setDiagnostics(null);
        track("done");
        installCount("lessons-sent/" + course.id);
        stage("complete", "Setup complete. Your FM-1 is ready to play.");
        message(`Your lessons are ready. ${course.title} is installed on your FM-1.`);
      }
    } catch (error) {
      stage("lessons", "Lesson installation did not finish. See the lesson step below.");
      throw error;
    } finally { unit.link.close(); }
  }));
}
