from pathlib import Path
import hashlib,json,shutil
M=Path(__file__).resolve().parents[1];O=M/'build/0.2.6';R=M/'research/refinement-0.2.6'
assert not (O/'SEALED.json').exists()
text=(M/'tools/package_025.py').read_text('utf8').replace('0.2.5','0.2.6').replace('diagnostic-0.2.6','refinement-0.2.6')
text=text.replace("replace('MaShangWuQiAnFang 0.2.4','MaShangWuQiAnFang 0.2.6')","replace('MaShangWuQiAnFang 0.2.5','MaShangWuQiAnFang 0.2.6')")
text=text.replace('No current game process; historical PID2648 failure and PID23680 live audit only. Four hook sites have static checks and isolated callback tests; actual event timing, bone following and game combination pending. Modified-animation flash unresolved.',
    'PID23344 0.2.5 bone following accepted by user and logged successful. Current nine release mods and 12 ASIs audited; new common event entry/exit bytes unmodified. 0.2.6 event repair and timing/position visuals require gameplay verification.')
(M/'tools/package_026.py').write_text(text,encoding='utf8')
p=M/'tools/package.py';p.write_text(p.read_text('utf8').replace('package_025','package_026'),encoding='utf8')
capture=R/'capture';capture.mkdir(exist_ok=True)
records={}
for p in (M/'research/runtime').glob('*0.2.5-23344-*.bin'):
    d=p.read_bytes();d=d[:len(d)//96*96];out=capture/p.name
    assert not out.exists();out.write_bytes(d);records[p.name]={'sha256':hashlib.sha256(d).hexdigest(),'records':len(d)//96}
lines=[]
for line in (M/'research/runtime/MaShangWuQiAnFang.jsonl').read_text('utf8').splitlines():
    try:r=json.loads(line)
    except json.JSONDecodeError:continue
    if r.get('pid')==23344 and r.get('version')=='0.2.5':lines.append(r)
(capture/'runtime.json').write_text(json.dumps(lines,indent=2),encoding='utf8')
for name in ('AUDIT.json','LIVE-AUDIT.json','CANDIDATE.json'):shutil.copyfile(M/'research/compatibility'/name,R/name)
(R/'BASELINE.json').write_text(json.dumps({'version':'0.2.5','pid':23344,'user_acceptance':'骨骼绑定没有问题',
    'scope':'This horse/setup only; flash and transition continuity not accepted.','captures':records},ensure_ascii=False,indent=2),encoding='utf8')
print('Prepared 0.2.6 package wrapper and immutable baseline evidence')
