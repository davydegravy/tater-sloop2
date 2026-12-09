# SPDX-License-Identifier: GPL-3.0-only
"""Read course contributor credits shared by the packer and the installer."""
import json
import re
import unicodedata
from urllib.parse import parse_qs, unquote, urlsplit, quote


def _fields(value, allowed, where):
    if not isinstance(value, dict) or value.keys() - set(allowed):
        raise ValueError(f'{where}: expected fields from {", ".join(allowed)}')
    return value


def _text(value, where):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f'{where}: expected nonempty text on one line')
    return value.strip()


def _youtube(value, channel=False):
    raw = _text(value, 'YouTube link')
    url = urlsplit(raw)
    if url.scheme != 'https' or url.netloc.lower() not in (
            'www.youtube.com', 'youtube.com', 'm.youtube.com', 'youtu.be'):
        raise ValueError(f'expected an HTTPS YouTube link: {raw}')
    host = url.netloc.lower()
    path = url.path.removesuffix('/')
    if channel:
        path = unquote(path)
        if host != 'youtu.be' and re.fullmatch(r'/(?:@[\w.\-·]+|(?:channel|user|c)/[\w.\-]+)', path):
            return 'https://www.youtube.com' + quote(path, safe='/@')
        raise ValueError(f'expected a YouTube channel or @handle link: {raw}')
    if host == 'youtu.be':
        ident = path[1:]
    elif path == '/watch':
        ids = parse_qs(url.query).get('v', [])
        ident = ids[0] if len(ids) == 1 else ''
    else:
        m = re.fullmatch(r'/(?:shorts|live)/([^/]+)', path)
        ident = m[1] if m else ''
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', ident):
        raise ValueError(f'expected a link to one YouTube video: {raw}')
    return 'https://youtu.be/' + ident


def read_credits(path, lesson_count):
    """Validate a .credits.json file and return normalized, ordered entries."""
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError(f'duplicate field {k!r}')
            obj[k] = v
        return obj

    try:
        data = _fields(json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique),
                       ('credits',), 'credits file').get('credits')
        if not isinstance(data, list):
            raise ValueError('expected a credits array')
        result = []
        for i, item in enumerate(data, 1):
            _fields(item, ('name','device_name','about','lessons','videos','channel'), f'credit {i}')
            name = _text(item.get('name'), 'author name')
            about = _text(item['about'], 'about') if 'about' in item else ''
            channel = _youtube(item['channel'], True) if 'channel' in item else ''
            lessons = item.get('lessons', [])
            if (not isinstance(lessons, list)
                    or not all(type(n) is int and 1 <= n <= lesson_count for n in lessons)
                    or len(set(lessons)) != len(lessons)):
                raise ValueError(f'lessons must be unique numbers from 1 to {lesson_count}')
            videos = item.get('videos', [])
            if not isinstance(videos, list):
                raise ValueError('expected an array of videos')
            clean = []
            for video in videos:
                _fields(video, ('title','url'), 'video')
                clean.append(dict(title=_text(video.get('title'), 'video title'), url=_youtube(video.get('url'))))
            entry = dict(name=name, about=about, lessons=lessons, videos=clean, channel=channel)
            if 'device_name' in item:
                entry['device_name'] = _text(item['device_name'], 'device_name')
                if not entry['device_name'].isascii():
                    raise ValueError('device_name must use printable ASCII for the FM-1 font')
            elif device_text(name) is None:
                raise ValueError(f'add a device_name in the FM-1 font for {name!r}')
            result.append(entry)
        return result
    except ValueError as e:
        raise ValueError(f'{path}: {e}') from e


def device_text(text):
    """Use the FM-1 font where possible. Preserve the original in the catalog."""
    text = text.translate(str.maketrans({'’':"'",'‘':"'",'“':'"','”':'"','–':'-','—':'-','…':'...'}))
    text = ''.join(c for c in unicodedata.normalize('NFKD',text) if not unicodedata.combining(c))
    return text if text.isascii() else None
