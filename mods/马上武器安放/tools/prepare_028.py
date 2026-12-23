from pathlib import Path
import pefile,json,hashlib,shutil
M=Path(__file__).resolve().parents[1];O=M/'build/0.2.8'
assert not (O/'SEALED.json').exists()
for name in ('src/runtime.cpp','tools/build.py','tools/replay_live.py'):
 p=M/name;p.write_text(p.read_text('utf8').replace('0.2.7','0.2.8'),encoding='utf8')
p=M/'src/runtime.cpp';s=p.read_text('utf8')
pe=pefile.PE('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe',fast_load=True)
# Protect all native easing code and table facts used by this build.
checks=''.join('\n       ||!code(0x%x,"%s")'%(rva,pe.get_data(rva,n).hex()) for rva,n in
 [(0x1297d02,80),(0x12980fc,7),(0x1298140,4),(0x1298198,4)])
# code() has a bounded 64-byte buffer. Split the 80-byte cubic branch.
checks=''.join('\n       ||!code(0x%x,"%s")'%(rva,pe.get_data(rva,n).hex()) for rva,n in
 [(0x1297d02,40),(0x1297d2a,40),(0x12980fc,7),(0x1298140,4),(0x1298198,4)])
if 'code(0x1297d02' not in s:s=s.replace('||!code(0x2c5e9d0',checks+'\n       ||!code(0x2c5e9d0')
s=s.replace('if(phases!=INVALID_HANDLE_VALUE)FlushFileBuffers(phases);log(',
 'if(phases!=INVALID_HANDLE_VALUE)FlushFileBuffers(phases);if(transitions!=INVALID_HANDLE_VALUE)FlushFileBuffers(transitions);log(')
p.write_text(s,encoding='utf8')
O.mkdir(exist_ok=True);shutil.copytree(M/'build/0.2.7/Resources',O/'Resources',dirs_exist_ok=True)
p=O/'Resources/manifest.json';manifest=json.loads(p.read_text('utf8'));manifest['version']='0.2.8'
p.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for row in manifest['files']:assert sha(O/'Resources/files'/row['path'])==row['sha256']
(M/'research/fade-failure-0.2.8/RESOURCE-PATCH.json').write_text(json.dumps({'files':manifest['files'],'all_four_resources_identical_to_0_2_6':True,'runtime_curve_change':'native cubic in/out, exact two transitions only','gameplay_verified':False},indent=2),encoding='utf8')
print('Prepared unsealed 0.2.8; prior build remains sealed')
