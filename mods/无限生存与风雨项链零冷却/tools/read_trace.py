import json,struct,time
import pefile
from memory_readonly import find_game,Reader
from static_survey import ROOT
import native_loader as loader
game=find_game();path=ROOT/'build/resource-trace-v1/ResourceTrace.dll'
mapped=[m for m in loader.modules(game[0]) if m['path'].resolve()==path.resolve()]
if len(mapped)!=1:raise ValueError('Trace module unavailable')
pe=pefile.PE(str(path));exports={s.name.decode():s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name}
r=Reader(*game[:3]);base=mapped[0]['base']
try:
    seq=r.ptr(base+exports['TraceSequence']);count=r.ptr(base+exports['TraceCount'])
    if seq%2 or count>128:raise ValueError('Trace currently updating; retry read later')
    rows=[struct.unpack('<12Q',r.read(base+exports['TraceRows']+i*96,96)) for i in range(count)]
    seq2=r.ptr(base+exports['TraceSequence'])
finally:r.close()
result={'pid':game[0],'stable':seq==seq2,'sequence':[seq,seq2],'rows':[dict(zip(['entry','root','type','current','max','marker','actor','actor_vtable','actor_id','thread','hits','last_tick'],v)) for v in rows]}
out=ROOT/f'research/runtime/trace_{time.time_ns()}.json';out.write_text(json.dumps(result,indent=2),encoding='utf-8')
for row in result['rows']:
    for k in ('entry','root','marker','actor','actor_vtable'):row[k]=hex(row[k])
print(json.dumps({'output':str(out),**result},indent=2))
