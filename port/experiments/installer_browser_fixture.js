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
  let model, range, logical, replies;
  const input = {id:"test-in", name:"FM-1", state:"connected", open:async()=>{}, onmidimessage:null};
  const reply = bytes => queueMicrotask(() => input.onmidimessage?.({data:Uint8Array.from(bytes)}));
  const nextRead = () => {
    const [addr,n] = range.shift();
    reply(frame(48, [3, ...u32(addr), n & 255, n >> 8, 0]));
  };
  const output = {id:"test-out", name:"FM-1", state:"connected", open:async()=>{}, send(bytes) {
    const b = Array.from(bytes);
    if (b[1] === 125 && b[2] === 70 && b[3] === 76 && b[4] === 78) {
      const op = b[5], args = b.slice(6,-1);
      requests.push(op);
      let answer = [], status = 0;
      if (op === 0) answer = [1,...txt(preset === "wrong" ? "unknown-fit" : "sloop-2.8.5"),0];
      if (op === 14) answer = preset === "old" ? [1] : [1,2,3,4];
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
      range = preset === "stock" ? [[0,512],[512,512], [model === "FM-1_900" ? 0xe0000000 : 0xf0000000, 8]] :
        [[0,512],[512,512],[logical.length-128,256],[0xf0000000,8]];
      nextRead(); return;
    }
    const m = bits(b.slice(1,-1),7,8), cmd=m[2];
    if (cmd === 17 && preset === "stock") { const id=txt(model); reply(frame(17,[...id,...Array(27-id.length).fill(0)])); }
    if (cmd === 18 && preset === "boot") reply(frame(18,[...txt("MBOOT"),1,1,1,key&255,key>>8,...u32(1048576),...u32(chip),...Array(10).fill(0),...txt("2.4"),0]));
    if (cmd === 48) {
      const addr = (m[7] | m[8]<<8 | m[9]<<16 | m[10]<<24) >>> 0, data=m.slice(14,-1);
      if (addr === 0xf0000000 || addr === 0xe0000000) {
        assert(data[0] === 115 && data[7] === 0, "finish response");
        if (preset === "stock") model = addr === 0xe0000000 ? "ota-FM-1_900" : "FM-1_900";
      } else {
        assert(data.every((v,i)=> v === (logical[addr+i] ?? 255)), "markerless package at "+addr);
        assert(m[6] === 3, "request flags"); replies++;
      }
      if (range.length) nextRead();
    }
  }};
  const nativeFetch = globalThis.fetch.bind(globalThis); let corrupt = false;
  globalThis.fetch = async (...args) => {
    const resp = await nativeFetch(...args);
    if (corrupt && String(args[0]).endsWith(".tater")) {
      const data = new Uint8Array(await resp.arrayBuffer()); data[42] ^= 1;
      return new Response(data);
    }
    return resp;
  };
  Object.defineProperty(navigator, "requestMIDIAccess", {value:async opts => {
    assert(opts.sysex, "SysEx permission"); return {inputs:new Map([[input.id,input]]),outputs:new Map([[output.id,output]])};
  }});
  Object.defineProperty(navigator, "serviceWorker", {value:{register:async()=>{}}});
  globalThis.confirm = s => { prompts.push(s); return approve; };
  async function check() {
    const spec = JSON.parse(document.querySelector('script[type="module"]').textContent.match(/lock: lockAll\}, (\{[^\n]*\})\);/)[1]);
    repoBytes = new Uint8Array(await (await nativeFetch(spec.firmware)).arrayBuffer());
    courseBytes = new Uint8Array(await (await nativeFetch(spec.course)).arrayBuffer());
    logical = repoBytes.filter((_,i) => i >= 960 || (i % 48) !== 47);
    const el=id=>document.getElementById(id);
    await document.fonts.ready;
    const tot=document.querySelector(".hero img");
    assert(tot.naturalWidth === 1254 && tot.naturalHeight === 1254, "square TATER artwork");
    assert(Array.from(document.fonts).some(face=>face.family.includes("Google Sans") && face.status==="loaded"),
           "installer Google Sans loaded");
    assert(document.querySelector('a[href="https://davydegravy.github.io/teachie-beachie-fm1/"]') &&
           document.querySelector('a[href="https://github.com/davydegravy/tater-fm1"]'), "related course and toolkit");
    assert(el("install") && el("tater-course") && document.querySelectorAll(".gallery img").length === 4, "installer navigation and lesson screens");
    const until = async (cb) => { for(let i=0; i<3000; i++) { if(cb()) return; await delay(10); } throw new Error("UI timed out: "+el("tater-status").textContent); };
    const reset=(kind="course")=>{preset=kind; requests=[];slot=[3,0,3,3];written=[];prompts=[];approve=true;replyError=false;changes=false;corrupt=false;upgrades=0;replies=0;key=0x980f;chip=0x856014;model="FM-1_900";};
    const press=async(id,expected)=>{
      el(id).click(); await until(()=> !el(id).disabled);
      const msg=el(id==="go" ? "status" : id==="tater-boot" ? "boot-status" : "tater-status").textContent;
      assert(msg.includes(expected),id+" expected "+expected+"; got "+msg);
    };
    await until(()=>!el("go").disabled);
    reset(); await press("tater-send","Your lessons are ready"); assert(requests.includes(5) && prompts.length === 1 && prompts[0].includes("empty sample slot 2 (USR2)"),"new pack");
    reset(); slot=[3,3,0,3];approve=false; await press("tater-send","cancelled"); assert(!requests.includes(3) && prompts[0].includes("empty sample slot 3 (USR3)"),"alternate slot label");
    reset(); slot[1]=1;approve=false; await press("tater-send","cancelled"); assert(!requests.includes(3) && prompts[0].includes("reset"),"existing progress");
    reset(); slot=[3,3,3,3];await press("tater-send","All four sample slots are in use"); assert(!requests.includes(3),"full slots");
    reset("old");await press("tater-send","cannot read"); assert(!requests.includes(3),"format preflight");
    reset("wrong");await press("tater-send","No matching"); assert(!requests.includes(3),"fit preflight");
    reset();changes=true;await press("tater-send","All four sample slots are in use"); assert(!requests.includes(3),"slot change");
    reset();corrupt=true;await press("tater-send","fingerprint mismatch"); assert(!requests.length,"corrupt course");
    reset();replyError=true;await press("tater-send","refused"); assert(slot[1]===2 && !requests.includes(5),"interrupted status");
    await press("tater-send","Your lessons are ready"); assert(prompts[1].includes("Retry"),"interrupted retry");
    for(const id of [0x856014,0xb36014]) {
      reset("boot");chip=id;await press("tater-boot","finished the write");
      assert(upgrades===1 && replies===3 && prompts.length===1,"m-bootloader success");
    }
    reset("boot");chip=0xffffff;await press("tater-boot","Unsupported flash"); assert(!upgrades,"unknown flash");
    reset("boot");key=1;await press("tater-boot","different chip key"); assert(!upgrades,"mismatched key");
    reset("boot");approve=false;await press("tater-boot","cancelled"); assert(!upgrades,"cancelled firmware");
    reset("stock");await press("go","Done"); assert(upgrades===2 && replies===4,"two-stage stock updater");
  }
  window.addEventListener("load", () => check().then(()=>{
    document.documentElement.dataset.testResult="PASS";
  }).catch(e=>{document.documentElement.dataset.testResult="FAIL "+e.stack;}));
})();
