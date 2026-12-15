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
      "A course is already installed. You can send your chosen course to replace it.",
      "The last lesson transfer was interrupted. Send your chosen course again.",
      "All four sound slots are in use. Open the SLOOP editor to free space for a course."
    ];
    stage("lessons", kind === 0 ? "TATER is installed. There are no lessons on your FM-1 yet. Send your chosen course." : "TATER is running. " + text[kind]);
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
  // A cached installer from before the catalogue contains just the default pack.
  const courses = spec.courses ?? [{id: "default", title: "the lessons", course: spec.course, courseSHA: spec.courseSHA}];
  const choice = el("course-choice");
  const languages = el("lesson-languages");
  const courseName = course => course.author ? `${course.title} by ${course.author}` : course.title;
  const courseLabel = course => {
    const count = Number.isInteger(course.count) ? ` · ${course.count} ${course.count === 1 ? "lesson" : "lessons"}` : "";
    return (course.label ?? course.title + count) + (course.author ? ` by ${course.author}` : "");
  };
  let selected = courses[0];
  function selectCourse(id, explicit = false) {
    const course = courses.find(entry => entry.id === id);
    if (!course || api.busy()) {
      if (choice) choice.value = selected.id;
      return;
    }
    if (course !== selected) {
      el("tater-status").textContent = "";
      el("tater-bar").value = 0;
      if (setup.dataset.stage === "complete")
        stage("lessons", "Send your newly selected course to your FM-1.");
    }
    selected = course;
    if (explicit) lessonCount("selected", course);
    if (choice) choice.value = course.id;
    if (languages) {
      for (const input of languages.elements) input.checked = input.value === course.id;
    }
    const summary = el("selected-course");
    if (summary) summary.textContent = courseLabel(course);
    const credits = el("selected-credits");
    if (credits) credits.href = "credits.html#credits-" + course.id;
    for (const outline of document.querySelectorAll("[data-parts-for]"))
      outline.hidden = outline.dataset.partsFor !== course.id;
  }
  if (choice) {
    choice.replaceChildren(...courses.map(course => new Option(courseLabel(course), course.id)));
    // Offer both languages at a glance. Keep the full picker for other courses.
    const pair = languages && courses.length === 2 &&
      [...languages.elements].every(input => courses.some(c => c.id === input.value));
    if (languages) {
      languages.hidden = !pair;
      languages.addEventListener("change", event => selectCourse(event.target.value, true));
    }
    el("course-picker").hidden = courses.length < 2 || pair;
    choice.addEventListener("change", () => selectCourse(choice.value, true));
  }
  const requested = new URLSearchParams(location.search).get("lang");
  const initial = requested === "fr" && courses.find(c => c.id === "make-a-song-fr");
  selectCourse(initial ? initial.id : selected.id);
  for (const link of document.querySelectorAll("a[data-course-id]")) {
    link.addEventListener("click", event => {
      if (api.busy()) event.preventDefault();
      else selectCourse(link.dataset.courseId, true);
    });
  }
  installCount();
  for (const id of ["firmware-download", "firmware-mirror"])
    el(id)?.addEventListener("click", () => installCount("firmware-download"));
  // A direct link or a scroll can reach a section without a navigation click.
  if (typeof IntersectionObserver === "function") {
    const views = new IntersectionObserver(entries => {
      for (const {target, isIntersecting} of entries) {
        if (!isIntersecting) continue;
        views.unobserve(target);
        lessonCount("view/" + target.id);
      }
    });
    for (const id of ["tater-course", "lesson-catalog", "create-lessons"]) {
      if (el(id)) views.observe(el(id));
    }
  }
  for (const link of document.querySelectorAll("a[data-lesson-action]")) {
    link.addEventListener("click", () => lessonCount(link.dataset.lessonAction));
  }
  for (const link of document.querySelectorAll("a.course-credits")) {
    link.addEventListener("click", () => {
      const course = courses.find(c => link.hash === "#credits-" + c.id);
      if (course) lessonCount("credits", course);
    });
  }
  async function fetchChecked(url, hash) {
    const r = await fetch(url, {cache: "no-cache"});
    if (!r.ok) throw new Error("The file could not be downloaded. Reload this page and try again.");
    const bytes = new Uint8Array(await r.arrayBuffer());
    if (await api.sha256hex(bytes) !== hash) throw new Error("The downloaded file does not match this release. Reload the page and try again.");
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
  function findTater(access) {
    return find(access, async link => {
      try {
        const id = await exchange(link, 0, [], 600);
        return String.fromCharCode(...id) === "\x01sloop-2.8.5\0";
      } catch { return false; }
    });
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
    if (api.busy()) return;
    const track = prefix === "boot" ? action => installCount("install-" + action)
      : action => lessonCount("send-" + action, selected);
    track("attempt");
    const message = value => { el(prefix + "-status").textContent = value; };
    const progress = percent => { el(prefix + "-bar").value = percent; };
    let nextFocus = prefix === "boot" ? boot : send;
    stopWatching();
    api.lock(true); boot.disabled = send.disabled = true;
    for (const part of ["boot", "tater"]) {
      el(part + "-status").textContent = "";
      el(part + "-bar").value = 0;
    }
    const checkingMessage = "Checking the connected FM-1…";
    const checkStage = prefix === "boot" ? "firmware" : "lessons";
    stage(checkStage, checkingMessage);
    if (choice) choice.disabled = true;
    if (languages) languages.disabled = true;
    try {
      if (!navigator.requestMIDIAccess || !window.isSecureContext)
        throw new Error("Open this page over HTTPS or localhost in Chrome or Edge to use MIDI.");
      const access = await navigator.requestMIDIAccess({sysex: true});
      if (checkingRestart) await checkingRestart; // One reader per MIDI input.
      nextFocus = (await handle(access, message, progress, track)) ?? nextFocus;
    } catch (e) {
      track("failed");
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
      if (choice) choice.disabled = false;
      if (languages) languages.disabled = false;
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
    const device = await find(access, link => readLoader(link, api));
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
      stage("lessons", "Firmware installed. Keep USB connected. When TATER appears on your FM-1, send the course below to finish setup.");
      watchRestart(access);
      return courseTitle;
    } finally { device.link.close(); }
  }));
  send.addEventListener("click", () => operate("tater", async (access, message, progress, track) => {
    const course = selected;
    const name = courseName(course);
    message(`Checking ${name} and the connected FM-1…`);
    const bytes = await fetchChecked(course.course, course.courseSHA);
    courseHeader(bytes);
    const unit = await findTater(access);
    if (!unit) throw new Error("No matching TATER firmware replied. Start TATER for SLOOP 2.8.5 on your FM-1 and check the USB cable.");
    try {
      stopWatching();
      stage("lessons", "TATER is running. Send your chosen course to your FM-1.");
      const slot = await sendLessons(bytes, (op, args) => exchange(unit.link, op, args),
        async ({kind}) => {
          describeLessons(kind);
          const question = kind === 1 ? `Replace the course on your FM-1 with ${name}? This will reset your lesson progress.` :
                           kind === 2 ? `Retry sending ${name} from the beginning?` :
                                        `Send ${name} to your FM-1?`;
          const approved = await confirmWrite(question, kind === 1 ? "Replace course" : "Send lessons");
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
