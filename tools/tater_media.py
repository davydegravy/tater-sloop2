#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Local narrated video preparation. A coding assistant selects cues and reviews evidence."""
import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

CACHE = Path(__file__).resolve().parents[1]/'build'/'tater-media'
STAMP = r'(?:\d+:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?'
TIMED = re.compile(rf'^({STAMP})\s+-->\s+({STAMP})')
PLAIN = re.compile(rf'^\[?({STAMP})\]?\s*(.*)$')
MODES = ('off','standard','detailed')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()[:24]


def seconds(value):
    result = 0
    for part in value.replace(',', '.').split(':'):
        result = result*60 + float(part)
    return round(result,3)


def captions(text, duration):
    """SRT, WebVTT, SBV, and copied transcripts with timestamps on separate lines."""
    text = text.lstrip('\ufeff').replace('\r\n','\n').replace('\r','\n').strip()
    cues = []
    def add(start, end, body):
        words = html.unescape(re.sub('<[^>]*>', '', ' '.join(body)))
        words = ' '.join(words.split())
        if not words or re.fullmatch(r'(?i)\[?(?:music|silence|applause|inaudible)\]?|[♪♫ ]+',words):
            return
        if start is not None and (start >= duration or end <= start):
            raise ValueError('caption times outside video or out of order')
        if cues and start is not None and start < cues[-1]['start']:
            raise ValueError('caption timestamps run backwards')
        cues.append(dict(id=len(cues)+1,start=start,end=min(end,duration),text=words))

    blocks = re.split(r'\n[ \t]*\n', text)
    sbv = re.compile(rf'^({STAMP}),({STAMP})$')
    if '-->' in text or (blocks and sbv.match(blocks[0].split('\n')[0])):
        for block in blocks:
            lines = block.strip().splitlines()
            if not lines or lines[0].startswith(('WEBVTT','NOTE','STYLE','REGION')):
                continue
            at = 0 if '-->' in lines[0] or sbv.match(lines[0]) else 1
            match = (TIMED.match(lines[at]) or sbv.match(lines[at])) if at < len(lines) else None
            if not match or any('-->' in s for s in lines[at+1:]):
                raise ValueError('malformed subtitle block')
            add(seconds(match[1]),seconds(match[2]),lines[at+1:])
    else:
        start, lines = None, []
        for line in text.splitlines():
            match = PLAIN.match(line.strip())
            if match:
                new = seconds(match[1])
                if start is not None:
                    add(start,new,lines)
                start, lines = new,[match[2]]
            else:
                lines.append(line)
        add(start,duration,lines)
    if not cues:
        raise ValueError('no speech found. Video lessons need a narrated demonstration')
    return cues


def command(args):
    result = subprocess.run(list(map(str,args)),capture_output=True,text=True,stdin=subprocess.DEVNULL)
    if result.returncode:
        raise ValueError(f'{Path(args[0]).name} failed: {result.stderr[-480:]}')
    return result.stdout


def ffmpeg(video, *args, seek=None):
    start = ['-ss',str(seek)] if seek is not None else []
    command(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file,pipe',*start,
             '-i',video,'-map_metadata','-1',*args])


def save(path, data):
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False,encoding='utf8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
        f.write('\n')
    os.replace(f.name,path)


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def prepare(args, metrics):
    video = args.video.resolve(strict=True)
    info = json.loads(command(['ffprobe','-v','error','-protocol_whitelist','file,pipe',
                               '-show_entries','format=duration:stream=codec_type,width,height',
                               '-of','json', video]))
    duration = float(info['format']['duration'])
    if not any(s['codec_type']=='video' for s in info['streams']):
        raise ValueError('expected a video')
    media = digest(video)
    if args.captions:
        source = dict(captions=digest(args.captions))
    else:
        if not args.model or not args.model.is_file():
            raise ValueError('supply --captions or a local whisper.cpp --model')
        if not any(s['codec_type']=='audio' for s in info['streams']):
            raise ValueError('video has no narration track')
        exe = shutil.which(str(args.whisper))
        if not exe:
            raise ValueError('whisper-cli not found. Use --whisper PATH or supply captions.')
        source = dict(model=digest(args.model), language=args.language,
                      whisper=digest(Path(exe)), cpu=args.cpu)
        if args.vocabulary:
            source['vocabulary'] = args.vocabulary
    directory = CACHE/media/fingerprint([1,source])
    directory.mkdir(parents=True,exist_ok=True)
    transcript = directory/'transcript.json'
    metrics['transcript_cached'] = transcript.exists()
    if not transcript.exists():
        if args.captions:
            raw = args.captions.read_text(encoding='utf-8-sig')
        else:
            with tempfile.TemporaryDirectory(dir=directory) as td:
                audio = Path(td)/'voice.wav'
                before = time.monotonic()
                ffmpeg(video,'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',audio)
                metrics['audio_seconds'] = round(time.monotonic()-before,3)
                before = time.monotonic()
                engine = [exe,'-m',args.model.resolve(),'-l',args.language,'-f',audio,
                          '-osrt','-of',Path(td)/'voice','-ml','80','-sow']
                if args.vocabulary:
                    engine += ['--prompt', args.vocabulary]
                try:
                    command(engine + (['-ng'] if args.cpu else []))
                except ValueError:
                    if args.cpu:
                        raise
                    # Metal or another accelerator can be unavailable in a sandbox.
                    metrics['cpu_retry'] = True
                    command(engine+['-ng'])
                metrics['transcription_seconds'] = round(time.monotonic()-before,3)
                raw = audio.with_suffix('.srt').read_text(encoding='utf8')
        save(transcript,captions(raw,duration))
    cues = read(transcript)
    meta = dict(video=str(video),sha256=media,duration=duration,source=source,mode=args.mode)
    save(directory/'session.json',meta)
    metrics.update(session=str(directory),mode=args.mode,cues=len(cues),timed=cues[0]['start'] is not None)
    return directory


def extract(directory,args,metrics):
    meta = read(directory/'session.json')
    mode = args.mode or meta['mode']
    if mode == 'off':
        raise ValueError('frame analysis is off. Change mode explicitly to review frames')
    cues = read(directory/'transcript.json')
    if args.crop and not re.fullmatch(r'[1-9]\d*:[1-9]\d*:\d+:\d+',args.crop):
        raise ValueError('use width:height:x:y in pixels')
    if not args.reason.strip():
        raise ValueError('describe what needs visual verification')
    video = Path(meta['video'])
    if digest(video) != meta['sha256']:
        raise ValueError('video changed. Prepare it again')
    frames = directory.parent/'frames'
    frames.mkdir(exist_ok=True)
    width = 768 if mode == 'standard' else 1280
    if args.crop:
        width = min(width,int(args.crop.split(':')[0]))
    filters = ([f'crop={args.crop}:exact=1'] if args.crop else []) + [f"scale='min({width},iw)':-2"]
    requests = {}
    for num in dict.fromkeys(args.cues):
        if not 1 <= num <= len(cues) or cues[num-1]['start'] is None:
            raise ValueError('select an existing timed cue')
        cue = cues[num-1]
        start, end = cue['start'],cue['end']
        if args.offset is not None:
            times = [start+args.offset]
            if times[0] < start-2 or times[0] > end+2:
                raise ValueError('choose a time within two seconds of the selected cue')
        elif mode == 'standard':
            times = [(start+end)/2]
        else:
            times = [start, (start+end)/2, end-0.10]
        for t in times:
            t = max(0, min(round(t,3),meta['duration']-.15))
            key = fingerprint([t,filters])
            row = requests.setdefault(key,dict(id=key,seconds=t,cues=[]))
            if num not in row['cues']:
                row['cues'].append(num)
    if len(requests) > (25 if mode == 'standard' else 75):
        raise ValueError('narrow this batch to important moments')
    for key, row in requests.items():
        path = frames/(key+'.png')
        row['cached'] = path.is_file()
        if not row['cached']:
            with tempfile.TemporaryDirectory(dir=frames) as td:
                temp = Path(td)/'capture.png'
                ffmpeg(video,'-an','-vf',','.join(filters),'-frames:v','1',temp,seek=row['seconds'])
                if not temp.exists():
                    raise ValueError('no frame at this time, try an earlier offset')
                os.replace(temp,path)
        row['file'] = str(path)
    metrics.update(mode=mode,reason=args.reason,frames=list(requests.values()),
                   extracted=sum(not f['cached'] for f in requests.values()))


def main():
    start = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action',required=True)
    p = sub.add_parser('prepare')
    p.add_argument('video',type=Path)
    p.add_argument('--mode',choices=MODES,default='standard')
    p.add_argument('--captions',type=Path)
    p.add_argument('--model',type=Path,default=os.getenv('TATER_WHISPER_MODEL'))
    p.add_argument('--language',default='en')
    p.add_argument('--vocabulary', help='short list of control and instrument names for Whisper')
    p.add_argument('--cpu',action='store_true',help='disable GPU acceleration')
    p.add_argument('--whisper',default=os.getenv('TATER_WHISPER','whisper-cli'))
    for action in ['frames','record','report']:
        p = sub.add_parser(action)
        p.add_argument('session',type=Path)
        if action == 'frames':
            p.add_argument('--cues',type=int,nargs='+',required=True)
            p.add_argument('--reason',required=True)
            p.add_argument('--mode',choices=MODES)
            p.add_argument('--crop')
            p.add_argument('--offset',type=float,help='seconds relative to cue start')
        if action == 'record':
            p.add_argument('--seen',nargs='*',default=[])
            p.add_argument('--note',required=True)
            p.add_argument('--tokens',type=int)
            p.add_argument('--human-minutes',type=float)
    args = parser.parse_args()
    metrics = dict(action=args.action)
    try:
        if args.action == 'prepare':
            directory = prepare(args,metrics)
        else:
            directory = args.session.resolve()
            if not (directory/'session.json').is_file() or CACHE not in directory.parents:
                raise ValueError('use the session directory printed by prepare')
        history = directory/'activity.jsonl'
        log = [json.loads(line) for line in history.read_text().splitlines()] if history.exists() else []
        if args.action == 'report':
            seen = [k for r in log for k in r.get('seen',[])]
            def total(key):
                values = [r[key] for r in log if r.get(key) is not None]
                return round(sum(values),3) if values else None
            print(json.dumps(dict(frames_extracted=total('extracted') or 0,frame_views=len(seen),
                                  unique_frames_reviewed=len(set(seen)),local_seconds=total('seconds'),
                                  reported_tokens=total('tokens'),reported_human_minutes=total('human_minutes'),
                                  notes=[r for r in log if r['action']=='record']),ensure_ascii=False))
            return
        if args.action == 'frames':
            extract(directory,args,metrics)
        if args.action == 'record':
            available = {f['id'] for r in log for f in r.get('frames',[])}
            if set(args.seen)-available:
                raise ValueError('record only frame IDs returned for this session')
            if (args.tokens or 0)<0 or (args.human_minutes or 0)<0:
                raise ValueError('usage cannot be negative')
            metrics.update(seen=args.seen,note=args.note,tokens=args.tokens,human_minutes=args.human_minutes)
        metrics['seconds'] = round(time.monotonic()-start,3)
        with history.open('a',encoding='utf8') as f:
            print(json.dumps(metrics,ensure_ascii=False),file=f)
        print(json.dumps(metrics,ensure_ascii=False))
    except (ValueError,OSError,KeyError,TypeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
