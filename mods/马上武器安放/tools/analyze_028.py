from pathlib import Path
import json,struct,collections
M=Path(__file__).resolve().parents[1];O=M/'research/fade-failure-0.2.8'
p=next((M/'research/runtime').glob('transitions-0.2.7-24060-*.bin'));data=p.read_bytes();data=data[:len(data)//96*96];(O/'transitions-complete.bin').write_bytes(data)
rows=list(struct.iter_unpack('<12Q',data));samples=[];current=None
for r in rows:
 if r[2] in (100,101):
  current={'tick':r[0],'frame':r[1],'phase':r[2]-100,'holder':r[4],'children':r[5:7],'leaves':r[7:9],'parts':[bytearray(),bytearray()]};samples.append(current)
 elif current and r[2] in (110,111):
  b=struct.pack('<6Q',*r[6:]);current['blend']=b.hex();current['weights']={hex(off+0x48):struct.unpack_from('<f',b,off)[0] for off in (8,12,16,20,28,32,36,40)};current['flags']=list(b[:8])
 elif current and r[2] in (120,121):current['parts'][r[2]-120]+=struct.pack('<6Q',*r[6:])
for s in samples:
 parts=s.pop('parts');s['clips']=[]
 for b in parts:
  if len(b)<194:continue
  s['clips'].append({'request':struct.unpack_from('<I',b,0x90)[0],'resource':hex(struct.unpack_from('<Q',b,0x18)[0]),'current':struct.unpack_from('<f',b,0xb0)[0],'duration':struct.unpack_from('<f',b,0xa0)[0],'request58':struct.unpack_from('<f',b,0x58)[0],'request68':struct.unpack_from('<f',b,0x68)[0],'request6c':struct.unpack_from('<f',b,0x6c)[0]})
(O/'TEMPORAL-SAMPLES.json').write_text(json.dumps(samples,indent=2),encoding='utf8')
changes=[];last=None
for s in samples:
 key=tuple(c['request'] for c in s['clips'])
 if key!=last:changes.append(s);last=key
print('RECORDS',len(rows),'SAMPLES',len(samples))
print(json.dumps(changes[:15],indent=2))
state=json.loads((O/'LIVE-STATE.json').read_text());b=bytes.fromhex(next(s['raw'] for s in state['symbols'] if s['name'].endswith('::draw_fade')))
# Model size168, DrawClock size32 in current x64 ABI.
print('FADE',{'clock':struct.unpack_from('<QQIff',b,336),'values':struct.unpack_from('<fffBBB',b,368)})
