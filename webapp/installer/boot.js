// SPDX-License-Identifier: GPL-3.0-only
// m-bootloader's documented MIDI MODE (SPEC 11.6). The firmware and flash bounds
// are verified by the site builder, and the browser pins that package's SHA-256.
export const chipNames = new Map([[0x856014, "Puya P25Q80"], [0xb36014, "UC25HQ80"]]);

export function loaderFrame(cmd, body, pack7) {
  const n = body.length, checksum = (~body.reduce((sum, v) => sum + v, 0)) & 255;
  return [0xf0, ...pack7([0, 0x59, cmd, n & 255, (n >>> 8) & 255, n >>> 16, ...body, checksum]), 0xf7];
}

function frameBody(packet, unpack7) {
  if (packet[0] !== 0xf0 || packet[packet.length - 1] !== 0xf7) return null;
  const data = unpack7(packet.slice(1, -1));
  if (data.length < 7 || data[0] || data[1] !== 0x59) return null;
  const body = data.slice(6, -1);
  if ((data[3] | data[4] << 8 | data[5] << 16) !== body.length ||
      ((~body.reduce((sum, v) => sum + v, 0)) & 255) !== data[data.length - 1]) return null;
  return {cmd: data[2], body};
}

export async function readLoader(link, api) {
  for (let attempt = 0; attempt < 2; attempt++) {
    if (!link.send(loaderFrame(0x12, [], api.pack7))) break;
    const until = Date.now() + 750;
    while (Date.now() < until) {
      const p = await link.read(Math.max(1, until - Date.now()));
      if (!p) break;
      const m = frameBody(p, api.unpack7);
      if (!m || m.cmd !== 0x12 || m.body.length < 29) continue;
      const b = Uint8Array.from(m.body);
      if (String.fromCharCode(...b.subarray(0, 5)) !== "MBOOT") continue;
      if (b[5] !== 1 || ![1, 2].includes(b[6])) throw new Error("Unsupported m-bootloader protocol.");
      const view = new DataView(b.buffer);
      return {key: view.getUint16(8, true), capacity: view.getUint32(10, true), jedec: view.getUint32(14, true)};
    }
  }
  return null;
}

export function checkLoader(info, spec) {
  const chip = chipNames.get(info.jedec);
  if (!chip) throw new Error(`Unsupported flash chip 0x${info.jedec.toString(16)}.`);
  if (info.capacity !== 0x100000 || spec.flashBytes > info.capacity)
    throw new Error("The flash capacity does not match this FM-1 package.");
  if (info.key !== spec.key) throw new Error("This firmware package is for a different chip key.");
  return chip;
}

export async function writeLoader(link, api, image, spec, progress) {
  if (!link.send(api.UPGRADE)) throw new Error("FM-1 disconnected before the update.");
  let served = 0, last = Date.now();
  for (;;) {
    const p = await link.read(1000);
    if (!p) {
      if (link.lost || Date.now() - last > 180000)
        throw new Error("Update interrupted. Re-enter MIDI MODE and retry with the same firmware.");
      continue;
    }
    const frame = frameBody(p, api.unpack7);
    if (!frame) continue;
    if (frame.cmd === 0) throw new Error(`m-bootloader refused the package (status ${frame.body[0]}).`);
    const req = api.parseRequest(p);
    if (!req) continue;
    if (req.len < 1 || req.len > 512) throw new Error("Invalid firmware read length.");
    const finish = req.addr === 0xf0000000;
    if (!finish && req.addr + req.len > Math.ceil(image.length / 512) * 512)
      throw new Error("The loader requested an address outside the package.");
    const bytes = new Uint8Array(req.len);
    if (finish) bytes.set(new TextEncoder().encode("success\0").subarray(0, req.len));
    else {
      bytes.fill(255);  // the last device read may end in the logical package's padding
      bytes.set(image.subarray(req.addr, req.addr + req.len));
    }
    if (!link.send(api.response(req.addr, [...bytes], req.fl))) throw new Error("FM-1 disconnected.");
    if (finish) { progress(100); return; }
    served += req.len;
    progress(Math.min(99, 100 * served / (2 * spec.flashBytes)));
    last = Date.now();
  }
}
