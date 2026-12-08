# SPDX-License-Identifier: GPL-3.0-only
"""Read course Markdown while preserving ordered, repeated step fields.

Adapted from Teachie Beachie's tutorial/tp/lesson.py,
in the SLOOP and Felucca FM-1 firmware lineage.
"""
from dataclasses import dataclass, field
from pathlib import Path
import re


@dataclass
class AuthoredStep:
    n: int
    kind: str
    text: str
    line: int
    subs: list = field(default_factory=list)
    tags: set = field(default_factory=set)


class Lesson:
    """Number, title, named phrases and numbered steps. The fit decodes phrases."""
    def __init__(self, path, decode_phrase=str):
        self.path=Path(path)
        self.head={}
        self.phrases={}
        self.steps=[]
        lines=self.path.read_text(encoding='utf-8').splitlines()
        heading=re.fullmatch(r'# Lesson (\d+):\s*(.+)',lines[0] if lines else '')
        if not heading:
            raise ValueError(f'{path}: expected a numbered lesson heading')
        self.number=int(heading[1])
        self.title=heading[2].strip()
        section=None
        last=None
        where=None
        for line_number,line in enumerate(lines[1:],2):
            if line.startswith('## '):
                section=line[3:].strip().lower()
                last=None
                where=None
                continue
            if section not in (None,'steps') or not line.strip():
                continue
            match=re.fullmatch(r'(\d+)\.\s+\*\*([^:*]+):\*\*\s*(.*)',line)
            if section=='steps' and match:
                last=AuthoredStep(int(match[1]),match[2].strip(),match[3].strip(),line_number)
                if last.n!=len(self.steps)+1:
                    raise ValueError(f'{path}:{line_number}: expected step {len(self.steps)+1}')
                self.steps.append(last)
                where='text'
                continue
            match=re.fullmatch(r'\s*[-*]\s+\*\*([^:*]+):\*\*\s*(.*)',line)
            if match:
                key,value=match[1].strip(),match[2].strip()
                if section is None:
                    self.head[key]=value
                    where=('head',key)
                    continue
                if last:
                    last.subs.append([key,value])
                    where='sub'
                    continue
            if line.startswith(' ') and where:
                suffix=' '+line.strip()
                if where=='text':
                    last.text+=suffix
                elif where=='sub':
                    last.subs[-1][1]+=suffix
                else:
                    self.head[where[1]]+=suffix
            elif section=='steps':
                raise ValueError(f'{path}:{line_number}: expected a step or a field')
        for key,text in self.head.items():
            if key.lower().startswith('phrase '):
                self.phrases[key[7:].strip().upper()]=decode_phrase(text)
        for step in self.steps:
            def strip_tags(text):
                step.tags.update(t.strip().lower() for t in re.findall(r'\*\(([^)]*)\)\*',text))
                return re.sub(r'\s*\*\([^)]*\)\*','',text).strip()
            step.text=strip_tags(step.text)
            step.subs=[(key,strip_tags(text)) for key,text in step.subs]
