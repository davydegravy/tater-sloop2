// SPDX-License-Identifier: GPL-3.0-only
// Input records were validated by the target's packer when the catalog was built.
// Local step numbers and branches never change. Only the lesson ordinal changes.
const decode = b64 => Uint8Array.from(atob(b64), c => c.charCodeAt(0));
const text = s => new TextEncoder().encode(s);
const view = bytes => new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
function join(...parts) {
  const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of parts) { out.set(p, at); at += p.length; }
  return out;
}
export function crc32(bytes) {
  let crc = 0xffffffff;
  for (const x of bytes) {
    crc ^= x;
    for (let j = 0; j < 8; j++) crc = (crc >>> 1) ^ (0xedb88320 & -(crc & 1));
  }
  return (~crc) >>> 0;
}

function bank(rows, songs) {
  const table = 5 + 5 * rows.length;
  const header = new Uint8Array(table + 2 * (songs.length + 1));
  header.set(text("T4B1"));
  header[4] = songs.length;
  const offsets = new Map(), labels = [];
  let at = header.length;
  function label(s) {
    if (typeof s !== 'string' || !/^[ -~]{0,24}$/.test(s)) throw Error("Check the device names.");
    if (!offsets.has(s)) {
      offsets.set(s, at);
      labels.push(text(s + "\0"));
      at += s.length + 1;
    }
    return offsets.get(s);
  }
  const h = view(header);
  rows.forEach(({by, group, asset}, i) => {
    h.setUint16(5 + 5*i, label(by), true);
    h.setUint16(7 + 5*i, label(group), true);
    header[9 + 5*i] = asset;
  });
  songs.forEach((song, i) => {
    h.setUint16(table + 2*i, at, true);
    at += song.length;
  });
  if (at > 65535) throw Error("The music directory is full. Choose fewer songs.");
  h.setUint16(table + 2*songs.length, at, true);
  return join(header, ...labels, ...songs);
}

export function assemble(fit, selection, wrap) {
  if (!selection.length) throw Error("Choose at least one lesson.");
  if (selection.length > 63) throw Error("Choose up to 63 lessons.");
  if (!fit || !wrap) throw Error("Choose a firmware for the collection.");
  const font = selection[0].course.font, records = [], rows = [], songs = [], assets = new Map();
  const header = new Uint8Array(10 + selection.length*2), h = view(header);
  header.set(text("T2C4"));
  header[6] = selection.length;
  let at = header.length;
  for (const {course, lesson} of selection) {
    if (course.font !== font || course.fit !== fit || !course.lessons.includes(lesson))
      throw Error("These lessons need matching firmware and fonts.");
    const record = decode(lesson.record);
    if (record.length < 5 || !record[1] || record[1]>127) throw Error("Invalid lesson record.");
    h.setUint16(10 + records.length*2, at, true);
    record[0] = records.length + 1;
    records.push(record);
    at += record.length;
    let asset = 255;
    if (lesson.music !== null) {
      const song = course.resources[lesson.music];
      if (!song) throw Error("Missing lesson score.");
      if (!assets.has(song)) { assets.set(song, songs.length); songs.push(decode(song)); }
      asset = assets.get(song);
    }
    rows.push({by:lesson.by, group:lesson.group, asset});
  }
  if (at > 65535) throw Error("The lesson directory is full. Choose fewer lessons.");
  h.setUint16(4, at, true);
  const fonts = decode(font);
  h.setUint16(8, fonts.length, true);
  const content = join(header, ...records, fonts, bank(rows, songs));
  const {bytes, size, limit} = wrap(content);
  if (size > limit) throw Error(`Over capacity by ${size-limit} bytes. Choose fewer lessons.`);
  return {bytes, size, limit, count:selection.length};
}

export function allLessons(courses) {
  return courses.flatMap(course => course.lessons.map(lesson => ({course, lesson})));
}
