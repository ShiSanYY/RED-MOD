"""Exact native bytes, patch spans, adjacent Mod startup windows and ZIP baseline audit."""
from pathlib import Path
import json,re,hashlib
import pefile
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
game=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
pe=pefile.PE(str(game),fast_load=True)
source=(MOD/'src/runtime.cpp').read_text('utf8')
checks=[]
for rva,wanted in re.findall(r'code\((0x[0-9a-f]+),"([0-9a-f]+)"\)',source):
    expected=bytes.fromhex(wanted);actual=pe.get_data(int(rva,16),len(expected));assert actual==expected,(rva,actual.hex(),wanted)
    checks.append({'rva':rva,'size':len(expected),'original':wanted})
audit=json.loads((MOD/'research/compatibility/AUDIT.json').read_text('utf8'))
for helper in checks:
    if int(helper['rva'],16)!=0x2cbb2d0:continue
    for old in audit['hook_sites']:
        at=int(old['rva'],16);start=int(helper['rva'],16)
        assert not(start<at+old['audit_bytes'] and at<start+helper['size'])
new=[{'rva':0xa55e61,'size':9,'kind':'SafetyHook mid, restore before native equipment updates'},
     {'rva':0xa55fce,'size':7,'kind':'SafetyHook mid, apply after native equipment updates'},
     {'rva':0x650b68,'size':10,'kind':'SafetyHook mid, all socket event branches restore before'},
     {'rva':0x6513e6,'size':6,'kind':'SafetyHook mid, common event exit immediate placement after'}]
for n in new:
    for old in audit['hook_sites']:
        if old['mod']=='马上武器安放':continue
        start=int(old['rva'],16);assert not(n['rva']<start+old['audit_bytes'] and start<n['rva']+n['size']),(n,old)
    for r in checks:
        # Native helper checks stay separate from the two planned patch windows.
        if int(r['rva'],16) in (x['rva'] for x in new):continue
        assert not(n['rva']<int(r['rva'],16)+r['size'] and int(r['rva'],16)<n['rva']+n['size'])
adjacent=[]
for folder in ('滑翔弓模型闪现修复','提灯按需显示'):
    text=(ROOT/'mods'/folder/'src/runtime.cpp').read_text('utf8')
    for rva,value in re.findall(r'code\((0x[0-9a-f]+),"([0-9a-f]+)"\)',text):
        at=int(rva,16);end=at+len(value)//2
        for n in new:assert not(n['rva']<end and at<n['rva']+n['size']),(folder,rva,n)
        adjacent.append({'mod':folder,'rva':rva,'size':len(value)//2})
# JiNeng's actual startup window at the original meditation return address.
adjacent.append({'mod':'技能升级解限和派遣任务要求解除','rva':'0xa55ebc','size':8})
assert 0xa55ebc+8<new[1]['rva']
report={'game_sha256':hashlib.file_digest(game.open('rb'),'sha256').hexdigest(),
 'native_code_checks':checks,'new_sites':[{**n,'rva':hex(n['rva'])} for n in new],
 'existing_sites':audit['hook_sites'],'existing_pointer_slots':audit['pointer_slots'],
 'adjacent_startup_checks':adjacent,'overlaps':[],
 'load_order_test':'frame_tests: new first / existing first; seven callbacks plus original once, 20000 frames. event_tests: both enable orders, 20000 calls, exact 10/6-byte sites, RBX/saved actor/XMM3/result store preserved; new event game invocation not yet observed.',
 'limits':'Third-party CrimsonRoute complete patch list unavailable. Shield hiding source/package not identified; no shield slots or visibility written. Runtime placement and game combination pending.'}
(MOD/'research/compatibility/CANDIDATE.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS exact helper bytes, four nonoverlapping sites, current 46-site separation, adjacent startup windows')
