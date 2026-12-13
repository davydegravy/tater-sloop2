#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Inspect a SLOOP 2.8.5 export offline. Never open MIDI ports or write the original."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import zlib

from house_one import (ROOT, SECTIONS, SOURCES, TRACK_OFFSET, TRACK_SIZE, STEPS_OFFSET,
                       encode_sections, import_song, read_order, read_projects, decode_song, validate_song)

# Pinned project.c proj_trk_t, core.h step_t/dstep_t and params.c.
ENGINES = 'ANALOG DIGITAL PHASE LOFI SAMPLE VOICE TRIO WHEEL GRAIN FM6 PHYS NOISE'.split()
DIVISIONS = '1/4 1/8 1/16 1/32 8T 16T 1/2 1BAR 2BAR'.split()
LANES = 'KICK|KICK 2|SNARE|CLAP|HAT|OPEN HAT|PEDAL|RIM|SNARE 2|LOW TOM|HI TOM|CRASH|RIDE|SHAKER|CONGA|COWBELL'.split('|')
KITS = ('ACOUSTIC DEEP TIGHT BRIGHT DUST 808 909 606 80S VINTAGE TRAP DRILL BOOMBAP LO-FI '
        'PHONK HOUSE D.HOUSE TECHNO MINIMAL ELECTRO DISCO GARAGE JUNGLE DUBSTEP DEMBOW '
        'AMAPIANO AFRO LATIN TRIBAL SYNTHWV CHIP ARCADE GLITCH INDUSTR HYPER AMBIENT JAZZ '
        'USR1 USR2 USR3 USR4 USR3+4 SYN1 SYN2 SYN3 SYN4').split()
LEVELS = ('normal', 'ghost', 'soft', 'hard')
PARAMS = ('LEVEL ATK DEC SUS REL ED_FLT ED_PIT ED_SHP ED_FX LRATE LWAVE LPHASE LFADE LD_PIT '
          'LD_FLT LD_SHP LD_AMP AMODE ARATE AOCT AGATE ASWING APROB AHOLD AORDER ROOT SCALE '
          'QUANT TRANS SLEN SDIV SSWING SGATE DIST CHOR DLY REV VOICE GLIDE PAN MUTE GLMODE '
          'PRIO ALLOC DETUNE SLCR SLPAT SLRATE SLDEPTH CHORD TFLT STRUM VLEAD ITYPE IA IB IC '
          'IMIX FTYPE ESYNC LSYNC LTRIG LPOL E0 E1 E2 E3 E4 E5 E6 E7').split()


def preset_labels():
    table = ROOT / 'firmware/firmware/src/preset_trim.h'
    if not table.is_file():
        return {}
    return {(int(e), int(p)): label.strip() for e, p, label in
            re.findall(r'/\* (\d+)\.(\d+) ([^*]+)\*/', table.read_text())}


PRESETS = preset_labels()


def note(n):
    return 'C C# D D# E F F# G G# A A# B'.split()[n % 12] + str(n // 12 - 1)


def events(track, length, drums):
    # Attach ties and per-pitch continuations to the original onset, including
    # a bass note held underneath a newly struck chord.
    result, active = [], {}
    for i in range(length):
        row = track[STEPS_OFFSET+10*i:STEPS_OFFSET+10*i+10]
        if drums:
            mask, levels, rats = struct.unpack('<HII', row)
            for k, lane in enumerate(LANES):
                if mask & (1 << k):
                    result.append(dict(step=i+1, drum=lane, level=LEVELS[levels >> (2*k) & 3],
                                       hits=1+(rats >> (2*k) & 3)))
            continue
        count, kind, flags, velocity, levels, rats = row[4:]
        if kind == 1:
            for event in active.values():
                event['steps'] += 1
            continue
        previous, active = active, {}
        if kind == 2:
            continue
        if kind or count > 4 or any(n > 127 for n in row[:count]):
            raise ValueError(f'invalid synth step {i+1}')
        for k, pitch in enumerate(row[:count]):
            if flags & (8 << k) and pitch in previous:
                event = previous[pitch]
                event['steps'] += 1
            else:
                event = dict(step=i+1, note=note(pitch), midi=pitch, steps=1, velocity=velocity,
                             level=LEVELS[levels >> (2*k) & 3], hits=1+(rats >> (2*k) & 3))
                if flags & 0x83:
                    event.update(accent=bool(flags & 1), slide=bool(flags & 2), legato=bool(flags & 128))
                result.append(event)
            active[pitch] = event
    return result


def project(raw, detail=None):
    g = struct.unpack_from('<32h', raw, 8)
    report = dict(bpm=g[0], swing=g[1], tracks=[], dependencies=[])
    if detail:
        report['mix'] = dict(dust=g[27], duck=g[28], filter=g[29], drum_level=g[25],
                             drum_reverb=g[26], drum_delay=raw[73], delay_time=g[4], feedback=g[5])
    for idx in range(4):
        start = TRACK_OFFSET + idx*TRACK_SIZE
        t = raw[start:start+TRACK_SIZE]
        p = struct.unpack_from('<53h', t) + tuple(t[122:132]) + struct.unpack_from('<8h', t, 106)
        engine, preset = t[132:134]
        drums = idx == 3
        if not 1 <= p[29] <= 64 or not 0 <= p[30] < len(DIVISIONS):
            raise ValueError(f'track {idx+1} has an invalid length or division')
        if (drums and not 0 <= p[63] < len(KITS)) or (not drums and engine >= len(ENGINES)):
            raise ValueError(f'track {idx+1} has an unsupported sound')
        rows = events(t, p[29], drums)
        row = dict(track=idx+1, length=p[29], division=DIVISIONS[p[30]], onsets=len(rows),
                   level=g[25] if drums else p[0], muted=bool(p[40]))
        if drums:
            row['kit'] = KITS[p[63]]
        else:
            row.update(engine=ENGINES[engine], preset_index=preset, preset=PRESETS.get((engine, preset)))
        locks = []
        for step, param, val in struct.iter_unpack('<BBh', t[838:]):
            if step == 255:
                continue
            if step >= 64 or param >= len(PARAMS):
                raise ValueError('invalid parameter lock')
            locks.append(dict(step=step+1, parameter=PARAMS[param], value=val))
        sources = [('E0', p[63]), ('E7', p[70])] + [(l['parameter'], l['value']) for l in locks]
        for param, value in sources:
            asset = None
            if drums and param == 'E0' and value >= 37:
                asset = 'custom drum kit ' + (KITS[value] if value < len(KITS) else str(value))
            elif not drums and engine in (4, 8) and param == 'E0' and value >= 8:
                asset = f'user sample slot {value-7}'
            elif not drums and engine == 9 and param == 'E7' and value >= 8:
                asset = f'FM6 bank patch B{value-7}'
            if asset:
                report['dependencies'].append(f'track {idx+1} needs {asset} (not embedded)')
        if detail in (idx+1, 'all'):
            row.update(events=rows, parameters=dict(zip(PARAMS, p)), locks=locks)
            row['timing'] = [dict(step=i+1, nudge=((m & 63) ^ 32)-32, fill=m >> 6)
                             for i, m in enumerate(t[774:774+p[29]]) if m]
        report['tracks'].append(row)
    report['dependencies'] = sorted(set(report['dependencies']))
    return report


def inventory(spec):
    objects = read_projects(spec)
    result = {'working_matches': [], 'music': {}}
    for key, raw in sorted(objects.items()):
        name = 'loop' if not key else SECTIONS[key-2]
        if key and raw == objects[0]:
            result['working_matches'].append(name)
            result['music'][name] = 'same as loop'
        else:
            result['music'][name] = project(raw)
    try:
        order = read_order(spec)
        result['order'] = [dict(section=SECTIONS[order[4+2*i]], bars=order[5+2*i])
                           for i in range(order[0])]
        result['missing'] = sorted({s['section'] for s in result['order']} - result['music'].keys())
    except ValueError as exc:
        result['order_warning'] = str(exc)
    if len(objects) > 1 and not result['working_matches']:
        result['warning'] = 'Working loop differs from all saved sections. Choose which to use.'
    return result


def check_assets(sections):
    return sorted({issue for raw in set(sections) for issue in project(raw)['dependencies']})


def export_selected(dest, selection, order, sections):
    pairs = [(0, sections[order[4]])]
    if selection in ('all', 'arrangement'):
        pairs += list(enumerate(sections, 2))
    def b64(data):
        return base64.b64encode(data).decode('ascii')
    clean = dict(format='sloop-song', version=1, firmware='SLOOP 2.8.5', name='Lesson music',
                 order=b64(order), objects=[dict(id=k, len=len(data), crc=zlib.crc32(data), data=b64(data))
                                            for k, data in pairs])
    if import_song(clean) != (order, sections):
        raise ValueError('extracted song failed byte comparison')
    if dest.suffix.lower() != '.sloopsong':
        raise ValueError('extract to a new .sloopsong file')
    with dest.open('x', encoding='utf8') as out:
        json.dump(clean, out, indent=2)
        out.write('\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('song', type=Path)
    ap.add_argument('--source', choices=SOURCES)
    ap.add_argument('--track', choices=['1', '2', '3', '4', 'all'])
    ap.add_argument('--extract', type=Path, help='new file containing only selected projects')
    ap.add_argument('--verify', type=Path, help='check a compiled pack against the selection')
    ap.add_argument('--lesson', type=int, help='one-based lesson number for a collection')
    args = ap.parse_args()
    try:
        spec = json.loads(args.song.read_text(encoding='utf8'))
        if args.lesson is not None and not args.verify:
            ap.error('use --lesson with --verify')
        if args.source is None:
            if args.track or args.extract or args.verify:
                ap.error('select --source first')
            report = inventory(spec)
        else:
            order, sections = import_song(spec, args.source)
            detail = int(args.track) if args.track and args.track.isdigit() else args.track
            report = dict(source=args.source, dependencies=check_assets(sections), projects={})
            for k, raw in enumerate(sections):
                report['projects'][SECTIONS[k]] = ('same as ' + SECTIONS[sections.index(raw)]
                                                    if raw in sections[:k] else project(raw, detail))
            report['order'] = [[SECTIONS[order[4+i*2]], order[5+i*2]] for i in range(order[0])]
            report['score_bytes'] = len(encode_sections(order, sections))
            if args.verify:
                sys.path.insert(0, str(ROOT/'tools'))
                from tater_course4 import parse_course
                image = args.verify.read_bytes()
                lessons, score = parse_course(image)
                if image[5:16] != b'sloop-2.8.5':
                    raise ValueError('wrong firmware target')
                if image[4] == 4:
                    from tater_collection import read_bank
                    if not args.lesson or not 1 <= args.lesson <= len(lessons):
                        ap.error('select a valid --lesson for this collection')
                    author, group, score = read_bank(score,len(lessons),validate_song)[args.lesson-1]
                    report['entry'] = dict(lesson=args.lesson, author=author, course=group)
                elif args.lesson is not None:
                    ap.error('--lesson is only for collections')
                if not score or decode_song(score) != (order, sections):
                    raise ValueError('pack does not contain the selected projects and order')
                report['verified_pack_sha256'] = hashlib.sha256(image).hexdigest()
            if args.extract:
                export_selected(args.extract, args.source, order, sections)
        print(json.dumps(report, separators=(',', ':')))
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, struct.error) as e:
        ap.error(str(e))


if __name__ == '__main__':
    main()
