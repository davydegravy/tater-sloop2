# SPDX-License-Identifier: GPL-3.0-only
"""Send a course via an injected SLOOP 2 command-78 request/reply transport."""
import struct
import zlib
from tater_host import pack7, u21
from tater_pack import validate_content

FIT=b'sloop-2.8.5'


def send_course(image,exchange):
    if len(image)<32: raise ValueError('course header is incomplete')
    magic,version,fit,size,checksum,at,reserve=struct.unpack_from('<4sB11sIIII',image)
    data=image[32:]
    if (magic,fit)!=(b'T2PK',FIT) or version not in (1,2,3,4) or (version>1 and data[:4]!=b'T2C4') or data[:4] not in (b'T2C1',b'T2C2',b'T2C3',b'T2C4') or size!=len(data) or size>81408 or reserve!=1024 or at+reserve!=size or data[at:]!=b'\xff'*reserve or zlib.crc32(data)!=checksum:
        raise ValueError('course identity, layout or checksum is invalid')
    if data[:4] != b'T2C1':
        if data[:4] == b'T2C4':
            from tater_course4 import parse_course
        else:
            from tater_course2 import parse_content
        from house_one import validate_song
        from pack_lesson import validate_fit_behavior
        _, song = parse_course(image) if data[:4] == b'T2C4' else parse_content(data[:at], fit_behavior=validate_fit_behavior)
        if image[4] != 4: validate_song(song)
    else:
        validate_content(data[:at])

    def request(op,args=b''):
        reply=bytes(exchange(bytes([op])+args))
        if reply[:2]!=bytes([op,0]):
            raise RuntimeError(f'TATER command {op} returned {list(reply)}')
        return reply[2:]
    if request(0)!=b'\x01'+FIT+b'\0':
        raise ValueError('the connected firmware has a different fit')
    if data[:4] != b'T2C1':
        # The five-step firmware has the same fit ID and only reads format 1.
        # Probe before BEGIN, which erases the destination header.
        formats = bytes(exchange(bytes([14])))
        if formats[:2] != bytes([14, 0]) or data[3]-ord("0") not in formats[2:]:
            raise ValueError('The connected firmware cannot read this course format.')
        feature = {2: 0x40, 3: 0x41, 4: 0x42}.get(version)
        if feature is not None and feature not in formats[2:]:
            raise ValueError('Install the latest TATER firmware in step 1, then send these lessons again.')
    slots=request(2)
    if len(slots)!=4: raise ValueError('invalid slot inventory')
    # Replace this course, resume its interrupted install, or use a verified empty slot.
    preferred=(1,0,2,3)
    k=next((k for kind in (1,2,0) for k in preferred if slots[k]==kind),None)
    if k is None: raise ValueError('All slots are occupied. Choose what to free in the editor.')
    request(3,bytes([k])+pack7(image[:32]))
    for pos in range(0,size,256):
        request(4,bytes([k])+u21(pos)+pack7(data[pos:pos+256]))
    request(5,bytes([k]))
    return k
