"""Prepare fixed private resources without marker/conditional appearance modifications."""
from pathlib import Path
from dataclasses import replace
from build_resource_mod import ROOT,load,sha,json_bytes,rename_components,decode_prefab_binary
from build_player_mod import TABLE,MARKER
from pappt import parse,encode
import zipfile
VERSION='0.3.0'
def main():
 oldroot=ROOT/'build/resource-0.2.3';old=load(oldroot/'BUILD.json')
 payload={p[6:]:(oldroot/p).read_bytes() for p in old['entries'] if p.startswith('files/')}
 assert all(sha(b)==old['entries']['files/'+p] for p,b in payload.items())
 original,groups=parse((ROOT/'research/assets'/TABLE).read_bytes());rows,_=parse(payload[TABLE]);lookup={r.name:r for r in original};private={r.name:r for r in rows[len(original):]};newrows=[]
 marker=private[MARKER];payload.pop('character/bin__/prefab/'+marker.folder+'/'+marker.name+'.prefab')
 for p in list(payload):
  if p.startswith(('character/appearance/','character/descriptors/conditionalpartprefab/')):del payload[p]
 for source,target in old['mapping']:
  row=private[target];path='character/bin__/prefab/'+row.folder+'/'+target+'.prefab'
  names=dict(zip(['BJ_Helm','BJ_Helm_Acc'],[n for n,f in lookup[source].parts]));b=payload[path]
  payload[path]=rename_components(b,names);assert rename_components(payload[path],{v:k for k,v in names.items()})==b
  newrows.append(replace(row,parts=lookup[source].parts))
 payload[TABLE]=encode(original+newrows,groups)
 assert len(payload)==53
 out=ROOT/'build/actor-runtime/resources';out.mkdir(parents=True,exist_ok=True)
 manifest=load(oldroot/'manifest.json');manifest.update(version=VERSION,file_count=len(payload),description='0.3.0运行时版固定外观资源，须配套BiJiAoNeiTiHuan.asi。无条件XML或主角标记。')
 manifest['new_paths']=[p for p in manifest['new_paths'] if '/conditionalpartprefab/' not in p]
 previous={e['path']:e for e in manifest['files']};manifest['files']=[dict(previous[p],size=len(b),sha256=sha(b)) for p,b in sorted(payload.items())]
 entries={'files/'+p:b for p,b in payload.items()};entries['manifest.json']=json_bytes(manifest);entries['modinfo.json']=json_bytes(dict(name='比吉奥内模型替换资源',version=VERSION))
 for path,b in entries.items():
  dest=out/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
 (out/'BUILD.json').write_bytes(json_bytes(dict(entries={p:sha(b) for p,b in entries.items()},mapping=old['mapping'],original_records=len(original),new_records=len(newrows),game_files_written=False)))
 header='#pragma once\n#include <array>\n#include <string_view>\nnamespace bijiaonei { struct Pair {std::string_view source,target;}; inline constexpr std::array<Pair,39> pairs = {{\n'
 header+=''.join('  {"'+a+'","'+b+'"},\n' for a,b in old['mapping'])+'}}; }\n'
 (ROOT/'src/actor-runtime/mapping.hpp').write_text(header,encoding='utf-8')
 print('53 resources prepared; marker, appearance edits and condition XML removed')
if __name__=='__main__':main()
