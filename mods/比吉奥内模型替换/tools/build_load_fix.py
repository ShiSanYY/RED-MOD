"""0.2.2: non-empty renderless marker and sibling-backed model routing."""
from pathlib import Path
from dataclasses import replace
from build_resource_mod import ROOT,load,sha,json_bytes,rename_components,rewrite_paths,decode_prefab_binary,walk_is_determined
from build_player_mod import TABLE,MARKER
from pappt import parse,encode
VERSION='0.2.2'
MARKER_TEMPLATE='character/bin__/prefab/1_pc/01_phm/armor/9_upperbody/cd_phm_00_parthide_00_0000_w.prefab'
PREFAB_FOLDER='1_pc/01_phm/armor/9_upperbody'
MODEL_FOLDER='character/model/2_mon/cd_m0001_00_twofeet/cd_m0001_00_skullknight/'
RULES='character/descriptors/conditionalpartprefab/conditionalpartprefab_bijiaoneitihuan.xml'

def main():
 oldroot=ROOT/'build/resource-0.2.1';old=load(oldroot/'BUILD.json')
 data={n:(oldroot/n).read_bytes() for n in old['entries']}
 assert all(sha(b)==old['entries'][n] for n,b in data.items())
 payload={logical:data['files/'+archive] for archive,logical in old['routing'].items()}
 index={e['path']:e for e in load(ROOT/'research/asset-index.json')}
 modelmap={}
 for name in ('helmet','helmet_acc'):
  before='character/model/bijiaoneitihuan/frozen/'+name+'.pac'
  after=MODEL_FOLDER+'bjan_frozen_'+name+'.pac';modelmap[before]=after
  payload[after]=payload.pop(before)
  matbefore=before.replace('/model/','/modelproperty/').replace('.pac','.pac_xml')
  matafter=after.replace('/model/','/modelproperty/').replace('.pac','.pac_xml')
  payload[matafter]=payload.pop(matbefore)
 rows,groups=parse(payload[TABLE]);original,og=parse((ROOT/'research/assets'/TABLE).read_bytes())
 assert rows[:len(original)]==original and groups==og
 newrows=list(original)
 template=(ROOT/'research/assets'/MARKER_TEMPLATE).read_bytes()
 marker=rename_components(template,{'CD_PartHider':'BJ_Marker'})
 assert rename_components(marker,{'BJ_Marker':'CD_PartHider'})==template
 template_row=next(r for r in original if r.name==Path(MARKER_TEMPLATE).stem)
 routing_evidence=[]
 sibling_index={}
 for path,e in index.items():
  folder,_,name=path.rpartition('/')
  ext=name.rpartition('.')[2]
  if ext in ('pac','pac_xml','prefab'):sibling_index.setdefault((folder,ext),[]).append(e)
 for row in rows[len(original):]:
  before='character/bin__/prefab/'+row.folder+'/'+row.name+'.prefab';b=payload.pop(before)
  after='character/bin__/prefab/'+PREFAB_FOLDER+'/'+row.name+'.prefab'
  if row.name==MARKER:
   b=marker;newrow=replace(template_row,name=MARKER,parts=(('BJ_Marker',1),))
  else:
   rewritten=rewrite_paths(b,modelmap)
   assert rewrite_paths(rewritten,{v:k for k,v in modelmap.items()})==b
   b=rewritten;newrow=replace(row,folder=PREFAB_FOLDER)
  payload[after]=b;newrows.append(newrow)
 payload[TABLE]=encode(newrows,groups)
 private=sorted(set(payload)-set(index));assert len(private)==45
 for path in private:
  if path.endswith(('.pac','.pac_xml','.prefab')):
   sibling=sibling_index.get((path.rpartition('/')[0],path.rpartition('.')[2]),[])
   owner={Path(e['paz_file']).parent.name for e in sibling}
   assert owner=={'0009'} and path not in index
   routing_evidence.append(dict(path=path,sibling=sibling[0]['path'],owner='0009'))
 prefixes=sorted({str(Path(p).parent).replace('\\','/')+'/' for p in private})
 # Existing sibling dirs are routing evidence, never authorization to overwrite them.
 files=[dict(path=p,package_group=Path(index[p]['paz_file']).parent.name if p in index else '0009',format=Path(p).suffix[1:],size=len(b),sha256=sha(b)) for p,b in sorted(payload.items())]
 manifest=load(oldroot/'manifest.json');manifest.update(version=VERSION,new_paths=prefixes,files=files,file_count=len(files),description='修正读档崩溃风险：使用有组件但无模型的主角专用标记，新增模型使用可推断0009资源组的原版同级目录。待游戏验证。')
 readme='比吉奥内模型替换 0.2.2（读档修复，待游戏验证）\n\n固定霜降诅咒头盔（Frostcursed Plate Helm）的外观、染色与材质，目标为三位主角佩戴和使用比吉奥内的全过程。NPC不触发专用规则，背包图标替换；名称、说明、属性和动作保留。无ASI/INI。\n\n0.2.1已确认启用时读档崩溃、禁用后同档正常。转储显示装备装配空指针；0.2.2移除零组件标记，改用原版角色已使用的无模型部件模板，保留有效组件结构。两个模型改放原版同级目录下的全新文件名，避免DMM导入移除0009前缀后无法定位组。未覆盖原模型或材质。\n\n安装：在DMM禁用/移除本Mod所有旧版本，导入启用0.2.2，重新挂载后重启游戏。助手未自动部署。若读档仍崩溃，禁用本Mod并重新挂载可撤销。不要同时启用覆盖相同PAPPT或主角appearance的其他Mod。\n\n本地检查包括转储异常位置、旧模型路由失败复现、无模型但非零组件标记、新资源同级0009归属、原登记表保留、39个替换分支、三位主角/NPC模拟及ZIP完整性。这些不能代替实际读档、染色、卸下和演出的游戏验收。\n'
 packed={'files/'+p:b for p,b in payload.items()}
 packed.update({'manifest.json':json_bytes(manifest),'modinfo.json':json_bytes(dict(name=manifest['name'],version=VERSION,description=manifest['description'])),'使用说明.txt':readme.encode('utf-8-sig')})
 out=ROOT/('build/resource-'+VERSION);out.mkdir(parents=True,exist_ok=True)
 for p,b in packed.items():
  dest=out/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
 record=dict(old,version=VERSION,entries={p:sha(b) for p,b in packed.items()},routing={p:p for p in payload},new_path_prefixes=prefixes,new_resource_paths=private,sibling_routing=routing_evidence,marker_template=MARKER_TEMPLATE,marker_component='BJ_Marker',previous_package_failed='55ca6c59009dd7a1d2e2cf9f67c024d4200c81cffb6f9ffce320d699391723e0')
 (out/'BUILD.json').write_bytes(json_bytes(record));print('0.2.2 built: non-empty renderless marker; 44 assets with vanilla sibling group evidence')
if __name__=='__main__':main()
