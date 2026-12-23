"""Offline native gates and inherited route checks for the 2976 XunLu trial."""

from pathlib import Path
import hashlib
import json
import struct

import pefile

from emulate_gates import Fixture
from probe_route_machine import RouteFixture
from validate_xunlu import slice_run
from unicorn.x86_const import UC_X86_REG_R13, UC_X86_REG_RBX, UC_X86_REG_RDI, UC_X86_REG_RSI, UC_X86_REG_RSP, UC_X86_REG_RCX, UC_X86_REG_RDX, UC_X86_REG_R8


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1]
OUT = ROOT / 'research/update-2976'
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
CANDIDATE = ROOT / 'build/game-2976/XunLu.asi'
BASELINE = ROOT / 'build/reuse-0.1.1/XunLu.asi'
SHA = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'


def main():
    trial = json.loads((ROOT / 'build/game-2976/TRIAL.json').read_text('utf-8'))
    assert hashlib.sha256(GAME.read_bytes()).hexdigest() == SHA
    candidate = CANDIDATE.read_bytes()
    baseline = BASELINE.read_bytes()
    assert hashlib.sha256(candidate).hexdigest() == trial['candidate_sha256']
    reconstructed = bytearray(candidate)
    for patch in trial['patches']:
        at = patch['offset']
        if 'old_bytes' in patch:
            old = bytes.fromhex(patch['old_bytes'])
            new = bytes.fromhex(patch['new_bytes'])
            assert baseline[at:at + len(old)] == old and candidate[at:at + len(new)] == new
            reconstructed[at:at + len(old)] = old
        else:
            assert struct.unpack_from('<I', baseline, at)[0] == int(patch['old'], 16)
            assert struct.unpack_from('<I', candidate, at)[0] == int(patch['new'], 16)
            struct.pack_into('<I', reconstructed, at, int(patch['old'], 16))
    pe = pefile.PE(data=candidate)
    original = pefile.PE(data=baseline)
    checksum_offset = pe.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum')
    reconstructed[checksum_offset:checksum_offset + 4] = baseline[checksum_offset:checksum_offset + 4]
    assert reconstructed == baseline and pe.verify_checksum()
    assert [(s.Name, s.VirtualAddress, s.SizeOfRawData) for s in pe.sections] == [
        (s.Name, s.VirtualAddress, s.SizeOfRawData) for s in original.sections]
    checks = []

    def check(name, result, details=None):
        checks.append({'name': name, 'pass': bool(result), 'details': details})
        print(name, bool(result), flush=True)
        if not result:
            raise AssertionError(name)

    check('exact reversible patch and PE checksum', True)
    check('INI and embedded version comments updated equally',
          (ROOT / 'build/game-2976/XunLu.ini').read_bytes().count(b'XunLu 0.1.2') == 1
          and candidate.count(b'XunLu 0.1.2') == 1)
    game = pefile.PE(str(GAME), fast_load=True)
    check('current PE identity', game.FILE_HEADER.TimeDateStamp == 0x6ab28f00
          and game.OPTIONAL_HEADER.SizeOfImage == 0x173ab000)
    for delta, target in [(0x4f, 0x9b33d0), (0x7d, 0x8b4570),
                          (0xbf, 0x4f8220), (0x12a, 0x9b2300)]:
        rva = 0xb3beb0 + delta
        ins = game.get_data(rva, 5)
        check('current menu call ' + hex(delta), ins[0] == 0xe8
              and rva + 5 + struct.unpack('<i', ins[1:])[0] == target)
    lead = json.loads((OUT / 'MAP-LEADS.json').read_text('utf-8'))['rows']
    live = json.loads((OUT / 'LIVE-SLOTS.json').read_text('utf-8'))['rows']
    check('map callbacks independently identified', [x['callback_candidates'] for x in lead]
          == [['0xda8f60'], ['0xe13cf0']]
          and [x['pointer_slot_candidates'] for x in lead]
          == [['0x5670068'], ['0x5674f18']])
    check('live map slots retain original targets', all(x['original'] and x['stable'] for x in live))
    hooks = json.loads((PROJECT / 'research/update-2976/HOOK-OVERLAP.json').read_text('utf-8'))['resolved_hooks']
    slots = [(0x5670068, 0x5670070), (0x5674f18, 0x5674f20)]
    check('map slot hook ranges do not overlap active self-made Mod hooks',
          all(not (start < int(h['rva'], 16) + h['covered_bytes']
                   and int(h['rva'], 16) < end) for start, end in slots for h in hooks))

    fixture = Fixture(game=GAME, mod=CANDIDATE)
    for rva, value in {0x6243f0: 0, 0x6243f4: 1, 0x6243f8: 0,
                       0x6243fc: 0, 0x624400: 1, 0x624404: 1}.items():
        fixture.write32(rva, value)
    base = fixture.gb
    for name, rva, args, result in [
        ('world map native gate', 0x8d910, [fixture.ctx, base + 0xda8f60], 5),
        ('minimap native gate', 0x41770, [fixture.ctx, base + 0xe13cf0], 1),
        ('main menu native gate', 0x41fe0, [base, fixture.g.OPTIONAL_HEADER.SizeOfImage,
                                             base + 0xb3beb0], 1),
    ]:
        value = fixture.invoke(rva, *args)
        check(name, value.get('returned') and value.get('value') == result, value)
    for name, address, bad in [
        ('wrong game timestamp', base + fixture.g.DOS_HEADER.e_lfanew + 8, b'\0' * 4),
        ('wrong image size', fixture.ctx + 16, struct.pack('<Q', 0x12345000)),
        ('changed world map callback', base + 0xda8f60, b'\xcc'),
    ]:
        prior = bytes(fixture.u.mem_read(address, len(bad)))
        assert prior != bad
        fixture.u.mem_write(address, bad)
        result = fixture.invoke(0x8d910, fixture.ctx, base + 0xda8f60)
        fixture.u.mem_write(address, prior)
        check('reject ' + name, result.get('returned') and result.get('value') == 0, result)
    for name, rva, target in [('minimap', 0x41770, 0xe13cf0),
                              ('menu', 0x41fe0, 0xb3beb0)]:
        address = base + target
        prior = bytes(fixture.u.mem_read(address, 1))
        fixture.u.mem_write(address, b'\xcc')
        args = [fixture.ctx, address] if name == 'minimap' else [base, fixture.g.OPTIONAL_HEADER.SizeOfImage, address]
        result = fixture.invoke(rva, *args)
        fixture.u.mem_write(address, prior)
        check('reject changed ' + name + ' entry', result.get('returned') and result.get('value') == 0, result)
    for rva in (0x54520, 0x6a40, 0x134230, 0x1344b0, 0x16320,
                0x13e690, 0x14fbf0, 0x157d50, 0x6c00, 0x2bd768):
        result = fixture.invoke(rva, 0xdeadbeef, 0xdeadbeef, 0xdeadbeef, 0xdeadbeef)
        check('removed feature remains disabled ' + hex(rva), result.get('returned') and result.get('value') == 0)

    installations = []
    logs = []

    def install():
        address = fixture.u.reg_read(UC_X86_REG_RCX)
        expected = fixture.u.reg_read(UC_X86_REG_RDX)
        replacement = fixture.u.reg_read(UC_X86_REG_R8)
        assert struct.unpack('<Q', fixture.u.mem_read(address, 8))[0] == expected
        fixture.u.mem_write(address, struct.pack('<Q', replacement))
        installations.append((address, expected, replacement))
        fixture.ret(1)

    def logger():
        address = fixture.u.reg_read(UC_X86_REG_RDX)
        logs.append(bytes(fixture.u.mem_read(address, 100)).split(b'\0')[0].decode('ascii'))
        fixture.ret(0)

    fixture.stub(0x7150, install)
    fixture.stub(0x329bf0, logger)
    for name, start, stop, slot, target, callback, flag, regs in [
        ('world', 0x1bfac5, 0x1bdccc, 0x5670068, 0xda8f60, 0x151d50, 0x62443f,
         {UC_X86_REG_R13: base + 0xda8f60, UC_X86_REG_RBX: base + 0x5670068}),
        ('minimap', 0x1bfd18, 0x1bfa90, 0x5674f18, 0xe13cf0, 0x152780, 0x62443e,
         {UC_X86_REG_RDI: base + 0xe13cf0, UC_X86_REG_RSI: base + 0x5674f18}),
    ]:
        for occupied in (False, True):
            installations.clear()
            logs.clear()
            actual = base + target + (16 if occupied else 0)
            slice_run(fixture, start, [stop], regs | {UC_X86_REG_RSP: fixture.stack + 0x1fe000},
                      {base + slot: struct.pack('<Q', actual)})
            enabled = bytes(fixture.u.mem_read(fixture.base + flag, 1))[0]
            if occupied:
                check(name + ' rejects occupied slot with diagnostic',
                      not installations and enabled == 0 and any('unknown_refused' in x for x in logs), logs[:])
            else:
                check(name + ' installs once with original callback',
                      installations == [(base + slot, base + target, fixture.base + callback)] and enabled == 1)
            fixture.u.mem_write(base + slot, struct.pack('<Q', base + target))

    import ctypes as c
    kernel = c.WinDLL('kernel32', use_last_error=True)
    nt = c.WinDLL('ntdll')
    kernel.LoadLibraryExW.argtypes = [c.c_wchar_p, c.c_void_p, c.c_ulong]
    kernel.LoadLibraryExW.restype = c.c_void_p
    kernel.FreeLibrary.argtypes = [c.c_void_p]
    kernel.FreeLibrary.restype = c.c_int
    nt.RtlLookupFunctionEntry.argtypes = [c.c_ulonglong, c.POINTER(c.c_ulonglong), c.c_void_p]
    nt.RtlLookupFunctionEntry.restype = c.c_void_p
    module = kernel.LoadLibraryExW(str(CANDIDATE), None, 1)
    check('Windows PE maps without running DllMain', bool(module), c.get_last_error() if not module else None)
    try:
        exports = json.loads((ROOT / 'build/reuse-0.1.1/patch-manifest.json').read_text('utf-8'))['exports']
        for name in ('xunlu_route', 'xunlu_world', 'xunlu_mini'):
            image_base = c.c_ulonglong()
            entry = nt.RtlLookupFunctionEntry(module + exports[name], c.byref(image_base), None)
            values = struct.unpack('<III', c.string_at(entry, 12)) if entry else ()
            check('Windows unwind lookup ' + name,
                  bool(entry) and image_base.value == module and values[0] == exports[name], values)
    finally:
        kernel.FreeLibrary(module)

    route = RouteFixture(merged=True, game=GAME, mod=CANDIDATE)
    road = route.route((25, 200, 50), (300, 0, 0), extension=True)
    check('native route fallback still finds road suffix', road['run'].get('returned')
          and road['points'] and road['points'][0] == (25., 0., 0.) and not road['invalid'])
    drawn = route.draw('world', (25, 200, 50))
    check('world map preserves solid road plus thin dashed connector', drawn['run'].get('returned')
          and len(drawn['calls']) == 2 and drawn['calls'][0]['style'] == 0
          and drawn['calls'][1]['style'] == 2 and drawn['calls'][1]['width'] == 1.25)
    report = {'game_sha256': SHA, 'asi_sha256': trial['candidate_sha256'],
              'checks': checks, 'offline_passed': True, 'actual_load': False,
              'gameplay_accepted': False, 'status': 'isolated candidate; native loader and visuals pending'}
    (OUT / 'VALIDATION.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('PASS', len(checks), 'offline checks')


if __name__ == '__main__':
    main()
