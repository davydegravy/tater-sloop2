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
  const input = {id:"test-in", type:"input", name:"FM-1", state:"connected", open:async()=>{}, onmidimessage:null};
  const reply = bytes => queueMicrotask(() => input.onmidimessage?.({data:Uint8Array.from(bytes)}));
  const nextRead = () => {
    const [addr,n] = range.shift();
    reply(frame(48, [3, ...u32(addr), n & 255, n >> 8, 0]));
  };
  const output = {id:"test-out", type:"output", name:"FM-1", state:"connected", open:async()=>{}, send(bytes) {
    const b = Array.from(bytes);
    if (b[1] === 125 && b[2] === 70 && b[3] === 76 && b[4] === 78) {
      const op = b[5], args = b.slice(6,-1);
      requests.push(op);
      if (preset === "boot") return;
      let answer = [], status = 0;
      if (op === 0) answer = [1,...txt(preset === "wrong" ? "unknown-fit" : "sloop-2.8.5"),0];
      if (op === 14) answer = preset === "old" ? [1] : preset === "previous" ? [1,2,3,4] :
        preset === "echo" ? [1,2,3,4,0x40] : [1,2,3,4,0x40,0x41];
      if (op === 2) answer = (changes && requests.filter(v => v === 2).length > 1) ? [3,3,3,3] : slot;
      if (op === 3) { assert(args[0] === 1, "unexpected destination"); written = unpackEditor(args.slice(1)); slot[1] = 2; }
      if (op === 4) {
        if (replyError) { status = 4; replyError = false; }
        else { assert((args[1] | args[2] << 7 | args[3] << 14) === written.length-32, "page offset"); written.push(...unpackEditor(args.slice(4))); }
      }
      if (op === 5) { assert(written.length === courseBytes.length && written.every((v,i)=> v === courseBytes[i]), "course bytes"); slot[1] = 1; }
      reply([240,125,70,76,78,op,status,...answer,247]); return;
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
  const nativeFetch = globalThis.fetch.bind(globalThis);
  let corrupt = false, substitute = null;
  globalThis.fetch = async (...args) => {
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
  async function check() {
    const spec = JSON.parse(document.querySelector('script[type="module"]').textContent.match(/^const spec = (\{[^\n]*\});$/m)[1]);
    repoBytes = new Uint8Array(await (await nativeFetch(spec.firmware)).arrayBuffer());
    const courses = spec.courses;
    assert(courses.map(c => c.id).join() === window.expectedCourseIds.join(), "expected published catalogue");
    const first = courses[0];
    assert(first.id === "make-a-song" && first.title === "Learn How to Make a Song" &&
           first.author === "" && first.count === 30, "starter course without a byline");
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
    assert(el("tater-boot").innerText.trim() === installLabel && !el("go"), "one firmware install route");
    assert(!/Teachie\s+Beachie/i.test(document.body.innerText), "installer names this TATER build");
    const authoring = el("create-lessons");
    const authoringHeading = document.querySelector('#create-lessons:is(h2,h3), #create-lessons :is(h2,h3)');
    const authoringLink = document.querySelector('a[href="#create-lessons"]');
    assert(authoringHeading && /lesson/i.test(authoringHeading.innerText) && authoringLink &&
           /lesson/i.test(authoringLink.innerText) && /SLOOP/i.test(authoring.innerText), "SLOOP lesson authoring");
    const builds = el("tater-builds");
    assert(document.querySelector('a[href="#tater-builds"]') && builds && /considering CoralFlower/i.test(builds.innerText),
           "firmware builds and prospective CoralFlower support");
    assert(document.querySelector('a[href="https://github.com/davydegravy/tater-fm1"]'), "TATER toolkit");
    assert(authoring.querySelector('a[href^="https://github.com/davydegravy/tater-sloop2/issues/new"]'), "submit a lesson");
    const catalog = el("lesson-catalog"), choice = el("course-choice"), summary = el("selected-course");
    assert(catalog && document.querySelector('a[href="#lesson-catalog"]'), "browse published lessons");
    assert(choice instanceof HTMLSelectElement && !document.querySelector('input[type="file"]'), "published pack selection");
    assert(el("course-picker").hidden === (courses.length === 1), "single vs multiple course choice");
    const courseLinks = [...catalog.querySelectorAll('a[data-course-id]')];
    assert(courseLinks.length === courses.length && choice.options.length === courses.length, "all published courses");
    const label = course => course.author ? course.title + " by " + course.author : course.title;
    const countLabel = course => course.count + (course.count === 1 ? " lesson" : " lessons");
    for (const [i, course] of courses.entries()) {
      const link = courseLinks[i], article = link.closest("article"), option = choice.options[i];
      const metadata = course.author ? "By " + course.author + " · " + countLabel(course) : countLabel(course);
      assert(link.dataset.courseId === course.id && link.hash === "#tater-course" &&
             article.querySelector("h3").innerText === course.title && article.querySelector(".catalog-meta").innerText === metadata,
             "course listing and attribution: " + course.title);
      assert(option.value === course.id && option.text === label(course),
             "course picker label: " + course.title);
    }
    const selectionIs = course => choice.value === course.id && summary.innerText === label(course) + " · " + countLabel(course);
    assert(selectionIs(first), "initial course selection");
    assert(el("install") && el("tater-course") && document.querySelectorAll(".gallery img").length === 4, "installer navigation and lesson screens");
    const stage = () => el("install").dataset.stage;
    const setup = () => el("setup-status").textContent;
    const emptyLessons = () => /no lessons/i.test(setup());
    const reset = (kind = "course") => {
      preset = kind; requests = []; slot = [3,0,3,3]; written = []; prompts = []; approve = true;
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
      el(id).click();
      await until(() => {
        if (dialog.open) {
          assert(dialog.matches(":modal") && el("dialog-title").innerText.trim(), "labeled modal shown");
          prompts.push(el("dialog-message").innerText);
          el(approve ? "dialog-proceed" : "dialog-cancel").click();
        }
        return !el(id).disabled;
      }, id + " to report " + expected);
      const msg = el(id === "tater-boot" ? "boot-status" : "tater-status").textContent;
      assert(msg.includes(expected), id + " expected " + expected + "; got " + msg);
      collectMessages();
      const technical = /\b(?:JEDEC|Puya|P25Q80|UC25HQ80|0x[0-9a-f]+|chip key|flash chip|FM-1_900|status \d+)\b|https?:\/\/|davydegravy\.github\.io/i;
      assert(!visibleMessages.some(s => technical.test(s)), "friendly installer wording: " + visibleMessages.find(s => technical.test(s)));
    };
    const connection = state => {
      input.state = output.state = state;
      for (const port of [input, output]) {
        access.dispatchEvent(Object.assign(new Event("statechange"), {port}));
      }
    };
    assert(stage() === "firmware" && !emptyLessons() && el("learn-next").hidden, "initial device state is unknown");
    assert(!el("tater-send").disabled && el("tater-send").innerText === "Send lessons to my FM-1",
           "returning FM-1 owners can send lessons directly");
    reset(); await press("tater-send","Your lessons are ready");
    assert(requests.includes(5) && prompts.length === 1 && prompts[0].includes(first.title) &&
           !prompts[0].includes("USR") && stage() === "complete" && !el("learn-next").hidden,
           "complete only after saving the selected course");
    const guest = courses.find(c => c.id === "browser-fixture");
    if (guest) {
      courseLinks.find(link => link.dataset.courseId === guest.id).click();
      assert(selectionIs(guest) && location.hash === "#tater-course", "choose guest lesson from catalogue");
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
      choice.value = first.id;
      choice.dispatchEvent(new Event("change", {bubbles:true}));
      assert(selectionIs(first) && !el("tater-status").textContent && el("tater-bar").value === 0,
             "change packs using the selector");
      courseBytes = firstBytes;
      reset(); slot[1] = 1;
      await press("tater-send", "Your lessons are ready");
      assert(requests.includes(5), "transferred the release course again");
      return;
    }
    reset(); slot=[3,3,0,3];approve=false; await press("tater-send","cancelled"); assert(!requests.includes(3) && prompts[0].includes(first.title),"cancel before saving to alternate slot");
    reset(); slot[1]=1;approve=false; await press("tater-send","cancelled"); assert(!requests.includes(3) && prompts[0].includes("reset"),"existing progress");
    reset(); slot=[3,3,3,3];await press("tater-send","All four sound slots are in use"); assert(!requests.includes(3),"full slots");
    reset("old");await press("tater-send","cannot read"); assert(!requests.includes(3),"format preflight");
    for (const older of ["previous","echo"]) {
      reset(older); slot[1] = 1; await press("tater-send","step 1");
      assert(requests.includes(14) && !requests.some(op => op >= 2 && op <= 5) &&
             !prompts.length && !written.length && slot[1] === 1, older + " firmware kept its existing course before prompting");
    }
    reset("wrong");await press("tater-send","No matching"); assert(!requests.includes(3),"fit preflight");
    reset();changes=true;await press("tater-send","All four sound slots are in use"); assert(!requests.includes(3),"slot change");
    reset();corrupt=true;await press("tater-send","does not match this release"); assert(!requests.length,"corrupt course");
    reset();replyError=true;await press("tater-send","refused"); assert(slot[1]===2 && !requests.includes(5),"interrupted status");
    await press("tater-send","Your lessons are ready"); assert(prompts[1].includes("Retry"),"interrupted retry");
    for (const [id, existing] of [[0x856014,false], [0xb36014,true]]) {
      reset("boot"); chip = id; await press("tater-boot", "Firmware sent");
      assert(upgrades === 1 && replies === 3 && prompts.length === 1, "supported firmware install");
      assert(stage() === "lessons" && !emptyLessons() && el("learn-next").hidden,
             "firmware installed, awaiting confirmation of lessons on restart");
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
      await until(() => existing ? /course is already installed/i.test(setup()) : emptyLessons(),
                  "lesson status after restart");
      assert(!requests.some(op => op >= 3 && op <= 5) && stage() === "lessons" && el("learn-next").hidden,
             "verified lesson status without writing a course");
      if (!existing) {
        reset("wrong");
        await press("tater-send", "No matching");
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
  }
  window.addEventListener("load", async () => {
    let verdict = "PASS";
    try { await check(); } catch (error) { verdict = "FAIL " + error.stack; }
    document.documentElement.dataset.testResult = verdict;
    await nativeFetch("/test-result", {method: "POST", body: verdict});
  });
})();
