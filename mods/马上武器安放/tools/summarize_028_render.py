from pathlib import Path
import json,collections
O=Path(__file__).resolve().parents[1]/'research/fade-failure-0.2.8'
p=sorted(O.glob('render-*.jsonl'))[-1]
rows=[]
for line in p.read_text(encoding='utf8').splitlines():
 try:r=json.loads(line)
 except json.JSONDecodeError:continue
 if 'opacity' in r:rows.append(r)
f=[r for r in rows if r['fade_flags'][1]]
different=[r for r in rows if 0<r['opacity']<.99]
requests=collections.Counter(r['request'] for r in f)
out={'file':str(p),'samples':len(rows),'active':len(f),'requests':dict(requests),
 'partial':len(different),'partial_examples':different[:8],
 'active_opacity_min':min((r['opacity'] for r in f),default=None),
 'active_render_min':min((r['render_alpha'] for r in f),default=None),
 'active_render_max':max((r['render_alpha'] for r in f),default=None),
 'render_mismatch':sum(abs(round(r['opacity']*255)-r['render_alpha'])>2 for r in f)}
(O/'RENDER-SUMMARY.json').write_text(json.dumps(out,indent=2),encoding='utf8')
print(json.dumps(out,indent=2))
