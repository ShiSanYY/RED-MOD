"""Extract selected official x64 CDB files using bounded HTTPS ZIP range reads."""
import io
import json
from pathlib import Path
import struct
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://windbg.download.prss.microsoft.com/dbazure/prod/1-2606-22001-0/windbg.msixbundle'
SIZE = 1188564441  # Verified Content-Length for the pinned official package.


class Remote(io.RawIOBase):
    def __init__(self, base=0, size=SIZE):
        self.base, self.size, self.pos = base, size, 0
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, offset, whence=0):
        position = offset + (0 if whence == 0 else self.pos if whence == 1 else self.size)
        if position < 0: raise ValueError('Negative seek')
        self.pos = position
        return position
    def read(self, length=-1):
        length = min(self.size-self.pos, length if length >= 0 else self.size-self.pos)
        if length <= 0: return b''
        if length > 128*1024*1024: raise ValueError('Range budget exceeded')
        start = self.base+self.pos
        request = urllib.request.Request(URL, headers={'Range': f'bytes={start}-{start+length-1}'})
        with urllib.request.urlopen(request, timeout=45) as response:
            expected = f'bytes {start}-{start+length-1}/{SIZE}'
            if response.status != 206 or response.headers.get('Content-Range') != expected:
                raise ValueError('Unexpected range response')
            data = response.read(length+1)
        if len(data) != length: raise ValueError('Range length mismatch')
        self.pos += length
        return data


def main():
    remote = Remote()
    outer = zipfile.ZipFile(remote)
    entry = outer.getinfo('windbg_win-x64.msix')
    if entry.compress_type != 0: raise ValueError('Inner archive must be stored')
    remote.seek(entry.header_offset)
    header = remote.read(30)
    if header[:4] != b'PK\x03\x04': raise ValueError('Invalid local header')
    name_size, extra_size = struct.unpack_from('<HH', header, 26)
    base = entry.header_offset + 30 + name_size + extra_size
    inner = zipfile.ZipFile(Remote(base, entry.file_size))
    selected = [i for i in inner.infolist() if len(Path(i.filename).parts) == 2
                and Path(i.filename).parts[0] == 'amd64'
                and (i.filename.lower().endswith('.dll') or i.filename.lower() == 'amd64/cdb.exe')]
    if not selected: raise ValueError('No x64 debugger components')
    folder = (ROOT/'research/debugger/portable').resolve()
    records = []
    for item in selected:
        destination = (folder/item.filename).resolve()
        if not destination.is_relative_to(folder): raise ValueError('Unsafe archive path')
        destination.parent.mkdir(parents=True, exist_ok=True)
        # ZipFile validates each file's CRC; signatures are checked before use.
        destination.write_bytes(inner.read(item))
        records.append({'name': item.filename, 'size': item.file_size, 'crc': hex(item.CRC)})
        print('EXTRACTED '+item.filename, flush=True)
    (folder.parent/'portable_manifest.json').write_text(json.dumps({'url': URL, 'package':entry.filename,'files':records},indent=2),encoding='utf-8')


if __name__ == '__main__': main()
