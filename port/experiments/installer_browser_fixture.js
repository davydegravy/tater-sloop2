// SPDX-License-Identifier: GPL-3.0-only
// Injected into a private copy of the generated page by installer_browser.py.
// No browser ever asks the operating system for MIDI access in this fixture.
(() => {
  const assert = (ok, what) => { if (!ok) throw new Error(what); };
  const bits = (a, width, outWidth) => {
    const out = []; let acc = 0, n = 0;
    for (const v of a) {
      acc |= v << n; n += width;
      while (n >= outWidth) { out.push(acc & ((1 << outWidth) - 1)); acc >>>= outWidth; n -= outWidth; }
    }
    if (width === 8 && n) out.push(acc);
    return out;
  };
  const frame = (cmd, b) => [240, ...bits([0, 89, cmd, b.length & 255, b.length >> 8, 0, ...b,
    ~b.reduce((s,v) => s+v, 0) & 255], 8, 7), 247];
  const unpackEditor = bytes => {
    let out = [];
    for (let i=0; i<bytes.length; i+=8)
      bytes.slice(i+1,i+8).forEach((v,j) => out.push(v | (((bytes[i] >> j) & 1) << 7)));
    return out;
  };
  const txt = s => Array.from(new TextEncoder().encode(s));
  const u32 = v => [v & 255, (v >>> 8) & 255, (v >>> 16) & 255, v >>> 24];
  const delay = ms => new Promise(r => setTimeout(r, ms));
  let preset, requests, slot, written, chip, key, prompts, approve, upgrades, repoBytes, courseBytes, replyError, changes;
  let range, logical, replies, capacity, refuseFirmware;
  let samples, lists, erases, destination, fault;
  const input = {id:"test-in", type:"input", name:"FM-1", state:"connected", open:async()=>{}, onmidimessage:null};
  const reply = bytes => queueMicrotask(() => input.onmidimessage?.({data:Uint8Array.from(bytes)}));
  const nextRead = () => {
    const [addr,n] = range.shift();
    reply(frame(48, [3, ...u32(addr), n & 255, n >> 8, 0]));
  };
  const output = {id:"test-out", type:"output", name:"FM-1", state:"connected", open:async()=>{}, send(bytes) {
    const b = Array.from(bytes);
    if (b[1] === 125 && b[2] === 70 && b[3] === 76 && b[4] === 34) {
      lists++;
      const ids = [0,1,2,3,4,5,6,7,8,9,32,33,34,35];
      const records = ids.flatMap(id => {
        const present = id < 10 || samples[id - 32];
        const crc = fault === "changed" && lists > 1 && id === 33 ? 2 : 1;
        return [id,0,present ? 6 : 0,0,0,0,present ? crc : 0,0,0,0,0];
      });
      if (fault === "truncated") records.pop();
      reply([240,125,70,76,34,0,ids.length,...records,247]); return;
    }
    if (b[1] === 125 && b[2] === 70 && b[3] === 76 && b[4] === 14) {
      erases.push(b[5]);
      assert(approve && prompts.length === 1 && prompts[0].includes("one sound slot") &&
             lists === 2 && b.length === 7 && b[5] === destination && slot.every(x => x === 3),
             "one explicit overwrite approval, checked twice");
      if (!fault) slot[b[5]] = 0;
      reply([240,125,70,76,14,fault === "wrong-slot" ? 0 : b[5],fault === "refused" ? 1 : 0,247]); return;
    }
    if (b[1] === 125 && b[2] === 70 && b[3] === 76 && b[4] === 78) {
      const op = b[5], args = b.slice(6,-1);
      requests.push(op);
      if (preset === "boot" || (preset === "missed" && requests.length === 1)) return;
      let answer = [], status = 0;
      if (op === 0) answer = [1,...txt(preset === "wrong" ? "unknown-fit" : "sloop-2.8.5"),0];
      if (op === 14) answer = preset === "old" ? [1] : preset === "previous" ? [1,2,3,4] :
        preset === "echo" ? [1,2,3,4,0x40] : [1,2,3,4,0x40,0x41];
      if (op === 2) answer = (changes && requests.filter(v => v === 2).length > 1) ? [3,3,3,3] : slot;
      if (op === 3) {
        assert(document.getElementById("course-title").textContent === "Sending your lessons", "lesson write shows progress");
        assert(document.getElementById("pack-choices").disabled, "pack locked during transfer");
        assert(args[0] === destination && slot[destination] !== 3, "unexpected destination");
        written = unpackEditor(args.slice(1)); slot[destination] = 2;
      }
      if (op === 4) {
        if (replyError) { status = 4; replyError = false; }
        else { assert((args[1] | args[2] << 7 | args[3] << 14) === written.length-32, "page offset"); written.push(...unpackEditor(args.slice(4))); }
      }
      if (op === 5) { assert(written.length === courseBytes.length && written.every((v,i)=> v === courseBytes[i]), "course bytes"); slot[destination] = 1; }
      const packet = [240,125,70,76,78,op,status,...answer,247];
      if (preset === "slow" && requests.length === 1) setTimeout(() => reply(packet), 900);
      else reply(packet);
      return;
    }
    if (b[1] === 34) {
      upgrades++;
      assert(preset === "boot", "firmware write requires MIDI MODE");
      if (refuseFirmware) { reply(frame(0, [23])); return; }
      range = [[0,512],[512,512],[logical.length-128,256],[0xf0000000,8]];
      nextRead(); return;
    }
    const m = bits(b.slice(1,-1),7,8), cmd=m[2];
    if (cmd === 18 && preset === "boot") reply(frame(18,[...txt("MBOOT"),1,1,1,key&255,key>>8,...u32(capacity),...u32(chip),...Array(10).fill(0),...txt("2.4"),0]));
    if (cmd === 48) {
      const addr = (m[7] | m[8]<<8 | m[9]<<16 | m[10]<<24) >>> 0, data=m.slice(14,-1);
      if (addr === 0xf0000000) {
        assert(data[0] === 115 && data[7] === 0, "finish response");
      } else {
        assert(data.every((v,i)=> v === (logical[addr+i] ?? 255)), "markerless package at "+addr);
        assert(m[6] === 3, "request flags"); replies++;
      }
      if (range.length) nextRead();
    }
  }};
  for (const port of [input, output]) {
    const events = new EventTarget();
    for (const method of ["addEventListener", "removeEventListener", "dispatchEvent"])
      port[method] = events[method].bind(events);
  }
  const nativeFetch = globalThis.fetch.bind(globalThis);
  // Leave the narrow run on localhost. Simulate the two public URL forms
  // without moving the page, contacting GoatCounter or opening a MIDI port.
  const local = location.search === "?compact";
  const publicPath = "/tater-sloop2/webapp/installer/";
  const counts = [];
  if (!local) {
    const page = "https://davydegravy.github.io" + publicPath + (location.search ? "index.html" : "");
    Object.defineProperty(document, "URL", {value: page + "?private=1#private"});
    Object.defineProperty(document, "referrer", {value: "https://example.org/private?token=secret"});
  }
  let corrupt = false, substitute = null;
  globalThis.fetch = async (...args) => {
    const url = new URL(args[0], location.href);
    if (url.origin !== location.origin) {
      counts.push({url, options: args[1]});
      throw new TypeError("Analytics blocked");
    }
    const resp = await nativeFetch(...args);
    if (substitute && String(args[0]).endsWith(".tater")) return new Response(substitute);
    if (corrupt && String(args[0]).endsWith(".tater")) {
      const data = new Uint8Array(await resp.arrayBuffer()); data[42] ^= 1;
      return new Response(data);
    }
    return resp;
  };
  const access = new EventTarget();
  access.inputs = new Map([[input.id, input]]);
  access.outputs = new Map([[output.id, output]]);
  Object.defineProperty(navigator, "requestMIDIAccess", {value:async opts => {
    assert(opts.sysex, "SysEx permission"); return access;
  }});
  Object.defineProperty(navigator, "serviceWorker", {value:{register:async()=>{}}});
  const events = () => counts.filter(c => c.url.searchParams.has("e")).map(({url}) =>
    url.hostname.split(".")[0] + ":" + url.searchParams.get("p"));
  function checkCounts() {
    if (local) return assert(!counts.length, "no counts on localhost");
    for (const {url, options} of counts) {
      assert(["https://tater-sloop2.goatcounter.com/count", "https://tater-lessons.goatcounter.com/count"]
             .includes(url.origin + url.pathname), "expected counting endpoint");
      const q = url.searchParams;
      assert(q.get("rnd") && !options.body && options.credentials === "omit" &&
             options.referrerPolicy === "no-referrer" && options.mode === "no-cors", "private counter request");
      if (q.has("e")) assert(q.get("e") === "true" && [...q.keys()].sort().join() === "e,p,rnd" &&
          /^[a-z0-9/-]+$/.test(q.get("p")), "only event names and catalog IDs");
    }
    const visits = counts.filter(c => !c.url.searchParams.has("e"));
    assert(visits.length === 1 && visits[0].url.hostname === "tater-sloop2.goatcounter.com", "one installer visit");
    const q = visits[0].url.searchParams;
    assert([...q.keys()].sort().join() === "p,r,rnd,t" && q.get("p") === publicPath &&
           q.get("t") === document.title && q.get("r") === "https://example.org", "no private URLs in visit");
    for (const id of ["tater-course", "create-lessons"])
      assert(events().filter(e => e === "tater-lessons:sloop2/view/" + id).length <= 1, "one view per section");
  }
  async function check() {
    const spec = JSON.parse(document.querySelector('script[type="module"]').textContent.match(/^const spec = (\{[^\n]*\});$/m)[1]);
    repoBytes = new Uint8Array(await (await nativeFetch(spec.firmware)).arrayBuffer());
    const courses = spec.courses;
    assert(courses.map(c => c.id).join() === window.expectedCourseIds.join(), "expected published catalogue");
    const first = courses[0];
    assert(first.id === "make-a-song" && first.title === "Learn How to Make a Song" &&
           first.author === "Davy DeGravy" && first.count === 30, "credited English course");
    const fetchPack = async course => {
      const response = await nativeFetch(course.course);
      assert(response.ok, "course file available: " + course.title);
      return new Uint8Array(await response.arrayBuffer());
    };
    const firstBytes = await fetchPack(first);
    assert(firstBytes[4] === 3, "pack with the fresh final project declares the required transfer header");
    courseBytes = firstBytes;
    logical = repoBytes.filter((_,i) => i >= 960 || (i % 48) !== 47);
    const el=id=>document.getElementById(id);
    await document.fonts.ready;
    const tot=document.querySelector(".hero img");
    assert(tot.naturalWidth === 1254 && tot.naturalHeight === 1254, "square TATER artwork");
    const iconLink = document.querySelector('head link[rel~="icon"][href="tater-icon.png"][type="image/png"][sizes~="64x64"]');
    assert(iconLink, "TATER tab icon link");
    const icon = new Image();
    icon.src = iconLink.href;
    await icon.decode();
    assert(icon.naturalWidth === 64 && icon.naturalHeight === 64, "loaded 64-pixel TATER tab icon");
    assert(Array.from(document.fonts).some(face=>face.family.includes("Google Sans") && face.status==="loaded"),
           "installer Google Sans loaded");
    const installLabel = "Install TATER for SLOOP 2.8.5";
    assert(document.querySelector(".hero h1").innerText.trim() === "TATER for SLOOP 2.8.5", "firmware title");
    assert(document.querySelector('.hero a[href="#install"]').innerText.trim() === installLabel, "firmware install link");
    const download = document.getElementById("firmware-download");
    assert(download && download.hasAttribute("download") && download.getClientRects().length, "visible manual download");
    assert(download.href === new URL(spec.firmware, location.href).href &&
           download.download === "tater-sloop-2.8.5.fwsc", "manual download matches installed build");
    assert(!el("firmware-mirror") && download.closest("p").nextElementSibling?.tagName === "FOOTER",
           "one manual download just above the footer");
    const beforeDownload = counts.length;
    download.addEventListener("click", event => event.preventDefault(), {once:true});
    download.click();
    assert(counts.length === beforeDownload + (local ? 0 : 1) &&
           (local || events().at(-1) === "tater-sloop2:firmware-download"), "one manual download click, none locally");
    assert(el("tater-boot").innerText.trim() === installLabel && !el("go"), "one firmware install route");
    assert(!/Teachie\s+Beachie/i.test(document.querySelector(".hero").innerText), "framework hero stays separate from the Teachie Beachie course");
    const authoring = el("create-lessons");
    const authoringHeading = document.querySelector('#create-lessons:is(h2,h3), #create-lessons :is(h2,h3)');
    const authoringLink = document.querySelector('a[href="#create-lessons"]');
    assert(authoringHeading && /lesson/i.test(authoringHeading.innerText) && authoringLink &&
           /lesson/i.test(authoringLink.innerText) && /SLOOP/i.test(authoring.innerText), "SLOOP lesson authoring");
    const builds = el("tater-builds");
    assert(document.querySelector('a[href="#tater-builds"]') && builds &&
           builds.querySelector('a[href="https://davydegravy.github.io/tater-coralflower-8.0.1-fm1/"]')?.textContent.includes("CoralFlower 8.0.1"),
           "live CoralFlower installer");
    assert(document.querySelector('a[href="https://github.com/davydegravy/tater-fm1"]'), "TATER toolkit");
    assert(authoring.querySelector('a[href^="https://github.com/davydegravy/tater-sloop2/issues/new"]'), "submit a lesson");
    const choices = el("pack-choices"), summary = el("selected-description");
    assert(!events().some(e => e.includes("/selected/")), "default pack is not an explicit choice");
    assert(document.querySelector("footer").textContent.includes("GoatCounter"), "counter disclosure");
    assert(el("tater-course").contains(choices) && choices.contains(el("lesson-catalog")) &&
           document.querySelector('.section-links a[href="#tater-course"]') &&
           !document.querySelector(".catalog-list, a[data-course-id]"), "one pack list, including the old bookmark");
    assert(choices instanceof HTMLFieldSetElement && !document.querySelector('input[type="file"]'), "published pack selection");
    const one = courses.find(c => c.id === "one-step-early");
    const french = courses.find(c => c.id === "make-a-song-fr");
    const choose = id => choices.querySelector('input[value="' + id + '"]');
    const checkedId = () => choices.querySelector("input:checked")?.value;
    assert(one?.title === "One Step Early" && one.count === 1 && one.author === first.author, "standalone groove");
    assert(french?.count === 30 && french.author === first.author, "French course");
    assert(new Set([first.courseSHA, one.courseSHA, french.courseSHA]).size === 3, "three independent packs");
    assert(choices.elements.length === courses.length, "all published packs");
    const countLabel = course => course.count + (course.count === 1 ? " lesson" : " lessons");
    const parts = ["your first beat", "notes and chords", "effects and sound", "make a song"];
    function checkParts(list, where) {
      assert(list && list.children.length === 4, "four course parts in " + where);
      [...list.children].forEach((item,i) => {
        const range = ["1–7", "8–15", "16–23", "24–30"][i];
        assert(item.tagName === "LI" && item.querySelector("strong")?.textContent.toLowerCase() === parts[i] &&
               item.textContent.includes("lessons " + range) && item.querySelector("span")?.textContent.trim().length > 15,
               "named part, lesson range and short description in " + where + ": " + item.textContent);
      });
    }
    const authorOnly = () => !document.querySelector('a[href*="credits.html"], [data-lesson-action="credits"]') &&
      !/\bcredits?\b/i.test(document.body.innerText);
    assert(authorOnly() && !decodeURIComponent(authoring.querySelector('[data-lesson-action="share"]').href).includes("credits"),
           "plain author names without lesson credit links or submission prompts");
    // Old bookmarks should still work without a link from the installer.
    const creditsFile = await nativeFetch("credits.html");
    assert(creditsFile.ok, "previous author page URL still works");
    const credits = new DOMParser().parseFromString(await creditsFile.text(), "text/html");
    assert(credits.querySelector('a[href="./#tater-course"]'), "credits page returns to step 2");
    const offline = await (await nativeFetch("../sw.js")).text();
    assert(JSON.parse(offline.match(/^const FILES = (\[[^\n]+?\]);/m)[1]).includes("installer/credits.html"),
           "credits page is available offline");
    assert(credits.querySelector("h1").textContent === "Lesson authors", "bookmarked author page title");
    for (const [i, course] of courses.entries()) {
      const option = choices.elements[i], label = option.labels[0];
      const details = label.querySelector(".pack-details").textContent;
      assert(details.startsWith(countLabel(course)), "lesson count for " + course.title);
      assert(option.type === "radio" && option.value === course.id && option.getClientRects().length &&
             label.querySelector("strong").textContent === course.title && !label.querySelector("a") &&
             (!course.author || label.querySelector(".pack-name span")?.textContent === "By " + course.author),
             "visible pack choice: " + course.title);
      const section = credits.getElementById("credits-" + course.id);
      assert(section?.querySelector("h2")?.textContent.startsWith(course.title + " · " + details) &&
             section.querySelector('a[href="./?pack=' + course.id + '#tater-course"]'), "pack credits for " + course.title);
      assert(offline.includes(course.course.slice(3)), "offline pack: " + course.title);
      if ([first, one, french].includes(course)) {
        assert(section.querySelector(".author-credit h3")?.textContent === "Davy DeGravy" &&
               section.querySelector(".credit-scope")?.textContent === (course === one ? "Lesson 1" : "All 30 lessons"),
               "Davy DeGravy credited for every lesson");
        assert(details.includes(course === french ? "French (Français)" : "English"), "language for " + course.title);
      }
      if (course === first) assert(section.textContent.includes("Teachie Beachie"), "origin of the starter series");
      if (course.id === "browser-fixture") {
        assert(!label.textContent.includes("Teachie Beachie"), "guest listing has its own identity");
        const byName = name => [...section.querySelectorAll(".author-credit")].find(card => card.querySelector("h3")?.textContent === name);
        const one = byName("Guest <em>One</em>"), two = byName("Guest Two");
        assert(byName("Guest author"), "catalog byline is preserved in credits");
        assert(one && one.textContent.includes("Loops & <b>fills</b>.") && !one.querySelector("em, b") &&
               one.querySelector(".credit-scope")?.textContent === "Lesson 1", "escaped author name and lesson-specific bio");
        assert(one.querySelector("a.author-video")?.textContent === "Watch <em>this</em>" &&
               one.querySelector("a.author-video")?.getAttribute("href") === "https://youtu.be/abcdefghijk" &&
               !one.querySelector(".author-channel"), "optional named YouTube video without a channel");
        assert(two && two.querySelector(".credit-scope")?.textContent === "Lesson 1" &&
               two.querySelector(".author-channel")?.getAttribute("href") === "https://www.youtube.com/@guest" &&
               !two.querySelector(".author-video"), "course-wide author with a channel and no video");
      }
    }
    const selectionIs = course => {
      const outlines = el("tater-course").querySelectorAll("details[data-parts-for]:not([hidden])");
      if (course === first || course === french) {
        assert(outlines.length === 1 && outlines[0].dataset.partsFor === course.id, "only the selected outline");
        const outline = outlines[0], toggle = outline.querySelector("summary");
        assert(!outline.open && toggle.getClientRects().length, "compact outline for " + course.title);
        toggle.click();
        checkParts(outline.querySelector("ol.course-parts"), course.title);
        toggle.click();
      } else if (outlines.length) return false;
      return checkedId() === course.id && summary.innerText === course.description && authorOnly();
    };
    assert(document.documentElement.scrollWidth <= innerWidth + 1, "pack choices fit on screen");
    if (location.search.startsWith("?pack=")) {
      assert(selectionIs(one) && !requests?.length && !prompts?.length, "shared link selects the standalone lesson without a transfer");
      return;
    }
    if (location.search === "?lang=fr") {
      assert(selectionIs(french) && choose(french.id).checked && el("course-title").textContent === "2. Send your lessons" &&
             el("tater-send").textContent === "Send lessons to my FM-1", "French lessons, English installer");
      return;
    }
    assert(selectionIs(first) && choose(first.id).checked && !choose(french.id).checked, "English is the default");
    assert(el("install") && el("tater-course") && document.querySelectorAll(".gallery img").length === 4, "installer navigation and lesson screens");
    const midiPanel = el("midi-panel"), midiTest = el("midi-test");
    assert(el("midi-toggle").hidden && midiPanel.hidden && !midiTest.getClientRects().length, "diagnostics hidden before discovery fails");
    const stage = () => el("install").dataset.stage;
    const setup = () => el("setup-status").textContent;
    const emptyLessons = () => /no lessons/i.test(setup());
    const reset = (kind = "course") => {
      preset = kind; requests = []; slot = [3,0,3,3]; written = []; prompts = []; approve = true;
      lists = 0; erases = []; destination = 1; samples = [0,0,0,0]; fault = "";
      replyError = false; changes = false; corrupt = false; upgrades = 0; replies = 0;
      key = 0x980f; chip = 0x856014; capacity = 1048576; refuseFirmware = false;
    };
    const until = async (check, what) => {
      for (let i = 0; i < 3000; i++) { if (check()) return; await delay(10); }
      throw new Error("Timed out waiting for " + what + ". Dialog open: " + el("tater-dialog").open +
                      ", last choice: " + el("tater-dialog").returnValue + ". " + setup() + " " + el("tater-status").textContent);
    };
    const dialog = el("tater-dialog");
    assert(dialog instanceof HTMLDialogElement && !dialog.open && dialog.getAttribute("aria-labelledby") === "dialog-title" &&
           dialog.getAttribute("aria-describedby") === "dialog-message", "accessible in-page confirmation");
    const visibleMessages = [];
    const collectMessages = () => {
      for (const id of ["boot-status", "tater-status", "setup-status", "dialog-message"]) {
        visibleMessages.push(el(id).textContent);
      }
    };
    const textObserver = new MutationObserver(collectMessages);
    for (const id of ["boot-status", "tater-status", "setup-status", "dialog-message"]) {
      textObserver.observe(el(id), {childList:true, subtree:true, characterData:true});
    }
    const press=async(id,expected)=>{
      visibleMessages.length = 0;
      const transfers = () => events().filter(e => e.startsWith("tater-sloop2:") || e.includes("/send-"));
      const before = transfers().length, dialogs = prompts.length, pack = checkedId();
      // A real pointer or keyboard activation focuses its control before a modal opens.
      el(id).focus(); el(id).click();
      await until(() => {
        if (dialog.open) {
          assert(dialog.matches(":modal") && el("dialog-title").innerText.trim(), "labeled modal shown");
          prompts.push(el("dialog-message").innerText);
          if (lists) {
            assert(document.activeElement === el("dialog-cancel") && !erases.length &&
                   el("dialog-proceed").innerText === "Overwrite and send" &&
                   !dialog.querySelector("select, input") && dialog.scrollWidth <= dialog.clientWidth + 1,
                   "one clear overwrite warning with Cancel focused and no slot picker");
            if (fault === "replug") { connection("disconnected"); connection("connected"); }
          }
          el(approve ? "dialog-proceed" : "dialog-cancel").click();
        }
        return !el(id).disabled;
      }, id + " to report " + expected);
      const msg = el(id === "tater-boot" ? "boot-status" : "tater-status").textContent;
      assert(msg.includes(expected), id + " expected " + expected + "; got " + msg);
      const boot = id === "tater-boot";
      const success = expected === (boot ? "Firmware sent" : "Your lessons are ready");
      const actions = ["attempt"];
      if (prompts.length > dialogs && approve) actions.push("confirmed");
      actions.push(success ? "done" : expected === "cancelled" ? "cancelled" : "failed");
      const wanted = actions.map(a => boot ? "tater-sloop2:install-" + a : "tater-lessons:sloop2/send-" + a + "/" + pack);
      if (!boot && success) wanted.push("tater-sloop2:lessons-sent/" + pack);
      assert(transfers().slice(before).join() === (local ? "" : wanted.join()), "counts for " + id + " " + expected);
      collectMessages();
      const technical = /\b(?:JEDEC|Puya|P25Q80|UC25HQ80|0x[0-9a-f]+|chip key|flash chip|FM-1_900|status \d+)\b|https?:\/\/|davydegravy\.github\.io/i;
      assert(!visibleMessages.some(s => technical.test(s)), "friendly installer wording: " + visibleMessages.find(s => technical.test(s)));
    };
    const connection = state => {
      input.state = output.state = state;
      for (const port of [input, output]) {
        port.dispatchEvent(new Event("statechange"));
        access.dispatchEvent(Object.assign(new Event("statechange"), {port}));
      }
    };
    const nextTitle = el("course-title"), sendButton = el("tater-send");
    const fontSize = node => parseFloat(getComputedStyle(node).fontSize);
    const isNext = () => /next.*send your lessons/i.test(nextTitle.innerText);
    const assertHandoff = () => {
      assert(isNext() && nextTitle.getClientRects().length, "send lessons is the visible next action");
      assert(fontSize(nextTitle) >= fontSize(document.querySelector(".hero h1")) &&
             fontSize(nextTitle) >= fontSize(document.body) * 1.8, "post-install heading leads the page");
      assert(!sendButton.disabled && sendButton.getClientRects().length, "send button remains available");
      assert(document.activeElement === nextTitle, "firmware handoff focuses the next heading (focus was " + (document.activeElement?.id || document.activeElement?.tagName) + ")");
      const titleBox = nextTitle.getBoundingClientRect(), buttonBox = sendButton.getBoundingClientRect();
      assert(titleBox.top >= 0 && titleBox.bottom < innerHeight, "next action is scrolled into view");
      if (innerHeight >= 700) assert(buttonBox.bottom <= innerHeight, "send button fits below the heading");
      assert(document.documentElement.scrollWidth <= innerWidth + 1, "no horizontal overflow");
    };
    assert(!isNext(), "prominent next step only after a handoff");
    assert(stage() === "firmware" && !emptyLessons() && el("learn-next").hidden, "initial device state is unknown");
    assert(!el("tater-send").disabled && el("tater-send").innerText === "Send lessons to my FM-1",
           "returning FM-1 owners can send lessons directly");
    reset(); await press("tater-send","Your lessons are ready");
    assert(requests.includes(5) && prompts.length === 1 && prompts[0].includes(first.title) &&
           !prompts[0].includes("USR") && !lists && !erases.length && stage() === "complete" && !el("learn-next").hidden,
           "complete only after saving the selected course");
    assert(nextTitle.textContent === "Your lessons are ready", "completed transfer no longer asks for the next step");
    choose(one.id).click();
    assert(selectionIs(one) && el("learn-next").hidden && location.hash === "#tater-course" &&
           new URLSearchParams(location.search).get("pack") === one.id, "shareable standalone pack selection");
    courseBytes = await fetchPack(one);
    assert(courseBytes[4] === 1 && courseBytes[38] === 1, "single lesson transfer");
    reset(); slot[1] = 1;
    await press("tater-send", "Your lessons are ready");
    assert(requests.includes(5) && prompts[0].includes(one.title) && prompts[0].includes(one.author) &&
           prompts[0].includes("reset"), "One Step Early byte-for-byte transfer with author and warning");
    choose(first.id).click();
    assert(selectionIs(first), "switch to English");
    choose(french.id).click();
    assert(selectionIs(french) && document.documentElement.scrollWidth <= innerWidth + 1, "French fits on screen");
    assert(new URLSearchParams(location.search).get("pack") === french.id &&
           sendButton.innerText === "Send lessons to my FM-1", "shareable French selection");
    courseBytes = await fetchPack(french);
    assert(courseBytes[4] === 3 && courseBytes.length !== firstBytes.length, "distinct French transfer");
    reset(); slot[1] = 1; approve = false;
    await press("tater-send", "cancelled");
    assert(!requests.includes(3) && prompts[0].includes(french.title) && prompts[0].includes("reset") &&
           el("dialog-cancel").innerText === "Cancel", "English warning before replacing lessons");
    approve = true;
    await press("tater-send", "Your lessons are ready");
    assert(requests.includes(5) && !el("learn-next").hidden && selectionIs(french), "French byte-for-byte transfer");
    choose(first.id).click();
    assert(selectionIs(first) && el("learn-next").hidden, "return to English");
    courseBytes = firstBytes;
    reset(); slot[1] = 1; await press("tater-send", "Your lessons are ready");
    assert(prompts[0].includes(first.title) && !prompts[0].includes(french.title), "restore English pack");
    const guest = courses.find(c => c.id === "browser-fixture");
    if (guest) {
      choose(guest.id).click();
      assert(selectionIs(guest) && location.hash === "#tater-course", "choose guest lesson in step 2");
      assert(events().includes("tater-lessons:sloop2/selected/browser-fixture"), "guest catalog selection");
      const clickOnly = link => {
        link.addEventListener("click", e => e.preventDefault(), {once:true});
        link.click();
      };
      for (const action of ["lesson-guide", "video-guide", "authoring-tools", "share"]) {
        clickOnly(document.querySelector(`[data-lesson-action="${action}"]`));
        assert(events().includes("tater-lessons:sloop2/" + action), "link count for " + action);
      }
      const otherBytes = await fetchPack(guest);
      assert(guest.author === "Guest author" && guest.count === 1 && guest.courseSHA !== first.courseSHA &&
             otherBytes.length !== firstBytes.length, "two different compatible packs");
      assert(otherBytes[4] === 1, "guest pack keeps the compatible transfer header");
      courseBytes = otherBytes;
      reset("previous"); slot[1] = 1; approve = false;
      await press("tater-send", "cancelled");
      assert(!requests.includes(3) && prompts.length === 1 && /replace/i.test(prompts[0]) &&
             /reset/i.test(prompts[0]) && prompts[0].includes(guest.title) && prompts[0].includes(guest.author),
             "cancel replacing installed lessons with the chosen pack");
      approve = true;
      await press("tater-send", "Your lessons are ready");
      assert(requests.includes(5), "previous format-4 firmware still accepted the complete guest pack without echo throw");
      reset(); substitute = firstBytes;
      await press("tater-send", "does not match this release");
      substitute = null;
      assert(!requests.length && !prompts.length, "refuse a valid but different pack before MIDI");
      choose(first.id).click();
      assert(events().includes("tater-lessons:sloop2/selected/make-a-song"), "pack selection");
      assert(selectionIs(first) && !el("tater-status").textContent && el("tater-bar").value === 0,
             "change packs using the selector");
      courseBytes = firstBytes;
      reset(); slot[1] = 1;
      await press("tater-send", "Your lessons are ready");
      assert(requests.includes(5), "transferred the release course again");
      return;
    }
    const full = (sounds, expectedSlot) => {
      reset(); slot.fill(3); samples = sounds; destination = expectedSlot;
    };
    full([0,0,0,0], 3); approve = false;
    await press("tater-send","cancelled");
    assert(prompts.length === 1 && prompts[0].includes("permanently erase what’s in it") && !prompts[0].includes("USR") &&
           !erases.length && !requests.includes(3), "hidden data protected on cancel");
    for (const [sounds, k] of [[[0,0,0,0],3], [[1,0,1,1],1], [[0,1,1,1],0], [[1,1,1,1],1]]) {
      full(sounds,k);
      await press("tater-send","Your lessons are ready");
      assert(prompts.length === 1 && prompts[0].includes("lessons need space on your FM-1") &&
             prompts[0].includes("permanently erase") && !visibleMessages.some(s => /USR[1-4]/.test(s)) &&
             prompts[0].includes("sound or drum kit") === !!sounds[k] && erases.join() === String(k) &&
             slot.every((s,i) => s === (i === k ? 1 : 3)), "one slot replaced without a slot picker");
    }
    if (local) {
      assert(matchMedia("(max-width: 660px)").matches, "testing the narrow installer layout");
      reset("boot"); await press("tater-boot", "Firmware sent"); assertHandoff();
      reset(); await press("tater-send", "Your lessons are ready");
      assert(stage() === "complete" && !isNext(), "narrow installer completes at the lesson step");
      return;
    }
    reset(); slot=[3,3,0,3];approve=false; await press("tater-send","cancelled"); assert(!requests.includes(3) && prompts[0].includes(first.title),"cancel before saving to alternate slot");
    reset(); slot[1]=1;approve=false; await press("tater-send","cancelled"); assert(!requests.includes(3) && prompts[0].includes("reset"),"existing progress");
    for (const [problem, expected] of [["changed","slots changed"], ["truncated","check your FM-1’s sounds"],
         ["replug","disconnected"], ["wrong-slot","confirm that the sound slot"], ["refused","confirm that the sound slot"],
         ["no-erase","verify the cleared slot"]]) {
      full([1,1,1,1],1); fault = problem;
      await press("tater-send",expected);
      assert(!requests.includes(3) && erases.length === (["changed","truncated","replug"].includes(problem) ? 0 : 1),
             "no retry or course write after " + problem);
    }
    reset("old");await press("tater-send","cannot read"); assert(!requests.includes(3),"format preflight");
    for (const older of ["previous","echo"]) {
      reset(older); slot[1] = 1; await press("tater-send","step 1");
      assert(requests.includes(14) && !requests.some(op => op >= 2 && op <= 5) &&
             !prompts.length && !written.length && slot[1] === 1, older + " firmware kept its existing course before prompting");
    }
    const untouched = () => !prompts.length && !erases.length && !upgrades && requests.every(op => op === 0) &&
      !input.onmidimessage && !choices.disabled && !sendButton.disabled;
    const retried = () => visibleMessages.some(s => s.includes("Attempt 2 of 4"));
    reset("wrong"); await press("tater-send","TATER for SLOOP 2.8.5");
    assert(untouched() && requests.length === 1 && !retried(), "different firmware stops without a write");
    reset("slow"); input.name = output.name = "MIDI Device";
    await press("tater-send","Your lessons are ready");
    assert(!retried() && prompts.length === 1 && requests.includes(5), "delayed reply on generic MIDI ports");
    reset("missed"); input.name = output.name = "USB Composite Device";
    await press("tater-send","Your lessons are ready");
    assert(retried() && requests.slice(0,3).join() === "0,0,0" && prompts.length === 1 &&
           requests.filter(op => op === 3).length === 1 && requests.filter(op => op === 5).length === 1,
           "a missed reply retries only discovery and transfers once");
    reset(); access.inputs.clear(); access.outputs.clear();
    const pending = press("tater-send","Your lessons are ready");
    await until(retried, "automatic check for new ports");
    assert(sendButton.disabled && choices.disabled && !requests.length, "waiting without sending");
    input.name = output.name = "Clipper";
    access.inputs.set(input.id, input); access.outputs.set(output.id, output);
    await pending;
    assert(prompts.length === 1 && requests.includes(5), "ports appearing during retry are found");
    reset(); input.name = "IAC Driver Bus 1"; output.name = "Piano <Out>";
    access.inputs.set("blank", {name: ""});
    access.outputs.set("old", {name: "Old device", state: "disconnected"});
    await press("tater-send","USB data cable");
    assert(retried() && untouched() && !requests.length && setup().includes("Nothing was sent"), "missing FM-1");
    const status = el("tater-status");
    assert(status.textContent.endsWith("MIDI inputs: IAC Driver Bus 1, (unnamed)\nMIDI outputs: Piano <Out>") &&
           !status.childElementCount, "show connected MIDI names as plain text, including unrecognized ports");
    access.inputs.delete("blank"); access.outputs.delete("old");
    assert(!el("midi-toggle").hidden && midiPanel.hidden, "offer diagnostics without opening them");
    el("midi-toggle").click();
    assert(!midiPanel.hidden && el("midi-details").textContent.includes("IAC Driver Bus 1"), "show diagnostics");
    el("midi-input").value = input.id;
    el("midi-output").value = output.id;
    const beforeTest = events().length;
    midiTest.click();
    await until(() => !sendButton.disabled, "manual test");
    assert(el("midi-result").textContent.includes("Connection confirmed") && untouched() &&
           requests.join() === "0" && events().length === beforeTest, "identity only, no transfer or count");
    reset("wrong"); await press("tater-send","different device");
    assert(untouched() && requests.join() === "0", "manual send verifies identity again");
    reset(); await press("tater-send","Your lessons are ready");
    assert(midiPanel.hidden && requests[0] === 0 && requests.includes(5), "manual pair can send after confirmation");
    input.name = output.name = "FM-1";
    const open = input.open;
    let opens = 0;
    input.open = () => ++opens === 1 ? new Promise(() => {}) : open();
    reset(); await press("tater-send","Your lessons are ready");
    assert(retried() && opens === 2 && prompts.length === 1 && requests.includes(5),
           "a stalled port cannot block a later connection");
    opens = 0;
    input.open = async () => { opens++; throw new DOMException("In use", "InvalidStateError"); };
    reset(); await press("tater-send","other installer tabs");
    assert(untouched() && !requests.length && opens === 4, "busy port has actionable guidance");
    assert(status.textContent.endsWith("MIDI inputs: FM-1\nMIDI outputs: FM-1"), "refresh MIDI names after retry");
    input.open = async () => { throw new DOMException("Blocked", "NotAllowedError"); };
    reset(); await press("tater-send","Allow this page");
    assert(untouched() && !retried(), "permission denial is not retried");
    input.open = open;
    let otherProbes = 0;
    access.inputs = new Map([["other",{...input,name:"USB MIDI"}], [input.id,input]]);
    access.outputs = new Map([["other",{...output,name:"USB MIDI",send(){ otherProbes++; }}], [output.id,output]]);
    reset(); await press("tater-send","Your lessons are ready");
    assert(!otherProbes && !retried() && prompts.length === 1, "prefer the named FM-1 over generic MIDI gear");
    access.inputs.delete("other"); access.outputs.delete("other");
    reset("boot"); await press("tater-send","MIDI MODE is only for step 1");
    assert(untouched() && requests.length === 4 && retried() && !el("tater-dialog").open,
           "four unanswered identity checks, no transfers, then controls restored");
    reset();changes=true;await press("tater-send","slots changed"); assert(!erases.length && !requests.includes(3),"slot change");
    reset();corrupt=true;await press("tater-send","does not match this release"); assert(!requests.length,"corrupt course");
    reset();replyError=true;await press("tater-send","refused"); assert(slot[1]===2 && !requests.includes(5),"interrupted status");
    await press("tater-send","Your lessons are ready"); assert(prompts[1].includes("Retry"),"interrupted retry");
    for (const [id, existing] of [[0x856014,false], [0xb36014,true]]) {
      reset("boot"); chip = id; await press("tater-boot", "Firmware sent");
      assert(upgrades === 1 && replies === 3 && prompts.length === 1, "supported firmware install");
      assert(stage() === "lessons" && !emptyLessons() && el("learn-next").hidden,
             "firmware installed, awaiting confirmation of lessons on restart");
      assertHandoff();
      // A learner can scroll to instructions while the FM-1 restarts. Inventory
      // updates should not move focus away or scroll the lesson card back into view.
      const reading = authoring.querySelector("a");
      reading.focus(); reading.scrollIntoView();
      const readingPosition = reading.getBoundingClientRect().top;
      connection("disconnected");
      if (existing) {
        reset("wrong");
        connection("connected");
        await until(() => requests.includes(0), "identity check for an unverified FM-1");
        await delay(0);
        assert(!requests.includes(2) && !emptyLessons(), "no lesson inventory claimed for another firmware");
        connection("disconnected");
      }
      reset(); if (existing) slot[1] = 1;
      connection("connected");
      await until(() => requests.includes(2), "read-only lesson check on reconnection");
      await until(() => existing ? /pack is already installed/i.test(setup()) : emptyLessons(),
                  "lesson status after restart");
      assert(!requests.some(op => op >= 3 && op <= 5) && stage() === "lessons" && el("learn-next").hidden,
             "verified lesson status without writing a course");
      assert(isNext() && document.activeElement === reading &&
             Math.abs(reading.getBoundingClientRect().top - readingPosition) < 8,
             "background reconnection kept focus and reading position");
      if (!existing) {
        reset("wrong");
        await press("tater-send", "TATER for SLOOP 2.8.5");
        assert(!requests.includes(2) && !emptyLessons() && el("learn-next").hidden,
               "discard old empty status when a different FM-1 is checked");
      } else {
        connection("disconnected");
        assert(/disconnect/i.test(setup()) && !/already installed/i.test(setup()), "clear inventory when the FM-1 disconnects");
        connection("connected");
      }
    }
    for (const change of [() => chip = 0xffffff, () => key = 1, () => capacity = 0x80000]) {
      reset("boot"); change(); await press("tater-boot", "not compatible");
      assert(!upgrades && !prompts.length, "incompatible FM-1 blocked before confirmation");
    }
    reset("boot"); approve = false; await press("tater-boot", "cancelled");
    assert(!upgrades && prompts.length === 1, "cancelled firmware");
    reset("boot"); refuseFirmware = true; await press("tater-boot", "refused");
    assert(upgrades === 1 && !replies && stage() === "firmware", "refused firmware stays on the firmware step");
    refuseFirmware = false; await press("tater-boot", "Firmware sent");
    assert(upgrades === 2 && replies === 3 && stage() === "lessons", "firmware retry");
    for (const id of ["tater-course", "create-lessons"]) {
      el(id).scrollIntoView();
      await until(() => events().includes("tater-lessons:sloop2/view/" + id), "first view of " + id);
    }
    const total = counts.length;
    Object.defineProperty(navigator, "onLine", {value: false});
    choose(one.id).click();
    assert(selectionIs(one) && counts.length === total, "offline browsing is not counted");
  }
  window.addEventListener("load", async () => {
    let verdict = "PASS";
    try { await check(); checkCounts(); } catch (error) { verdict = "FAIL " + error.stack; }
    document.documentElement.dataset.testResult = verdict;
    await nativeFetch("/test-result", {method: "POST", body: verdict});
  });
})();
