"""Package verified local candidate. Never deploy to the game directory."""
from pathlib import Path
import hashlib,json,zipfile,shutil
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'build/release-1.0.0'
sha=lambda b:hashlib.sha256(b).hexdigest()
if (BUILD/'PUBLISHED.json').exists():raise SystemExit('Already published; select a new version/build')
asi=BUILD/'CrimsonLanternVisibility.asi';content=asi.read_bytes()
verification=json.loads((BUILD/'verification.json').read_text('utf8'))
live=json.loads((BUILD/'verification-live.json').read_text('utf8'))
if verification['asi_sha256']!=sha(content) or live['asi_sha256']!=sha(content):raise SystemExit('Verification hash mismatch')
if not all(s['match'] for s in live['live']['sites']) or not live['live']['production_reader']['valid']:raise SystemExit('Live checks not passed')
for name in ['policy','frame','load']:
    if not (BUILD/(name+'-results.txt')).read_text('utf-8-sig').startswith('PASS '):raise SystemExit('Missing test '+name)
sources=[]
for folder in ['src','tests','tools']:
    for p in sorted((ROOT/folder).rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:sources.append({'path':str(p.relative_to(ROOT)),'sha256':sha(p.read_bytes())})
copied=[]
for local,source in [('native_clip_trial.hpp','冥想功能/src/game-2850/native_clip_trial.hpp'),
                     ('observer_host.hpp','冥想功能/src/game-2850/observer_host.hpp'),
                     ('prepare_hook.hpp','无限生存与风雨项链零冷却/src/game-2850/prepare_hook.hpp'),
                     ('startup_retry.hpp','无限生存与风雨项链零冷却/src/game-2850/startup_retry.hpp')]:
    a=ROOT/'src/vendor'/local;b=ROOT.parent/source
    if a.read_bytes()!=b.read_bytes():raise SystemExit('Reused header changed: '+local)
    copied.append({'local':str(a.relative_to(ROOT)),'source':'../'+source,'sha256':sha(a.read_bytes())})
(ROOT/'research/reuse.json').write_text(json.dumps({'copied_headers':copied,'dependencies':[
    '../冥想功能/.venv/Lib/site-packages/ziglang/zig.exe','../冥想功能/research/third_party/safetyhook-0.6.9'],
    'adapted_logic':['meditation equipment opacity/identity','backshield restore-before-update design','action experiments cancelled by user; not compiled into release']},ensure_ascii=False,indent=2),encoding='utf8')
readme='''提灯按需显示 1.0.0 正式版（游戏1.0.0.2850）

功能：提灯举起时显示；放下时隐藏提灯和挂环模型。
仅修改模型透明度。灯光、火焰、光效和开灯未举起时的周围照明保持原版。
已完全移除实验动作替换，Ctrl站立、移动、举手、转向均由原版游戏处理。

安装：在DMM移除/禁用旧测试版，导入本ZIP并启用，按管理器流程挂载后重新启动游戏。
必须重启游戏，当前进程中的旧动作替换不会因更换安装包自动解除。
撤销：在DMM禁用并重新挂载、重启游戏，不运行中热卸载。

提灯/挂环实现沿用用户确认正常的0.1.2版本；正式包通过本地循环测试、
原生入口核验、只读模型检查和ZIP完整性校验，未单独进行正式包游戏复测。
当前适配克里夫和指定游戏版本。未知模型/挂点保留原版，不兼容游戏版本拒绝启用。
本包不含自动部署脚本，不修改原始资源文件或手动存档。
'''
entries={'CrimsonLanternVisibility.asi':content,'使用说明.txt':readme.encode('utf-8-sig'),
         'THIRD_PARTY_NOTICES.txt':(ROOT/'THIRD_PARTY_NOTICES.txt').read_bytes()}
dist=ROOT/'dist';dist.mkdir(exist_ok=True)
target=dist/'提灯按需显示-1.0.0-2850-DMM.zip'
with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for name,data in entries.items():z.writestr(name,data)
with zipfile.ZipFile(target) as z:
    if z.testzip() is not None or set(z.namelist())!=set(entries):raise SystemExit('ZIP integrity error')
    for name,data in entries.items():
        if z.read(name)!=data:raise SystemExit('ZIP content mismatch')
checksum=sha(target.read_bytes());check=target.with_suffix('.zip.sha256')
check.write_text(checksum+'  '+target.name+'\n',encoding='utf8')
if check.read_text('utf8').split()[0]!=sha(target.read_bytes()):raise SystemExit('Checksum verification failed')
report={'version':'1.0.0','status':'formal_release_user_authorized','package':str(target.relative_to(ROOT)),
        'package_sha256':checksum,'asi_sha256':sha(content),'game_version':'1.0.0.2850',
        'entries':list(entries),'source_manifest':sources,'game_files_written':False,
        'gameplay_verified':False,'lights_visual_verified':False,'animation_modification':False,'visibility_baseline_user_accepted':'0.1.2','formal_binary_gameplay_retested':False,
        'local_tests':['10000 visibility cycles','10000 hook fixtures and both idle-mod initialization orders','ordinary host rejection'],
        'live_checks':'live alpha setter and accepted model reader; two frame sites checked statically and in fixtures; PROCESS_VM_READ only'}
(BUILD/'BUILD.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
(ROOT/'research/delivery.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
shutil.copytree(ROOT/'src',BUILD/'src-snapshot')
(BUILD/'PUBLISHED.json').write_text(json.dumps({'package':target.name,'sha256':checksum,'asi_sha256':sha(content)},ensure_ascii=False,indent=2),encoding='utf8')
# Cleanup is restricted to this mod's dist, only after the new ZIP and hash pass.
for old in dist.rglob('*'):
    if old.is_file() and old not in (target,check) and (old.name.endswith('.zip') or old.name.endswith('.zip.sha256')):
        if not old.resolve().is_relative_to(dist.resolve()):raise ValueError('Cleanup path escapes dist')
        old.unlink()
print(json.dumps({'package':str(target),'sha256':checksum,'asi_sha256':sha(content),'verified':True},ensure_ascii=False,indent=2))
