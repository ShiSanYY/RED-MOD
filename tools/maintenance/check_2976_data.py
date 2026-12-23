"""Check current quest and pet records against the last delivered data rules."""

from pathlib import Path
import copy
import importlib.util
import hashlib
import json
import struct
import zipfile


ROOT = Path(__file__).resolve().parents[2]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    spec = importlib.util.spec_from_file_location('quest_build_2949', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def records(body, header):
    count = struct.unpack_from('<H', header)[0]
    assert len(header) == 2 + count * 8
    rows = [struct.unpack_from('<II', header, 2 + i * 8) for i in range(count)]
    assert len({k for k, _ in rows}) == count
    assert [o for _, o in rows] == sorted({o for _, o in rows})
    return {k: body[o:rows[i + 1][1] if i + 1 < count else len(body)]
            for i, (k, o) in enumerate(rows)}


def main():
    quest = ROOT / 'mods/随机事件'
    qbody = (quest / 'research/update-2976/questinfo.staticinfobody').read_bytes()
    qheader = (quest / 'research/update-2976/questinfo.staticinfoheader').read_bytes()
    build = load(quest / 'tools/build.py')
    source = json.loads((quest / 'research/original/More Citizen Stories - Max 6.json').read_text('utf-8-sig'))
    patch, rows, fixture, count = build.rebase(source, qbody, qheader)
    assert len(rows) == 6 and sum(a != b for a, b in zip(qbody, fixture)) == 6
    rejected = []
    bad = bytearray(qbody)
    bad[rows[0]['current_offset'] + 10] ^= 1
    cases = [('changed record', source, bytes(bad), qheader),
             ('truncated header', source, qbody, qheader[:-1])]
    duplicate = copy.deepcopy(source)
    duplicate['patches'][0]['changes'][1] = duplicate['patches'][0]['changes'][0]
    cases.append(('duplicate target', duplicate, qbody, qheader))
    extra = copy.deepcopy(source)
    changed = bytearray.fromhex(extra['patches'][0]['changes'][0]['patched'])
    changed[-1] ^= 1
    extra['patches'][0]['changes'][0]['patched'] = changed.hex()
    cases.append(('extra byte', extra, qbody, qheader))
    for label, candidate, body, header in cases:
        try:
            build.rebase(candidate, body, header)
        except (AssertionError, ValueError, struct.error):
            rejected.append(label)
        else:
            raise AssertionError(f'Failed to reject {label}')
    conflicts = []
    for package in (ROOT / '安装包').glob('*.zip'):
        if package.name.startswith('随机事件-'):
            continue
        with zipfile.ZipFile(package) as z:
            assert z.testzip() is None
            hits = [name for name in z.namelist() if 'questinfo' in name.lower()
                    or (name.endswith(('.json', '.xml')) and b'questinfo' in z.read(name).lower())]
            if hits:
                conflicts.append({'package': str(package.relative_to(ROOT)), 'entries': hits})
    assert not conflicts
    qresult = {'record_count': count, 'baseline_sha256': sha(qbody),
               'header_sha256': sha(qheader), 'records': rows,
               'exact_2949_record_match': True, 'changed_byte_count': 6,
               'negative_checks': rejected, 'package_conflicts': conflicts}
    (quest / 'research/update-2976/CHECK.json').write_text(json.dumps(qresult, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    patch.update(name='随机事件', version='1.0.1', author=source.get('author', 'Unknown'),
                 maintainer='RED MOD project',
                 description='六个地区居民故事并行上限各由2提升至6；保留任务前置条件。2976原表完整记录验证通过；DMM挂载及游戏效果待验收。',
                 game_exe_version='1.0.0.2976', baseline_sha256=sha(qbody))
    qpayload = quest / 'build/game-2976/payload'
    qpayload.mkdir(parents=True, exist_ok=True)
    (qpayload / 'SuiJiShiJian.json').write_text(json.dumps(patch, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (qpayload / '使用说明.txt').write_text(
        '随机事件 1.0.1 / 游戏EXE 1.0.0.2976\n六个地区居民故事并行上限各由2提升至6；不含任务重置或其他类型。\n'
        '原件作者字段：Encounter investigation；真实作者与许可未知，保留原件署名。\n'
        '安装：退出游戏后在DMM停用旧版，导入本ZIP并启用JSON，重新挂载后启动。\n'
        '撤销：DMM停用本JSON、重新挂载并重启；已保存的任务状态不保证回退。\n'
        '2976原表离线验证通过；挂载和游戏效果待验收。\n', encoding='utf-8-sig')
    qrecord = {'name': '随机事件', 'version': '1.0.1', 'build': '2976',
               'kind': 'guarded-byte-json', 'status': 'local checks passed; gameplay pending',
               'game_files_written': False, 'game_sha256': '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7',
               'original_sha256': sha((quest / 'research/original/More Citizen Stories - Max 6.json').read_bytes()),
               'baseline_sha256': sha(qbody), 'header_sha256': sha(qheader),
               'patched_sha256': sha(fixture), 'record_count': count,
               'changed_record_count': 6, 'changed_byte_count': 6, 'records': rows,
               'negative_checks': rejected, 'package_conflicts': conflicts,
               'entries': {p.name: sha(p.read_bytes()) for p in qpayload.iterdir() if p.is_file()}}
    for path in (quest / 'build/game-2976/BUILD.json', quest / 'research/update-2976/VALIDATION.json'):
        path.write_text(json.dumps(qrecord, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    pet = ROOT / 'mods/取消宠物自动拾取'
    pbody = (pet / 'research/update-2976/conditioninfo.staticinfobody').read_bytes()
    pheader = (pet / 'research/update-2976/conditioninfo.staticinfoheader').read_bytes()
    current = records(pbody, pheader)
    old_body = (pet / 'research/update-2949/assets/0008/gamedata/binarystaticinfo__/bin/conditioninfo.staticinfobody').read_bytes()
    old_header = (pet / 'research/update-2949/assets/0008/gamedata/binarystaticinfo__/bin/conditioninfo.staticinfoheader').read_bytes()
    old = records(old_body, old_header)
    changed = [k for k in current.keys() & old.keys() if current[k] != old[k]]
    assert 1000069 in current and 1010770 in current
    assert not changed and current.keys() == old.keys()
    rule = json.loads((pet / 'research/original/Disable_Pet_Loot_Collection.json').read_text('utf-8-sig'))
    assert rule['format'] == 3 and rule['allow_partial_apply'] is False
    assert rule['targets'][0]['file'] == 'conditioninfo.pabgb'
    assert len(rule['targets'][0]['intents']) == 2
    assert {i['field'] for i in rule['targets'][0]['intents']} == {'game_condition', 'original_string'}
    target = current[1000069]
    key, length = struct.unpack_from('<II', target)
    assert key == 1000069 and target[8:8 + length] == b'InteractionTarget_PetLooting'
    donor = current[1010770]
    donor_length = struct.unpack_from('<I', donor, 4)[0]
    assert donor[8:8 + donor_length] == b'!CheckNone(), parserType:0'
    assert donor[8 + donor_length:] == bytes.fromhex('00020302000100000c000000') + b'!CheckNone()\0'
    presult = {'record_count': len(current), 'old_record_count': len(old),
               'baseline_sha256': sha(pbody), 'header_sha256': sha(pheader),
               'target_1000069_sha256': sha(current[1000069]),
               'target_unchanged': current[1000069] == old[1000069],
               'native_false_donor_unchanged': current[1010770] == old[1010770],
               'other_record_changes': len([k for k in changed if k not in (1000069, 1010770)]),
               'added_keys': len(current.keys() - old.keys()), 'removed_keys': len(old.keys() - current.keys())}
    (pet / 'research/update-2976/CHECK.json').write_text(json.dumps(presult, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    rule['modinfo'].update(version='1.1.2', game_version='EXE 1.0.0.2976',
                           game_exe_version='1.0.0.2976',
                           baseline_sha256=sha(pbody),
                           status='2976 local validation passed; gameplay verification pending',
                           description='关闭宠物自动拾取，保留手动拾取。基于 Quackers24 原作，由本项目维护2976适配；游戏效果待验收。')
    assert rule['modinfo']['author'] == 'Quackers24'
    ppayload = pet / 'build/game-2976/payload'
    ppayload.mkdir(parents=True, exist_ok=True)
    (ppayload / 'QuXiaoChongWuZiDongShiQu.json').write_text(json.dumps(rule, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (ppayload / '使用说明.txt').write_text(
        '取消宠物自动拾取 1.1.2 / 游戏EXE 1.0.0.2976\n原作者：Quackers24；本项目负责适配维护。\n'
        '安装：退出游戏，在DMM停用旧版；导入本ZIP并启用JSON，重新挂载后启动。\n'
        '撤销：DMM停用本规则、重新挂载并重启。\n'
        '2976原表、目标编号和原生条件已离线验证；游戏拾取效果待验收。\n', encoding='utf-8-sig')
    precord = {'name': '取消宠物自动拾取', 'version': '1.1.2', 'build': '2976',
               'kind': 'semantic-json', 'status': 'local checks passed; gameplay pending',
               'game_files_written': False, 'game_sha256': '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7',
               'original_author': 'Quackers24',
               'original_sha256': sha((pet / 'research/original/Disable_Pet_Loot_Collection.json').read_bytes()),
               'baseline_sha256': sha(pbody), 'target_record_sha256': sha(target),
               'native_false_record': 1010770, 'record_count': len(current),
               'changed_record_count': 1,
               'entries': {p.name: sha(p.read_bytes()) for p in ppayload.iterdir() if p.is_file()}}
    for path in (pet / 'build/game-2976/BUILD.json', pet / 'research/update-2976/VALIDATION.json'):
        path.write_text(json.dumps(precord, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'quest_records': count, 'quest_negative_checks': rejected,
                      'pet_records': len(current), 'pet_target_unchanged': presult['target_unchanged']},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
