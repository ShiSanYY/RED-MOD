"""VM_READ-only capture of loaded settings and bone-follow calibration."""
from probe_mount import *
import hashlib,pefile
sys.path.insert(0,str(ROOT/'tools/maintenance'));import live_conflict_audit as audit
O=MOD/'research/distance-angle';O.mkdir(exist_ok=True)
# Reuse the local MSF/PDB parser with a different binary and a separate output.
source=(MOD/'tools/pdb_symbols_028.py').read_text('utf8').replace('build/0.2.7','build/0.2.9')
source=source.replace("('draw_fade','fade_fault','observed_models','fade_clock_frames')","('settings','bone_follower','bone_binding')")
source=source.replace('research/fade-failure-0.2.8/PDB-SYMBOLS.json','research/distance-angle/PDB-SYMBOLS.json')
exec(compile(source,str(MOD/'tools/pdb_symbols_028.py'),'exec'))
g=find_game();assert g
module=next(x for x in audit.modules(g[0]) if x['name']=='MaShangWuQiAnFang.asi')
local=MOD/'build/0.2.9/MaShangWuQiAnFang.asi'
assert hashlib.sha256(local.read_bytes()).digest()==hashlib.sha256(Path(module['path']).read_bytes()).digest()
pe=pefile.PE(str(local),fast_load=True);r=Reader(*g[:3]);out={'pid':g[0],'module':module,'symbols':[]}
try:
 for s in json.loads((O/'PDB-SYMBOLS.json').read_text()):
  address=module['base']+pe.sections[s['section']-1].VirtualAddress+s['offset'];data=r.read(address,160)
  row={**s,'raw':data.hex()}
  if s['name'].endswith('::settings'):row['values']=struct.unpack_from('<6f',data)
  if s['name'].endswith('::bone_binding'):
   mesh,descriptor=struct.unpack_from('<2Q',data,48);index=struct.unpack_from('<I',data,92)[0]
   anim=r.ptr(mesh+0xa8);active=r.read(anim+0x28,1)[0];assert active<2
   skeleton=r.ptr(r.ptr(anim+0x18+active*8)+0x68)
   lod=r.read(r.ptr(r.ptr(anim+0x178)+0x1c0)+0xec,1)[0];assert lod<8
   mapped=int.from_bytes(r.read(r.ptr(skeleton+0x68+lod*8)+index*2,2),'little')
   matrices=r.ptr(r.ptr(anim+0x90))
   row.update(mesh=hex(mesh),descriptor=hex(descriptor),index=index,lod=lod,mapped=mapped,
      matrix=struct.unpack('<16f',r.read(matrices+mapped*64,64)),mesh_local=struct.unpack('<10f',r.read(mesh+0x80,40)))
  if s['name'].endswith('::bone_follower'):
   row['identity']=struct.unpack_from('<5Q',data);row['reference']=struct.unpack_from('<10f2h',data,40);row['calibrated']=data[84]
   root=row['identity'][1];row['horse_root']=scene(r,root)
  out['symbols'].append(row)
 out['weapons']=capture(r,False)
finally:r.close()
(O/('LIVE-'+str(g[0])+'.json')).write_text(json.dumps(out,indent=2),encoding='utf8')
print(json.dumps(out,indent=2))
