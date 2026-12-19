// SPDX-License-Identifier: GPL-3.0-only
// SLOOP's editor protocol (F0 7D 46 4C), distinct from the updater's bit-stream packing.
const FIT = "sloop-2.8.5";
const editor = [0xf0, 0x7d, 0x46, 0x4c];
const TATER = 78, BK_LIST = 34, SMP_ERASE = 14;
const ascii = (data) => String.fromCharCode(...data);

export function editorPack(bytes) {
  const out = [];
  for (let i = 0; i < bytes.length; i += 7) {
    const group = bytes.subarray(i, i + 7);
    let msbs = 0;
    group.forEach((v, j) => { msbs |= (v >>> 7) << j; });
    out.push(msbs, ...group.map(v => v & 127));
  }
  return out;
}

export function courseHeader(bytes) {
  if (bytes.length < 44 || ascii(bytes.subarray(0, 4)) !== "T2PK" || ![1, 2, 3].includes(bytes[4]) ||
      ascii(bytes.subarray(5, 16)) !== FIT) throw new Error("This is not a course for SLOOP 2.8.5.");
  const h = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const size = h.getUint32(16, true), progress = h.getUint32(24, true);
  const format = ascii(bytes.subarray(32, 36));
  if (!/^T2C[1-4]$/.test(format) || (bytes[4] > 1 && format !== "T2C4") || size !== bytes.length - 32 || size > 81408 ||
      progress < 10 || h.getUint32(28, true) !== 1024 || progress + 1024 !== size ||
      bytes.subarray(32 + progress).some(v => v !== 255)) throw new Error("This lesson file cannot be opened. Reload the page and try again.");
  let crc = 0xffffffff;
  for (const v of bytes.subarray(32)) {
    crc ^= v;
    for (let i = 0; i < 8; i++) crc = (crc >>> 1) ^ ((0 - (crc & 1)) & 0xedb88320);
  }
  if (((~crc) >>> 0) !== h.getUint32(20, true)) throw new Error("This lesson file is damaged. Reload the page and try again.");
  return Number(format[3]);
}

async function editorReply(link, command, args, timeout = 5000) {
  const prefix = [...editor, ...command];
  link.drain();
  if (link.lost || !link.send([...prefix, ...args, 0xf7])) throw new Error("FM-1 disconnected.");
  const end = Date.now() + timeout;
  while (Date.now() < end) {
    const msg = await link.read(Math.max(1, end - Date.now()));
    if (!msg) break;
    if (!prefix.every((v, i) => msg[i] === v) || msg.at(-1) !== 0xf7) continue;
    return msg.slice(prefix.length, -1);
  }
  throw new Error("No TATER reply. Start TATER for SLOOP 2.8.5, close other MIDI apps, and try again.");
}

export async function exchange(link, op, args = [], timeout = 5000) {
  const reply = await editorReply(link, [TATER, op], args, timeout);
  if (reply[0] !== 0) throw new Error("The FM-1 refused the lesson transfer. Check the connection and try again.");
  return reply.slice(1);
}

export async function readCourseSlots(request) {
  const slots = await request(2);
  if (slots.length !== 4 || slots.some(v => v > 3))
    throw new Error("Couldn’t check the lessons on your FM-1. Check the connection and try again.");
  return slots;
}

export async function inspectCourse(request, format, version = 1) {
  const fit = await request(0);
  if (ascii(fit) !== "\x01" + FIT + "\0") throw new Error("This FM-1 runs a different firmware.");
  if (format !== 1) {
    const capabilities = await request(14);
    if (!capabilities.includes(format))
      throw new Error("The FM-1 cannot read this pack. Install TATER for SLOOP 2.8.5 from this page, then send the lessons again.");
    const feature = {2: 0x40, 3: 0x41}[version];
    if (feature && !capabilities.includes(feature))
      throw new Error("Install the latest TATER firmware in step 1, then send these lessons again.");
  }
  const slots = await readCourseSlots(request);
  for (const kind of [1, 2, 0]) {
    const slot = [1, 0, 2, 3].find(k => slots[k] === kind);
    if (slot !== undefined) return {slot, kind};
  }
  return null;
}

// BK_LIST reports a length and checksum even for a sample with an unreadable
// zone. A zero length only means SLOOP has no sample to back up in that slot.
async function overwriteTarget(link) {
  const [status, count, ...records] = await editorReply(link, [BK_LIST], []);
  const invalid = new Error("Couldn’t check your FM-1’s sounds. Close the editor and try again.");
  if (status !== 0 || count < 14 || count > 16 || records.length !== count * 11) throw invalid;
  const samples = records.slice(-44);
  const occupied = [0, 1, 2, 3].map(k => {
    const offset = k * 11;
    if (samples[offset] !== 32 + k) throw invalid;
    const size = samples.slice(offset + 1, offset + 6).reduceRight((n, v) => n * 128 + v, 0);
    if (size > 81920 || (size && size < 512)) throw invalid;
    if (!size && samples.slice(offset + 6, offset + 11).some(Boolean)) throw invalid;
    return size > 0;
  });
  // USR4 is outside CoralFlower's music and lesson storage. Keep a recognized
  // USR3+4 pair intact. If every slot has a sound, offer only standalone USR2.
  const slot = [3, 1, 0, 2].find(k => !occupied[k]) ?? 1;
  return {kind: 3, slot, hasSound: occupied[slot], inventory: samples.join()};
}

export async function sendLessons(bytes, link, approve, progress) {
  const format = courseHeader(bytes);
  const request = (op, args) => exchange(link, op, args);
  const inspect = async () => (await inspectCourse(request, format, bytes[4])) ?? overwriteTarget(link);
  const target = await inspect();
  if (!await approve(target)) return null;
  const current = await inspect();
  if (current.slot !== target.slot || current.kind !== target.kind || current.inventory !== target.inventory)
    throw new Error("The sound slots changed. Check the FM-1 again.");
  const k = target.slot;
  if (target.kind === 3) {
    // The firmware rejects BEGIN on nonblank data. Never retry an erase or
    // redirect the approved transfer to another slot after an unexpected reply.
    const ack = await editorReply(link, [SMP_ERASE], [k]);
    if (ack.length !== 2 || ack[0] !== k || ack[1] !== 0)
      throw new Error("Couldn’t confirm that the sound slot was cleared. Check your FM-1 before trying again.");
    const slots = await readCourseSlots(request);
    if (slots.some((kind, i) => kind !== (i === k ? 0 : 3)))
      throw new Error("Couldn’t verify the cleared slot. Check your FM-1 before trying again.");
  }
  await request(3, [k, ...editorPack(bytes.subarray(0, 32))]);
  const data = bytes.subarray(32);
  for (let pos = 0; pos < data.length; pos += 256) {
    const chunk = data.subarray(pos, pos + 256);
    await request(4, [k, pos & 127, (pos >>> 7) & 127, (pos >>> 14) & 127, ...editorPack(chunk)]);
    progress(Math.min(99, 100 * (pos + chunk.length) / data.length));
  }
  await request(5, [k]);
  progress(100);
  return k;
}
