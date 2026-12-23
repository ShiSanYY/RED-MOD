"""Lossless parser for build 2850's partprefabtable.pappt, derived locally.

Two counted tables. Text is u8 byte length INCLUDING NUL, not a varint.
Original records and the second table must round-trip unchanged.
"""
from dataclasses import dataclass
import struct

@dataclass(frozen=True)
class Row:
    name: str
    folder: str
    socket: str
    flag: int
    extra: str
    flag2: int
    parts: tuple

def text(s):
    b=s.encode('utf-8')+b'\0'
    if len(b)>255 or '\0' in s: raise ValueError('Invalid PAPPT string')
    return bytes([len(b)])+b

def encode_row(r):
    if len(r.parts)>255: raise ValueError('Too many components')
    return (text(r.name)+text(r.folder)+text(r.socket)+bytes([r.flag])+text(r.extra)
            +bytes([r.flag2,len(r.parts)])+b''.join(text(n)+bytes([f]) for n,f in r.parts))

def parse(data):
    p=0
    def take(n):
        nonlocal p
        if n<0 or p+n>len(data): raise ValueError('Truncated PAPPT')
        out=data[p:p+n];p+=n;return out
    def byte(): return take(1)[0]
    def string():
        raw=take(byte())
        if not raw or raw[-1:]!=b'\0' or b'\0' in raw[:-1]: raise ValueError('Invalid text boundary')
        return raw[:-1].decode('utf-8')
    def count():
        n=struct.unpack('<I',take(4))[0]
        if n>100000: raise ValueError('Unexpected table size')
        return n
    header=take(8)
    if header!=bytes(8): raise ValueError('Unknown PAPPT version')
    rows=[]
    for _ in range(count()):
        name,folder,socket=string(),string(),string()
        flag,extra,flag2=byte(),string(),byte()
        parts=tuple((string(),byte()) for _ in range(byte()))
        rows.append(Row(name,folder,socket,flag,extra,flag2,parts))
    groups=[(string(),string()) for _ in range(count())]
    if p!=len(data): raise ValueError('Trailing bytes')
    return rows,groups

def encode(rows,groups):
    return bytes(8)+struct.pack('<I',len(rows))+b''.join(encode_row(r) for r in rows)+struct.pack('<I',len(groups))+b''.join(text(n)+text(p) for n,p in groups)
