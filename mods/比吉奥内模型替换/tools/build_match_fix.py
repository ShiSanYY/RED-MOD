"""0.2.3: use native PartPrefabGroup match schema. No deployment."""
import xml.etree.ElementTree as ET
from build_resource_mod import ROOT,load,sha,json_bytes
from build_load_fix import RULES
VERSION='0.2.3'
def main():
 oldroot=ROOT/'build/resource-0.2.2';old=load(oldroot/'BUILD.json')
 data={p:(oldroot/p).read_bytes() for p in old['entries']};assert all(sha(b)==old['entries'][p] for p,b in data.items())
 root=ET.fromstring('<root>'+data['files/'+RULES].decode()+'</root>');cond=root.find('Condition');groups=[]
 for i,node in enumerate(cond):
  source=node.attrib.pop('MatchPartPrefab');assert node.attrib.pop('WholeWord')=='True'
  name=f'BJAN_Visione_{i:02d}';node.set('MatchPartPrefabGroup',name)
  group=ET.Element('PartPrefabGroup',Name=name);ET.SubElement(group,'PartPrefab',Name=source,WholeWord='True');groups.append(group)
 # Define groups first; no dependence on an unresolved forward reference.
 data['files/'+RULES]=('\n'.join(ET.tostring(n,encoding='unicode') for n in groups+list(root))+'\n').encode()
 manifest=load(oldroot/'manifest.json');manifest.update(version=VERSION,description='修正比吉奥内模型未替换：采用原版PartPrefabGroup匹配格式。模型、染色和主角范围保留，待游戏验证。')
 for entry in manifest['files']:
  b=data['files/'+entry['path']];entry.update(size=len(b),sha256=sha(b))
 data['manifest.json']=json_bytes(manifest);data['modinfo.json']=json_bytes(dict(name=manifest['name'],version=VERSION,description=manifest['description']))
 data['使用说明.txt']=('比吉奥内模型替换 0.2.3（条件匹配修正，待游戏验证）\n\n三位主角佩戴/使用比吉奥内时，目标为固定霜降诅咒头盔（Frostcursed Plate Helm）的模型、染色和材质。背包图标替换；NPC外观、名称说明、属性和原版动作保持。\n\n0.2.2实测模型和主角标记已加载，但佩戴比吉奥内后新头盔未装配。此版仅将匹配规则改成原版使用的PartPrefabGroup格式，39组精确匹配，不改模型或标记结构。\n\n安装：在DMM禁用本Mod旧版，导入启用0.2.3，重新挂载后重启游戏。卸载：禁用并重新挂载。助手未自动部署或退出游戏。\n\n本地检查通过不代表实际外观修复。仍需确认佩戴、卸下、使用演出、染色及三位主角/NPC对照。\n').encode('utf-8-sig')
 out=ROOT/('build/resource-'+VERSION)
 for path,b in data.items():
  p=out/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 record=dict(old,version=VERSION,entries={p:sha(b) for p,b in data.items()},match_schema='PartPrefabGroup',previous_package_failed=load(ROOT/'research/pinyin-release/RESOURCE-DELIVERY.json')['sha256'])
 (out/'BUILD.json').write_bytes(json_bytes(record));print('0.2.3 prepared: only matching XML and release metadata changed')
if __name__=='__main__':main()
