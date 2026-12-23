import pathlib,json,collections
p=pathlib.Path('mods/马上武器安放/research/draw-stow-left/20260915T130808Z.jsonl');rows=[json.loads(l) for l in p.read_text().splitlines()];names=collections.Counter();err=collections.Counter()
for r in rows:
 if r.get('error'):err[r['error']]+=1
 for ch in r.get('playback',{}).get('channels',[]):
  for n in ch.get('query_chain',[]):
   name=n.get('embedded_request',{}).get('resource_name',{}).get('text')
   if name:names[name]+=1
print('samples',len(rows),'seconds',rows[-1].get('t'),'errors',err);print('\n'.join(str(x) for x in names.items()))
