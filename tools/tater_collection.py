# SPDX-License-Identifier: GPL-3.0-only
"""Portable catalog and C4 resource directory. Fits validate every source first."""
import base64
import json
from pathlib import Path
import struct
import subprocess

from tater_credits import read_credits
from tater_scene import width

WEB = Path(__file__).parent / 'collection'


def read_bank(raw, count, check=None):
    """Decode the resource bank and validate each distinct fit asset once."""
    if not 1 <= count <= 63 or not 7 <= len(raw) <= 65535 or raw[:4] != b'T4B1':
        raise ValueError('invalid collection directory')
    size = raw[4]
    start = 5 + count * 5
    first = start + 2*(size+1)
    if size > count or bool(size) != (check is not None) or first >= len(raw):
        raise ValueError('wrong resource count for this firmware')
    offsets = struct.unpack_from(f'<{size+1}H', raw, start)
    end = offsets[0]
    if (not first < end <= len(raw) or offsets[-1] != len(raw) or raw[end-1]
            or any(c and not 32 <= c <= 126 for c in raw[first:end])):
        raise ValueError('invalid collection labels')
    assets = []
    for a,b in zip(offsets, offsets[1:]):
        if not a < b <= len(raw):
            raise ValueError('invalid resource bounds')
        check(raw[a:b])
        assets.append(raw[a:b])

    def label(i):
        if i < first or i >= end or (i != first and raw[i-1]):
            raise ValueError('invalid collection label offset')
        text = raw[i:raw.index(0,i)].decode('ascii')
        if len(text)>24:
            raise ValueError('oversized device label')
        return text

    rows = []
    for i in range(1, count+1):
        author, group, asset = struct.unpack_from('<HHB', raw, 5*i)
        if (asset >= size if size else asset != 255):
            raise ValueError('invalid music selection')
        rows.append((label(author), label(group), assets[asset] if size else None))
    return rows


def short_label(text):
    """Keep public spelling on the web. Authors can supply shorter device text."""
    if not isinstance(text, str) or not text.isascii() or not text.isprintable():
        raise ValueError('provide a printable ASCII device label')
    text = text.strip()
    if len(text) <= 24 and width(text, False) <= 208:
        return text
    text = text[:21]
    while text and width(text+'...', False)>208:
        text = text[:-1]
    return text+'...'


def catalog_course(content, info, credits=(), *, check=None, bank=False):
    """Convert a validated C4 image into a source for the shared collection UI."""
    if content[:4] != b'T2C4':
        raise ValueError('only C4 lessons can be combined')
    font, count, _, font_size = struct.unpack_from('<HBBH',content,4)
    after = font+font_size
    raw = content[after:]
    if bank:
        rows = read_bank(raw,count,check)
    else:
        if check:
            check(raw)
        elif raw:
            raise ValueError('unexpected music resource')
        rows = None
    b64 = lambda data: base64.b64encode(data).decode('ascii')
    resources = []
    lessons = []
    offsets = [*struct.unpack_from(f'<{count}H',content,10),font]
    for number,(a,b) in enumerate(zip(offsets,offsets[1:]),1):
        record = content[a:b]
        title = record[2:record.index(0,2)].decode('ascii')
        contributors = [c for c in credits if number in c['lessons']]
        if not contributors:
            contributors = [c for c in credits if not c['lessons']]
        author = ', '.join(c['name'] for c in contributors) or info.get('author','')
        display = ', '.join(c.get('device_name') or c['name'] for c in contributors)
        display = display or info.get('deviceAuthor') or author
        group = info.get('deviceTitle') or info['title']
        if rows:
            display, group, music = rows[number-1]
            author = author or display
        else:
            music = raw
        if music and music not in resources:
            resources.append(music)
        lessons.append(dict(title=title, author=author, by=short_label(display),
                            group=short_label(group), record=b64(record),
                            music=resources.index(music) if music else None))
    return dict(fit=info["fit"],id=info['id'],title=info['title'],lessons=lessons,
                resources=list(map(b64,resources)),font=b64(content[font:after]))


def build_collection(manifest, output, fit, load, verify, wrapper):
    """Both the command line and the browser run the very same assembler."""
    entries = json.loads(manifest.read_text(encoding='utf-8'))
    if not isinstance(entries,list) or not entries:
        raise ValueError('list one or more source courses')
    courses = []
    ids = set()
    if manifest.resolve() == output.resolve():
        raise ValueError('keep the manifest separate from the collection')
    for item in entries:
        if not isinstance(item,dict) or not isinstance(item.get('pack'),str) or not item['pack'].strip():
            raise ValueError('each course needs a pack filename')
        if not isinstance(item.get('id'),str) or not item['id'] or item['id'] in ids:
            raise ValueError('each course needs a unique id')
        ids.add(item['id'])
        if not isinstance(item.get('title'),str) or not item['title'].strip():
            raise ValueError('each course needs a title')
        path = manifest.parent / item['pack']
        if path.resolve()==output.resolve():
            raise ValueError('keep the source packs separate from the collection')
        content, check, bank = load(path.read_bytes())
        sidecar = path.with_suffix('.credits.json')
        credits = read_credits(sidecar,content[6]) if sidecar.exists() else []
        courses.append(catalog_course(content,dict(item,fit=fit),credits,check=check,bank=bank))
    spec = json.dumps(dict(fit=fit,courses=courses),ensure_ascii=True)
    result = subprocess.run(['node', str(WEB/'build.mjs'), str(wrapper)],
                            input=spec.encode(), capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.decode().strip() or 'collection build failed')
    verify(result.stdout)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_bytes(result.stdout)
    print(f"{sum(len(c['lessons']) for c in courses)} lessons, {len(result.stdout)} bytes including transfer header")
