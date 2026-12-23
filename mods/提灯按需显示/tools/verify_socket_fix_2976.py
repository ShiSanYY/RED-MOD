"""Pin native evidence, audit candidate hooks and read the live target bytes."""
from pathlib import Path
import json, hashlib, struct, re, zipfile
import pefile, capstone
from sample_models_2976 import Reader, find_game, EXPECTED, MOD, ROOT

sha = lambda data: hashlib.sha256(data).hexdigest()
pid, base, size, path = find_game()
assert sha(Path(path).read_bytes()) == EXPECTED
pe = pefile.PE(path, fast_load=True)
src = MOD / 'src/game-2976'
text = (src / 'runtime.cpp').read_text('utf-8')
build = json.loads((MOD / 'build/game-2976-1.0.10/BUILD.json').read_text('utf-8'))
assert all(sha((src / n).read_bytes()) == h for n, h in build['source_hashes'].items())
old = json.loads((MOD / 'build/baseline-1.0.9/BUILD.json').read_text('utf-8'))
assert all(sha((MOD / 'build/baseline-1.0.9/src' / n).read_bytes()) == h for n, h in old['source_hashes'].items())
for rva, expected in re.findall(r'code\((0x[0-9a-f]+),"([0-9a-f]+)"\)', text):
    assert pe.get_data(int(rva, 16), len(expected)//2) == bytes.fromhex(expected)
# Independently decode the original native store and caller parameters.
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
store = list(md.disasm(pe.get_data(0xfecf83f, 6), 0xfecf83f))
assert len(store) == 1 and store[0].mnemonic == 'mov' and store[0].op_str == 'dword ptr [rcx + 0x258], eax'
redirect = pe.get_data(0x26d5460, 5)
assert redirect[0] == 0xe9 and 0x26d5465 + struct.unpack('<i', redirect[1:])[0] == 0xfecf810
caller = list(md.disasm(pe.get_data(0x26dad51, 12), 0x26dad51))
assert [(i.mnemonic, i.op_str) for i in caller] == [('lea','rdx, [r14 + 0x30]'), ('mov','rcx, rbx'), ('call','0x26d5460')]
folder = MOD / 'research/update-2976/socket-fix-1.0.10'
folder.mkdir(exist_ok=True)
evidence = []
for rva, length in [(0x26dad07, 0x92), (0x26d5460, 5), (0xfecf810, 0x150)]:
    raw = pe.get_data(rva, length)
    (folder / f'{rva:x}.bin').write_bytes(raw)
    (folder / f'{rva:x}.txt').write_text('\n'.join(f'{i.address:x} {i.mnemonic} {i.op_str}' for i in md.disasm(raw, rva)), encoding='utf-8')
    evidence.append({'rva':hex(rva),'length':length,'sha256':sha(raw)})
audit = json.loads((ROOT / 'research/update-2976/HOOK-OVERLAP.json').read_text('utf-8'))
hooks = audit['resolved_hooks']
assert len(hooks) == 50 and audit['unresolved_count'] == 0
new = {'mod':'提灯按需显示','rva':'0xfecf83f','covered_bytes':6,'audit_bytes':16,'type':'SafetyHook MidHook before native socket store'}
for other in hooks:
    a, b = int(new['rva'],16), int(other['rva'],16)
    assert a + 16 <= b or b + other['audit_bytes'] <= a
r = Reader(pid, base, size)
try:
    live = r.read(base + 0xfecf810, 53)
    assert live == pe.get_data(0xfecf810, 53)
    assert r.read(base + 0x26d5460, 5) == redirect
finally:
    r.close()
active = json.loads((MOD / f'research/update-2976/FLASH-ACTIVE-MODULES-{pid}.json').read_text('utf-8-sig'))
delivery = {}
for package in (ROOT / '安装包').glob('*.zip'):
    with zipfile.ZipFile(package) as z:
        for n in z.namelist():
            if n.endswith('.asi'):
                delivery[Path(n).name] = sha(z.read(n))
matched = []
for module in active:
    name = module['name']
    if name == 'XunLu.asi':
        matched.append({'name':name,'sha256':module['sha256'],'scope':'historical failed route module; known map slots only, not exhaustive third-party hook audit'})
    elif name == 'TiDengYinCang.asi' and module['sha256'] == old['asi_sha256']:
        matched.append({'name':name,'sha256':module['sha256'],'matches_saved_1_0_9_baseline':True})
    else:
        assert delivery[name] == module['sha256'], name
        matched.append({'name':name,'sha256':module['sha256'],'matches_delivery':True})
report = {'version':'1.0.10','game_build':2976,'game_sha256':EXPECTED,'pid':pid,
          'asi_sha256':build['asi_sha256'],'native_evidence':evidence,
          'native_store_decoded':store[0].op_str,'new_site_live_original_bytes':live.hex(),
          'project_hooks_checked':51,'new_hook':new,'overlap':False,
          'load_order':'distinct sites, existing process patch mutex; fixture tested both orders; real new-ASl combination pending',
          'active_modules':matched,'native_fixture':'20000 calls; original store, arguments, flags, return and old-phase failure; both hook orders',
          'thread_policy':'material mutation only on the established frame thread; other threads counted and refused',
          'gameplay_verified':False,'actual_new_hook_execution':False,'game_files_written':False}
(folder / 'VERIFICATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'native_store':'verified','live_target':'original bytes','cross_mod_overlap':False,'gameplay_verified':False}))
