# SPDX-License-Identifier: GPL-3.0-only
"""Offline regression tests with deliberately distinct native sections and private working edits."""
import base64
from copy import deepcopy
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'port'),str(ROOT/'tools')]
from house_one import (TRACK_OFFSET, TRACK_SIZE, STEPS_OFFSET, encode_song, editor_song, fnv,
                       import_song, decode_song)
from inspect_song import inventory, project, check_assets, export_selected
from tater_course4 import parse_course


def change(raw, offset, data):
    data_bytes = bytearray(raw)
    data_bytes[offset:offset+len(data)] = data
    data_bytes[-4:] = struct.pack('<I',fnv(data_bytes[:-4]))
    return bytes(data_bytes)


class MusicTest(unittest.TestCase):
    def setUp(self):
        stock = encode_song()
        self.spec = editor_song(stock)
        self.order, self.saved = decode_song(stock)
        self.working = change(self.saved[2],8,struct.pack('<h',137))
        self.spec['objects'][0].update(data=base64.b64encode(self.working).decode(),
                                       crc=zlib.crc32(self.working))

    def test_divergent_and_partial(self):
        self.assertIn('warning', inventory(self.spec))
        with self.assertRaisesRegex(ValueError,'choose'):
            import_song(self.spec)
        self.assertEqual(import_song(self.spec,'all'),(self.order,self.saved))
        for occupied in range(5):
            spec = deepcopy(self.spec)
            del spec['objects'][1+occupied:]
            self.assertEqual(import_song(spec,'loop')[1],[self.working]*4)
            if occupied:
                self.assertEqual(import_song(spec,'A')[1],[self.saved[0]]*4)
            if occupied<4:
                with self.assertRaises(ValueError):
                    import_song(spec,'D')
        spec['objects'].pop(2)  # B absent, D unrelated
        order = bytes([2,0,0,0,2,8,0,4])+self.order[8:]
        spec['order'] = base64.b64encode(order).decode()
        self.assertEqual(import_song(spec,'arrangement'),
                         (order,[self.saved[0],self.saved[2],self.saved[2],self.saved[2]]))
        del spec['objects'][2]
        with self.assertRaisesRegex(ValueError,'section C'):
            import_song(spec,'arrangement')

    def test_corrupt(self):
        self.spec['objects'][0]['crc'] ^= 1
        with self.assertRaisesRegex(ValueError,'checksum'):
            import_song(self.spec,'loop')

    def test_assets(self):
        self.assertFalse(check_assets(self.saved))
        for engine,parameter,source,expected in [(9,7,10,'B3'),(8,0,8,'slot 1'),(4,0,11,'slot 4')]:
            raw = change(self.working,TRACK_OFFSET+132,bytes([engine]))
            raw = change(raw,TRACK_OFFSET+106+2*parameter,struct.pack('<h',source))
            self.assertIn(expected,check_assets([raw])[0])
        for value,name in [(37,'USR1'),(41,'USR3+4'),(45,'SYN4')]:
            raw = change(self.working,TRACK_OFFSET+3*TRACK_SIZE+106,struct.pack('<h',value))
            self.assertIn(name,check_assets([raw])[0])

    def test_ties_micro_and_drum_lanes(self):
        notes = bytes([60,0,0,0,1,0,0,98,0,0, 0,0,0,0,0,1,0,0,0,0,
                       60,64,0,0,2,0,8,100,0,0, 0,0,0,0,0,2,0,0,0,0])
        raw = change(self.working,TRACK_OFFSET+STEPS_OFFSET,notes)
        raw = change(raw,TRACK_OFFSET+774,bytes([63]))
        raw = change(raw,TRACK_OFFSET+3*TRACK_SIZE+STEPS_OFFSET,struct.pack('<HII',17,2<<8,3))
        result = project(raw,'all')['tracks']
        self.assertEqual(result[0]['events'][0]['steps'],3)
        self.assertEqual(result[0]['events'][1]['note'],'E4')
        self.assertEqual(result[0]['timing'][0]['nudge'],-1)
        self.assertEqual(result[3]['events'][0]['hits'],4)
        self.assertEqual(result[3]['events'][1]['level'],'soft')

    def test_private_roundtrip(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            path = folder/'only.sloopsong'
            selected = import_song(self.spec,'loop')
            export_selected(path,'loop',*selected)
            with self.assertRaises(FileExistsError):
                export_selected(path,'loop',*selected)
            clean = json.loads(path.read_text())
            self.assertEqual(len(clean['objects']),1)
            self.assertEqual(import_song(clean),selected)
            file = folder/'01-listen.md'
            file.write_text('# Lesson 1: Listen\n## Steps\n1. **Setup:** song BACKING section A\n2. **Card:** Listen.\n   - **OCT+:** Done\n')
            pack = folder/'listen.tater'
            src = folder/'private.sloopsong'
            src.write_text(json.dumps(self.spec))
            subprocess.run([sys.executable,'-B',ROOT/'port/pack_course.py','--song',src,
                            '--song-source','loop',pack,file],check=True,capture_output=True)
            self.assertEqual(decode_song(parse_course(pack.read_bytes())[1]),selected)
            self.assertEqual(json.loads(src.read_text()),self.spec)


if __name__ == '__main__':
    unittest.main()
