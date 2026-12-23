"""Read local PDB CodeView data symbol locations, no debugger attachment."""
from pathlib import Path
import struct,json
M=Path(__file__).resolve().parents[1];d=(M/'build/0.2.7/MaShangWuQiAnFang.pdb').read_bytes()
block,_,_,size,_,index=struct.unpack_from('<6I',d,32)
ids=struct.unpack_from('<'+str((size+block-1)//block)+'I',d,index*block)
directory=b''.join(d[i*block:(i+1)*block] for i in ids)[:size]
n=struct.unpack_from('<I',directory)[0];sizes=struct.unpack_from('<'+str(n)+'I',directory,4);pos=4+4*n;streams=[]
for size in sizes:
 count=0 if size==0xffffffff else (size+block-1)//block
 ids=struct.unpack_from('<'+str(count)+'I',directory,pos);pos+=count*4
 streams.append(b''.join(d[i*block:(i+1)*block] for i in ids)[:size])
symstream=struct.unpack_from('<H',streams[3],20)[0];s=streams[symstream];pos=0;out=[]
while pos+4<=len(s):
 length,kind=struct.unpack_from('<HH',s,pos);body=s[pos+4:pos+2+length]
 if kind in (0x110c,0x110d) and len(body)>10:
  typ,offset,section=struct.unpack_from('<IIH',body);name=body[10:].split(b'\0')[0].decode('utf8','replace')
  if any(x in name for x in ('draw_fade','fade_fault','observed_models','fade_clock_frames')):out.append({'name':name,'offset':offset,'section':section,'type':typ})
 pos+=length+2
(M/'research/fade-failure-0.2.8/PDB-SYMBOLS.json').write_text(json.dumps(out,indent=2),encoding='utf8');print(out)
