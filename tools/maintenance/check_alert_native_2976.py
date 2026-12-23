"""Verify the alert evaluator's only observed native flow difference."""

from pathlib import Path
import json

import pefile


ROOT = Path(__file__).resolve().parents[2]


def main():
    old = pefile.PE(str(ROOT / 'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'), fast_load=True)
    new = pefile.PE('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe', fast_load=True)
    flow = json.loads((ROOT / 'research/update-2976/HOOK-FLOW.json').read_text('utf-8'))['hooks']
    row = next(x for x in flow if x['mod'] == '取消收武器警惕状态' and x['rva_2949'] == '0x242d320')
    assert row['rva_2976'] == '0x242d370'
    assert row['flow_2976']['instructions'] == 221 and len(row['flow_2976']['differences']) == 1
    difference = row['flow_2976']['differences'][0]
    assert difference['old'] == '0x242d578' and difference['new'] == '0x242d5d8'
    assert difference['old_instruction'] == 'movzx eax, byte ptr [rdx + rax + 0x242d688]'
    assert difference['new_instruction'] == 'movzx eax, byte ptr [rdx + rax + 0x242d6e8]'
    assert old.get_data(0x242d688, 256) == new.get_data(0x242d6e8, 256)
    entry = new.get_data(0x242d370, 30)
    expected = bytes.fromhex('48895c240844884c24204c8944241855565741544155415641574883ec50')
    assert entry == expected
    out = ROOT / 'mods/取消收武器警惕状态/research/update-2976/NATIVE-SWITCH.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'game_sha256': '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7',
                               'hook_rva': '0x242d370', 'entry_30_bytes': entry.hex(),
                               'native_instructions_compared': 221,
                               'only_difference': difference,
                               'referenced_table_256_bytes_identical': True,
                               'gameplay_verified': False}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('PASS: entry and relocated switch table')


if __name__ == '__main__':
    main()
