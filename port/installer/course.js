// SPDX-License-Identifier: GPL-3.0-only
// SLOOP's editor protocol (F0 7D 46 4C), distinct from the updater's bit-stream packing.
const FIT = "sloop-2.8.5";
const editor = [0xf0, 0x7d, 0x46, 0x4c, 78];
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
  if (bytes.length < 44 || ascii(bytes.subarray(0, 4)) !== "T2PK" || ![1, 2, 3, 4].includes(bytes[4]) ||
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

export async function exchange(link, op, args = [], timeout = 5000) {
  link.drain();
  if (!link.send([...editor, op, ...args, 0xf7])) throw new Error("FM-1 disconnected.");
  const end = Date.now() + timeout;
  while (Date.now() < end) {
    const msg = await link.read(Math.max(1, end - Date.now()));
    if (!msg) break;
    if (msg.length < 8 || !editor.every((v, i) => msg[i] === v) || msg[5] !== op ||
        msg[msg.length - 1] !== 0xf7) continue;
    if (msg[6] !== 0) throw new Error("The FM-1 refused the lesson transfer. Check the connection and try again.");
    return msg.slice(7, -1);
  }
  throw new Error("No TATER reply. Start TATER for SLOOP 2.8.5, close other MIDI apps, and try again.");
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
    const feature = {2: 0x40, 3: 0x41, 4: 0x42}[version];
    if (feature && !capabilities.includes(feature))
      throw new Error("Install the latest TATER firmware in step 1, then send these lessons again.");
  }
  const slots = await readCourseSlots(request);
  for (const kind of [1, 2, 0]) {
    const slot = [1, 0, 2, 3].find(k => slots[k] === kind);
    if (slot !== undefined) return {slot, kind};
  }
  throw new Error("All four sound slots are in use. Open the SLOOP editor and choose which one to free for lessons.");
}

export async function sendLessons(bytes, request, approve, progress) {
  const format = courseHeader(bytes);
  const target = await inspectCourse(request, format, bytes[4]);
  if (!await approve(target)) return null;
  const current = await inspectCourse(request, format, bytes[4]);
  if (current.slot !== target.slot || current.kind !== target.kind)
    throw new Error("The sample slots changed. Check the FM-1 again.");
  const k = target.slot;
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
