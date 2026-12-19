// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments
// Package decoding and USB MIDI transport from SLOOP 2.8.5 (web/fm1pkg.js and web/fm1ota.js).

const BLOCKS = 20, BLK = 0x30, KEEP = 0x2F;

// Remove the marker byte from each of the first 20 blocks before m-bootloader reads the image.
export function logicalImage(fwsc) {
  const out = new Uint8Array(fwsc.length - BLOCKS);
  for (let i = 0; i < BLOCKS; i++) out.set(fwsc.subarray(i * BLK, i * BLK + KEEP), i * KEEP);
  out.set(fwsc.subarray(BLOCKS * BLK), BLOCKS * KEEP);
  return out;
}

export async function sha256hex(bytes) {
  const d = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(d)].map((x) => x.toString(16).padStart(2, "0")).join("");
}

export const UPGRADE = [0xF0, 0x22, 0x24, 0x35, 0x7F, 0xF7];

export function pack7(data) {
  const out = []; let acc = 0, nb = 0;
  for (const b of data) {
    acc |= b << nb; nb += 8;
    while (nb >= 7) { out.push(acc & 0x7F); acc >>>= 7; nb -= 7; }
  }
  if (nb) out.push(acc & 0x7F);
  return out;
}

export function unpack7(s) {
  const out = []; let acc = 0, nb = 0;
  for (const b of s) {
    acc |= (b & 0x7F) << nb; nb += 7;
    while (nb >= 8) { out.push(acc & 0xFF); acc >>>= 8; nb -= 8; }
  }
  return out;
}

export function response(addr, data, fl = 0) {
  const len = data.length;
  const body = [0x00, 0x59, 0x30, (len + 8) & 0xFF, ((len + 8) >> 8) & 0xFF, 0, fl,
    addr & 0xFF, (addr >>> 8) & 0xFF, (addr >>> 16) & 0xFF, (addr >>> 24) & 0xFF,
    len & 0xFF, (len >> 8) & 0xFF, 0, ...data];
  let s = 0;
  for (let i = 6; i < body.length; i++) s += body[i];
  body.push(~s & 0xFF);
  return [0xF0, ...pack7(body), 0xF7];
}

export function parseRequest(pkt) {
  if (pkt[0] !== 0xF0 || pkt[pkt.length - 1] !== 0xF7) return null;
  const u = unpack7(pkt.slice(1, -1));
  if (u.length !== 15 || u[0] !== 0 || u[1] !== 0x59 || u[2] !== 0x30) return null;
  let s = 0;
  for (let i = 6; i < 14; i++) s += u[i];
  if ((~s & 0xFF) !== u[14]) return null;
  return { fl: u[6], addr: (u[7] | (u[8] << 8) | (u[9] << 16) | (u[10] << 24)) >>> 0, len: u[11] | (u[12] << 8) | (u[13] << 16) };
}

export class Link {
  constructor(input, output) {
    this.input = input; this.output = output; this.q = []; this.waiter = null;
    // Unplugging invalidates the confirmation even if the same ports return.
    this.disconnected = false;
    this.checkConnection = () => { if (this.lost) this.disconnected = true; };
    for (const port of [input, output]) port.addEventListener?.("statechange", this.checkConnection);
    input.onmidimessage = (ev) => {
      if (ev.data[0] !== 0xF0) return;
      this.q.push(Array.from(ev.data));
      if (this.waiter) { const w = this.waiter; this.waiter = null; w(); }
    };
  }
  get lost() { return this.disconnected || this.input.state === "disconnected" || this.output.state === "disconnected"; }
  // false when the port is gone (unplugged): WebMIDI throws on a disconnected output
  send(bytes) {
    try { this.output.send(bytes); return true; } catch (_) { return false; }
  }
  drain() { this.q.length = 0; }
  async read(ms) {
    if (!this.q.length) {
      let tm;
      await Promise.race([new Promise((r) => { this.waiter = r; }), new Promise((r) => { tm = setTimeout(r, ms); })]);
      clearTimeout(tm);
      this.waiter = null;
    }
    return this.q.shift() || null;
  }
  // detach the callback only; do NOT close the MIDI ports. find()/probe() reuse the same input across
  // several output candidates (e.g. the always-present "Microsoft GS Wavetable Synth" is probed before
  // the FM-1's own output), and closing the input between candidates raced its re-open and broke the
  // handshake with a device that is present ("FM-1 not found" with the port listed). Leaving ports open
  // is the long-standing behaviour.
  close() {
    this.input.onmidimessage = null;
    for (const port of [this.input, this.output]) port.removeEventListener?.("statechange", this.checkConnection);
  }
}

let writing = false;
export function busy() { return writing; }

function protectTransfer(event) {
  event.preventDefault();
  event.returnValue = true; // Older versions of Chrome use BeforeUnloadEvent.returnValue.
}

export function lock(on) {
  writing = on;
  if (on) window.addEventListener("beforeunload", protectTransfer);
  else window.removeEventListener("beforeunload", protectTransfer);
}
