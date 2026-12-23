from pathlib import Path
import importlib.util,sys,struct
M=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(M/'research/public/CDMW-Full/tools/placement_studio'));import paac_layout as l
for name,indices in [('ride_weapon_twohandsword_upper',[0,1,2]),('ride_weapon_upper',[0,23]),('ride_upper',[55,58])]:
 p=next((M/'build/0.2.6/Resources/files').rglob(name+'.paac'),None) or next((M/'research/extracted').rglob(name+'.paac'))
 data=p.read_bytes();actions,t,*_=l.read_layout(data);r=l.Reader(data);r.value('I')
 for i in range(len(actions)):
  at=r.pos;h=r.take(156);r.take(struct.unpack_from('<I',h,140)[0]);r.array(1);r.array(2);r.timed();r.value('B')
  if i not in indices:continue
  print(name,i,t[1][actions[i].clip_index],hex(at),bytes(h).hex())
  print('halves',[(hex(j),round(struct.unpack_from('<e',h,j)[0],6)) for j in range(8,104,2) if .01<abs(struct.unpack_from('<e',h,j)[0])<10])
