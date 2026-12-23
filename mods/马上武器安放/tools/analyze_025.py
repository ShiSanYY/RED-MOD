"""Offline comparisons for the observed 0.2.5 session and action headers."""
from pathlib import Path
import importlib.util,json,struct,sys
M=Path(__file__).resolve().parents[1]
p=M/'research/public/CDMW-Full/tools/placement_studio/paac_layout.py'
sp=importlib.util.spec_from_file_location('layout',p);layout=importlib.util.module_from_spec(sp);sys.modules[sp.name]=layout;sp.loader.exec_module(layout)
out={}
for name,indices in [('ride_upper',[55,58]),('ride_weapon_upper',[23]),('ride_weapon_twohandsword_upper',[2])]:
    data=next((M/'research/extracted').rglob(name+'.paac')).read_bytes();actions,tables,blob,*_=layout.read_layout(data)
    reader=layout.Reader(data);reader.value('I');rows=[]
    for i in range(len(actions)):
        at=reader.pos;h=reader.take(156);reader.take(struct.unpack_from('<I',h,140)[0]);reader.array(1);reader.array(2);reader.timed();assert reader.value('B')==0
        if i in indices:
            row={'action':i,'header_offset':at,'duration':actions[i].duration,'clip':tables[1][actions[i].clip_index],
                 'floats_0_104':struct.unpack('<26f',h[:104]),'header_hex':bytes(h).hex()}
            rows.append(row);print(name,i,actions[i].duration,row['floats_0_104'])
    out[name]=rows
frames=M/'research/runtime/frames-0.2.5-23344-37729437.bin';data=frames.read_bytes();rows=list(struct.iter_unpack('<12Q',data[:len(data)//96*96]))
last=None;changes=[]
for row in rows:
    if row[2:4]!=last:changes.append({'frame':row[1],'tick':row[0],'result':row[2],'stage':row[3]});last=row[2:4]
phase=M/'research/runtime/phases-0.2.5-23344-37729437.bin';data=phase.read_bytes();first=struct.unpack_from('<12Q',data);end=struct.unpack_from('<12Q',data,len(data)-96)
out['frame_changes']=changes;out['phase_range']={'first_tick':first[0],'last_tick':end[0],'first_frame':first[1],'last_frame':end[1]}
print('phase range',out['phase_range']);print('frame changes',changes)
around=[]
for off in range(0,len(data),96):
    r=struct.unpack_from('<12Q',data,off)
    if any(abs(r[1]-x)<2 for x in (12077,12276)):
        t=struct.unpack_from('<10f2h',data,off+48)
        around.append({'frame':r[1],'phase':r[2]&0xffffffff,'index':r[2]>>32,'keys':[r[4]&0xffffffff,r[4]>>32],'flags':hex(r[5]),'transform':t})
out['transition_phases']=around
for row in around:
    if row['index']==0:print(row)
dest=M/'research/refinement-0.2.6';dest.mkdir(exist_ok=True)
(dest/'ANALYSIS.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
