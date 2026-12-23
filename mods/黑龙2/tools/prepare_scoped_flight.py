from pathlib import Path
import shutil,json,hashlib,sys
M=Path(__file__).resolve().parents[1];S=M/'src/scoped-flight-0.3.6';D=M/'research/scoped-flight-0.3.6';B=M/'build/scoped-flight-0.3.6-2976';D.mkdir(exist_ok=True);B.mkdir(exist_ok=True)
if not S.exists():shutil.copytree(M/'src/star-only-0.3.5',S)
# Snapshot all native function bodies, and derive original guards from the saved independent native extraction.
rows=[]
for name,rva in [('region',0x1778be0),('summon',0x9dd7c0),('town',0x2267c70),('takeoff',0x21c0990)]:
 p=M/f'research/native-2976/code/{rva:x}.bin';b=p.read_bytes();shutil.copyfile(p,D/p.name);shutil.copyfile(p.with_suffix('.txt'),D/p.with_suffix('.txt').name);rows.append({'name':name,'rva':rva,'size':len(b),'sha256':hashlib.sha256(b).hexdigest(),'guard':b[:35].hex()})
(S/'game/scoped_native.h').write_text('#pragma once\nstruct ScopedNative { const char*name;unsigned rva;unsigned char bytes[35];};\ninline constexpr ScopedNative scopedNative[]={'+','.join('{"'+r['name']+'",'+str(r['rva'])+',{'+','.join(str(x) for x in bytes.fromhex(r['guard']))+'}}' for r in rows)+'};\n','utf8')
(D/'NATIVE-CONTRACT.json').write_text(json.dumps({'native_functions':rows,'scope_basis':['summon: r8 character row index through 389570; rdx requester actor','region: rcx+8 then +8 actor via 1778a30; current controlled actor via actor+a0/user+d0 via 17ee020','town: rdx+828 actor via 2267c70','takeoff: rcx+8 actor via 21c09cc; request first qword action hash'],'candidate_not_game_verified':True},indent=2),'utf8')
# Existing native RTTI evidence derives actor vtables directly from current executable.
sys.path.insert(0,str(M/'tools/dependencies'))
import pefile,struct,re
raw=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes();assert hashlib.sha256(raw).hexdigest()=='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7';pe=pefile.PE(data=raw,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
vts={}
for name in ['ClientNormalInGameActor','ServerNormalInGameActor','ClientChildOnlyInGameActor','ServerChildOnlyInGameActor','ClientUserActor','ServerUserActor']:
 hits=list(re.finditer(re.escape(b'.?AV'+name.encode()+b'@pa@@\0'),raw));assert len(hits)==1;td=pe.get_rva_from_offset(hits[0].start())-16;found=[]
 for hit in re.finditer(re.escape(struct.pack('<I',td)),raw):
  off=hit.start()-12
  if off<0 or raw[off:off+4]!=b'\x01\0\0\0':continue
  r=pe.get_rva_from_offset(off)
  if struct.unpack_from('<I',raw,off+20)[0]!=r:continue
  for match in re.finditer(re.escape(struct.pack('<Q',base+r)),raw):found.append(pe.get_rva_from_offset(match.start())+8)
 assert found;vts[name]=found
(S/'game/scoped_types.h').write_text('#pragma once\ninline constexpr unsigned scopedActorVtables[]={'+','.join(str(x) for k,vs in vts.items() if 'InGameActor' in k for x in vs)+'};\ninline constexpr unsigned scopedUserVtables[]={'+','.join(str(x) for k,vs in vts.items() if 'UserActor' in k for x in vs)+'};\n','utf8');(D/'RTTI.json').write_text(json.dumps(vts,indent=2),'utf8')
print(json.dumps(vts))
