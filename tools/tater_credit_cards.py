# SPDX-License-Identifier: GPL-3.0-only
"""Build ordinary device cards for optional contributor credits."""
from urllib.parse import unquote, urlsplit

from tater_course_stream import FIELD, Step
from tater_credits import device_text
from tater_scene import compile_scene, validate_scene, width


def _fits(line):
    return len(line) <= 63 and width(line, False) <= 216


def rows(text):
    """Wrap literal author text in the small font, splitting long names and handles."""
    line = ''
    for word in text.split():
        candidate = (line + ' ' + word).strip()
        if _fits(candidate):
            line = candidate
            continue
        if line:
            yield line
        line = ''
        for char in word:
            if not _fits(line + char):
                yield line
                line = ''
            line += char
    if line:
        yield line


def _scene(heading, body, label):
    # The normal footer draws the outlined OCT+ and its caption. Author data is
    # literal ink, so brackets or underscores in artist names never make controls.
    scene = bytearray(compile_scene('card', '_' + heading, right=label))
    for i, line in enumerate(body):
        assert line and _fits(line) and i < 6
        scene.extend((len(line), 12 + width(line, False)//2, 52 + 22*i))
        scene.extend(line.encode('ascii'))
    validate_scene(scene)
    return bytes(scene)


def credit_steps(credits, lesson, last_lesson):
    """After the authored steps, before the existing completion and farewell."""
    pages = []
    def page(heading, *paragraphs):
        body = [line for paragraph in paragraphs for line in rows(paragraph)]
        pages.extend((heading, body[i:i+6]) for i in range(0,len(body),6))
    for entry in credits:
        if lesson not in (entry['lessons'] or [last_lesson]):
            continue
        name = entry.get('device_name') or device_text(entry['name'])
        about = device_text(entry['about']) if entry['about'] else ''
        page('Lesson credits' if entry['lessons'] else 'Course credits',
             name, about if about is not None else 'Read the introduction on the installer.')
        if entry['channel']:
            handle = unquote(urlsplit(entry['channel']).path.lstrip('/'))
            page('YouTube channel', device_text(handle) or name, 'Find the link on the installer.')
        for video in entry['videos']:
            # The short URL survives offline use. The installer has the clickable link.
            page('YouTube video', device_text(video['title']) or 'Watch on YouTube',
                 video['url'].removeprefix('https://'), 'Find the link on the installer.')
    for i, (heading,body) in enumerate(pages):
        label = 'Done' if i+1 == len(pages) else 'Next'
        yield Step(1, 0, ((FIELD['TEXT'], _scene(heading,body,label)),
                           (FIELD['RIGHT'], label.encode('ascii')+b'\0')))
