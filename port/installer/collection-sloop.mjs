// SPDX-License-Identifier: GPL-3.0-only
export const fit = "sloop-2.8.5";
export function wrap(content) {
  const size = content.length + 1024, limit = 81408;
  const bytes = new Uint8Array(size+32);
  bytes.set(new TextEncoder().encode("T2PK\x04"+fit));
  bytes.set(content,32);
  bytes.fill(255,32+content.length);
  const h = new DataView(bytes.buffer);
  let crc=0xffffffff;
  for (const x of bytes.subarray(32)) {
    crc ^= x;
    for (let j=0;j<8;j++) crc=(crc>>>1)^(0xedb88320 & -(crc&1));
  }
  h.setUint32(16,size,true);
  h.setUint32(20,~crc,true);
  h.setUint32(24,content.length,true);
  h.setUint32(28,1024,true);
  return {bytes,size,limit};
}
