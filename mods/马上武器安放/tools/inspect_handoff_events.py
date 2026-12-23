"""Map two named condition types in an existing EXE copy; never open a process."""
import bisect
import hashlib
import json
import re
import struct
from pathlib import Path
import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')


def main():
    data = SOURCE.read_bytes()
    pe = pefile.PE(data=data, fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
    base = pe.OPTIONAL_HEADER.ImageBase
    ranges = sorted((e.struct.BeginAddress, e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts = [r[0] for r in ranges]
    engine = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    engine.detail = True
    def executable(rva):
        return any(s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize and s.Characteristics & 0x20000000 for s in pe.sections)
    out = {'source': str(SOURCE), 'sha256': hashlib.sha256(data).hexdigest(), 'status': 'Static candidates, not validated game interfaces', 'types': [], 'functions': {}}
    queue, listing = [], []
    for name in ['ClientFrameEventIK', 'ClientFrameEventLimbIK', 'ClientFrameEventGuideTargetIK', 'ClientFrameEventModelAttachmentSocket']:
        needle = ('.?AV' + name + '@pa@@\0').encode()
        hits = [m.start() for m in re.finditer(re.escape(needle), data)]
        if len(hits) != 1:
            raise ValueError(f'Nonunique type name: {name}')
        td_rva = pe.get_rva_from_offset(hits[0] - 16)
        item = {'name': name, 'type_descriptor_rva': hex(td_rva), 'vtables': []}
        for m in re.finditer(re.escape(struct.pack('<I', td_rva)), data):
            off = m.start() - 12
            if off < 0 or off + 24 > len(data):
                continue
            sig, objoff, cd, td, hierarchy, self_rva = struct.unpack_from('<6I', data, off)
            if sig != 1 or self_rva != pe.get_rva_from_offset(off):
                continue
            for ref in re.finditer(re.escape(struct.pack('<Q', base + self_rva)), data):
                vt = pe.get_rva_from_offset(ref.start() + 8)
                methods = []
                for slot in range(24):
                    raw = pe.get_data(vt + slot * 8, 8)
                    if len(raw) != 8:
                        break
                    dest = struct.unpack('<Q', raw)[0] - base
                    if not executable(dest):
                        break
                    methods.append({'slot': slot, 'rva': hex(dest)})
                    queue.append((dest, 0))
                if methods:
                    item['vtables'].append({'rva': hex(vt), 'object_offset': objoff, 'methods': methods})
        out['types'].append(item)
    seen = set()
    while queue and len(seen) < 120:
        rva, depth = queue.pop(0)
        if rva in seen:
            continue
        seen.add(rva)
        idx = bisect.bisect_right(starts, rva) - 1
        bound = ranges[idx] if idx >= 0 and ranges[idx][0] <= rva < ranges[idx][1] else None
        end = min(bound[1], rva + 4096) if bound else rva + 96
        info = {'depth': depth, 'calls': [], 'strings': [], 'truncated': bool(bound and bound[1] > end)}
        listing.append(f'\nFUNCTION {rva:#x} depth={depth}')
        for ins in engine.disasm(pe.get_data(rva, end-rva), base+rva):
            listing.append(f'{ins.address-base:08x} {ins.mnemonic} {ins.op_str}')
            if ins.mnemonic in ('call', 'jmp') and ins.operands[0].type == capstone.CS_OP_IMM:
                dest = ins.operands[0].imm - base
                if executable(dest) and (ins.mnemonic == 'call' or not bound or not bound[0] <= dest < bound[1]):
                    info['calls'].append(hex(dest))
                    if depth < 1:
                        queue.append((dest, depth+1))
            for operand in ins.operands:
                if operand.type == capstone.CS_OP_MEM and operand.mem.base == capstone.x86_const.X86_REG_RIP:
                    target = ins.address + ins.size + operand.mem.disp - base
                    if 0 <= target < pe.OPTIONAL_HEADER.SizeOfImage:
                        raw = pe.get_data(target, 180).split(b'\0', 1)[0]
                        if len(raw) >= 5 and all(32 <= c < 127 for c in raw):
                            info['strings'].append(raw.decode())
            if not bound and ins.mnemonic in ('ret', 'jmp'):
                break
        out['functions'][hex(rva)] = info
    out['limit_reached'] = bool(queue)
    (ROOT / 'research/placement-0.2.2/frame_event_methods.json').write_text(json.dumps(out, indent=2), encoding='utf-8')
    (ROOT / 'research/placement-0.2.2/frame_event_disassembly.txt').write_text('\n'.join(listing), encoding='utf-8')
    print(json.dumps({'types': out['types'], 'functions': len(seen), 'limit_reached': bool(queue)}, indent=2))


if __name__ == '__main__':
    main()
