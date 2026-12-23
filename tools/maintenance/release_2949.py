"""Release frozen 2949 baselines; project outputs only, never deploy."""
from audit_2949 import *
from prepare_2949 import VERSIONS
from finalize_builds_2949 import STEMS
import semantics_2949,guards_2949

TITLES={'滑翔弓模型闪现修复':'滑翔弓模型修复','冥想功能':'冥想','取消收武器警惕状态':'取消收武器警戒','提灯按需显示':'提灯按需隐藏','无限生存与风雨项链零冷却':'无限生存','技能升级解限和派遣任务要求解除':'全技能满级与派遣解限'}
MODS=list(STEMS)+['取消宠物自动拾取']
TEST='劲法颜色调整'

def read(p):return json.loads(p.read_text('utf-8-sig'))
def entries_at(base):return {p.relative_to(base).as_posix():p.read_bytes() for p in base.rglob('*') if p.is_file()}
def check_sources(m):
    rec=read(m/'build/game-2949/BUILD.json')
    if m.name in STEMS:
        assert rec['version']==VERSIONS[m.name][1] and rec['game_sha256']==NEW_HASH
        assert {n:sha(b) for n,b in entries_at(m/'src/game-2949').items()}=={Path(n).as_posix():h for n,h in rec['source_hashes'].items()}
        assert sha((m/'build/game-2949'/(STEMS[m.name]+'.asi')).read_bytes())==rec['asi_sha256']
    return rec

def resource_gate():
    reports=[]
    for mod in MODS:
        m=ROOT/'mods'/mod;assets=read(m/'research/update-2949/RESOURCES.json')['assets']
        for a in assets:
            assert not a.get('missing'),a
            new=m/'research/update-2949/assets'/a['path'];old=ROOT/a['prior']
            assert sha(new.read_bytes())==a['sha256'] and sha(old.read_bytes())==a['prior_sha256']
            assert (a['sha256']==a['prior_sha256'])==a['same']
        by_path={a['path'].split('/',1)[1]:a for a in assets}
        baseline=entries_at(m/'build/before-update-2949/payload')
        replaced=[];private=[]
        for n in baseline:
            if not n.startswith('Resources/files/'):continue
            path=n.removeprefix('Resources/files/')
            if path in by_path:
                assert by_path[path]['same'],(mod,'rebase required',path)
                replaced.append(path)
            else:private.append(path)
        if mod in ('马上武器安放','比吉奥内模型替换','猫猫','技能升级解限和派遣任务要求解除','无限生存与风雨项链零冷却','取消宠物自动拾取'):
            assert all(a['same'] for a in assets)
        if mod==TEST:
            # Three changed enhanced donors are not part of this accepted payload.
            for a in assets:
                if not a['same'] and a['path'].endswith('.pae'):
                    name=Path(a['path']).stem.encode()
                    # Registration XML includes untouched native rows too; those
                    # names do not mean this mod replaces their native effects.
                    assert all(name not in data for n,data in baseline.items() if n.startswith('Resources/files/') and n.endswith(('.pae','.paseq')))
                    assert all(name not in data for data in entries_at(m/'src/game-2949').values())
        reports.append({'mod':mod,'native_assets_verified':len(assets),'native_assets_unchanged':sum(a['same'] for a in assets),'overridden_native_paths_unchanged':replaced,'preserved_custom_payload_paths':private})
    save(OUT/'RESOURCE-REUSE.json',reports)

def prepare():
    assert sha(NEW.read_bytes())==NEW_HASH
    semantics_2949.main();guards_2949.main();resource_gate()
    for mod in MODS:
        m=ROOT/'mods'/mod;out=m/'build/game-2949';rec=check_sources(m)
        title=TITLES.get(mod,mod);version=rec['version']
        baseline=read(m/'research/update-2949/BASELINE.json');old=entries_at(m/'build/before-update-2949/payload')
        assert {n:sha(b) for n,b in old.items()}==baseline['entries']
        if mod not in STEMS:
            entries=entries_at(out/'payload');assert {n:sha(b) for n,b in entries.items()}==rec['entries']
            rule=json.loads(next(b for n,b in entries.items() if n.endswith('.json')))
            assert rule['format']==3 and rule['allow_partial_apply'] is False and rule['modinfo']['author']=='Quackers24'
        else:
            stem=STEMS[mod];entries=dict(old);entries[stem+'.asi']=(out/(stem+'.asi')).read_bytes()
            for n in ('Resources/manifest.json','Resources/modinfo.json'):
                if n not in entries:continue
                value=json.loads(entries[n]);value.update(version=version,game_build='1.0.0.2949')
                if n.endswith('manifest.json'):
                    value['description']=title+' '+version+'，2949适配；'+('不完整功能测试包；' if mod==TEST else '')+'游戏内效果待验收。'
                entries[n]=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf8')
            if '功能与限制.txt' not in entries:entries['功能与限制.txt']=old['使用说明.txt']
            text=f'{title} {version}\n适配《红色沙漠》EXE 1.0.0.2949\nEXE SHA256: {NEW_HASH}\n\n'
            text+='本次更新适配函数位置及原生校验，保留上版功能、配置和替换资源。新版离线检查已通过；尚未进行本版ASI实际加载、组合及画面验收。\n'
            if mod=='冥想功能':text+='F10无篝火、F11有篝火的原设计不变；保留用户保存的武器位置与角度。修正原有动作名称校验值误迁移。\n'
            if mod==TEST:text+='仍是扩展测试包，不是完整功能交付。幻影改色未修复；凝神身体绿色流光尚未实现全角色改红；二段跳、水上奔跑、武器拖尾及其余绿叶尚未全部覆盖。凝神首尾、勇气碎片仍待实测。元素效果保持原样。\n'
            text+='\n安装：由用户退出游戏，在DMM停用旧版同功能Mod，导入本ZIP并启用一份，包含Resources的包同时启用配套资源，重新挂载后启动游戏。不能只更新ASI而保留旧配套资源。\n'
            text+='撤销：DMM停用本Mod及配套Resources，重新挂载后重启游戏。不要在运行中热卸载。\n'
            text+=(f'配置：{stem}.ini与{stem}.asi保持同名并放在同一目录。包内配置与更新前逐字节一致。\n' if any(n.endswith('.ini') for n in entries) else '本Mod无INI配置。\n')
            text+='\n功能与限制.txt保留历史功能说明，旧版本号、路径及验收结论仅属历史；当前安装步骤以本文件为准。源码与证据见项目research/update-2949及各Mod同名研究目录。\n助手未自动部署、写游戏进程、游戏文件或存档，未启动或退出游戏。\n'
            entries['使用说明.txt']=text.encode('utf-8-sig')
        for n,b in entries.items():
            if n.endswith('.ini'):assert n[:-4]+'.asi' in entries and b==old[n]
            if n.startswith('Resources/files/'):assert b==old[n]
            p=out/'payload'/n;assert p.resolve().is_relative_to((out/'payload').resolve())
            p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        assert set(entries_at(out/'payload'))==set(entries)
        manifest=json.loads(entries['Resources/manifest.json']) if 'Resources/manifest.json' in entries else None
        if manifest:
            assert manifest['file_count']==len(manifest['files'])
            assert {'Resources/files/'+r['path'] for r in manifest['files']}=={n for n in entries if n.startswith('Resources/files/')}
            assert all(sha(entries['Resources/files/'+r['path']])==r['sha256'] for r in manifest['files'])
        save(out/'PACKAGE.json',{'name':title,'version':version,'build':'2949','status':'incomplete feature test; gameplay pending' if mod==TEST else 'local checks passed; gameplay pending','entries':{n:sha(b) for n,b in entries.items()},'game_sha256':NEW_HASH,'gameplay_verified':False,'actual_asi_initialization_verified':False,'deployed':False,'baseline_package_sha256':baseline['sha256']})
        print('prepared',title,version,len(entries),flush=True)

def release():
    assert sha(NEW.read_bytes())==NEW_HASH
    semantics_2949.main();guards_2949.main();resource_gate()
    assert all(r['result']=='current=1 old=0' for r in read(OUT/'HOST-GATES.json'))
    reports=[];paths={}
    for mod in MODS:
        m=ROOT/'mods'/mod;rec=read(m/'build/game-2949/PACKAGE.json');build=check_sources(m)
        assert rec['game_sha256']==NEW_HASH and rec['version']==build['version']
        entries=entries_at(m/'build/game-2949/payload');assert {n:sha(b) for n,b in entries.items()}==rec['entries']
        if mod in STEMS:assert sha(entries[STEMS[mod]+'.asi'])==build['asi_sha256']
        for n in entries:
            if n.startswith('Resources/files/'):
                key=n.casefold();assert key not in paths,(mod,paths.get(key),n);paths[key]=mod
        directory=m/('build/test-delivery' if mod==TEST else 'dist');directory.mkdir(parents=True,exist_ok=True)
        target=directory/f"{rec['name']}-{rec['version']}-2949-DMM.zip"
        with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
            for n,b in sorted(entries.items()):
                info=zipfile.ZipInfo(n,(2026,9,22,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
        with zipfile.ZipFile(target) as z:
            assert z.testzip() is None and len(z.namelist())==len(entries) and set(z.namelist())==set(entries)
            assert all(sha(z.read(n))==rec['entries'][n] for n in entries)
        digest=sha(target.read_bytes());check=target.with_suffix('.zip.sha256');check.write_text(f'{digest}  {target.name}\n',encoding='utf8')
        assert check.read_text('utf8').split()[0]==sha(target.read_bytes())
        report={**rec,'package':str(target.relative_to(ROOT)),'sha256':digest,'build_record_sha256':sha((m/'build/game-2949/BUILD.json').read_bytes()),'source_baseline':'src/game-2949' if mod in STEMS else None}
        save(m/'research/update-2949/DELIVERY.json',report);reports.append((m,target,check,report))
    # All packages verified before removing any old installers. Source snapshots retained.
    assert len(reports)==12
    for m,target,check,report in reports:
        removed=[];keep={target.resolve(),check.resolve()}
        for p in list(m.rglob('*')):
            if not p.is_file() or p.resolve() in keep or not p.name.endswith(('.zip','.zip.sha256')):continue
            if '-DMM' not in p.name and p.parent!=m/'dist':continue
            assert p.resolve().is_relative_to(m.resolve()) and m.resolve().is_relative_to((ROOT/'mods').resolve())
            removed.append({'path':str(p.relative_to(m)),'sha256':sha(p.read_bytes())});p.unlink()
        previous=m/'research/update-2949/CLEANUP.json'
        save(previous,(read(previous) if previous.exists() else [])+removed)
    evidence={p.name:sha(p.read_bytes()) for p in [OUT/n for n in ('SEMANTIC-GATES.json','GUARD-CHECKS.json','HOOK-RANGES.json','HOST-GATES.json','RESOURCE-REUSE.json','LIVE-GATES.json')]}
    save(OUT/'FINAL-INTEGRITY.json',{'game_sha256':NEW_HASH,'packages':[r for m,t,c,r in reports],'resource_path_count':len(paths),'resource_path_conflicts':[],'evidence_sha256':evidence,'actual_asi_initialization_verified':False,'gameplay_verified':False,'game_files_written':False,'game_process_written':False,'game_started_or_stopped':False})
    print('PASS 12 packages; CRC, per-file SHA, sidecars, config preservation, resource paths. Old installers cleaned after all verified.',flush=True)
