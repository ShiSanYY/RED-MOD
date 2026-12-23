"""0.2.1: DMM additive condition rules and explicit group routing.

Based on DMM 2.8.0's actual mount log and the game's duplicate-source error.
All outputs stay in the project; no installation is performed here.
"""
from pathlib import Path
import xml.etree.ElementTree as ET
from build_resource_mod import ROOT,load,sha,json_bytes,rename_components,decode_prefab_binary,walk_is_determined
from pappt import Row,parse,encode
from build_player_mod import TABLE,CONDITIONS,MARKER,FOLDER

VERSION='0.2.1'
RULES='character/descriptors/conditionalpartprefab/conditionalpartprefab_bijiaoneitihuan.xml'
SUFFIX='_bjanhelm'

def main():
    previous=ROOT/'build/resource-0.2.0';old=load(previous/'BUILD.json')
    payload={p[6:]:(previous/p).read_bytes() for p in old['entries'] if p.startswith('files/')}
    for p,b in payload.items():assert sha(b)==old['entries']['files/'+p]
    del payload[CONDITIONS]
    raw=(ROOT/'research/assets'/TABLE).read_bytes();original,groups=parse(raw)
    assert encode(original,groups)==raw
    old_rows,_=parse(payload[TABLE]);lookup={r.name:r for r in old_rows}
    rows=list(original);hide=set();mapping=[]
    rule=ET.Element('Condition',SourcePartPrefab=MARKER)
    for source,target in old['mapping']:
        source_row=lookup[source];target_row=lookup[target]
        old_path='character/bin__/prefab/'+target_row.folder+'/'+target+'.prefab'
        data=payload.pop(old_path);doc=decode_prefab_binary(data)
        names={doc.objects[0].name:'BJ_Helm',doc.objects[1].name:'BJ_Helm_Acc'}
        modified=rename_components(data,names)
        assert rename_components(modified,{v:k for k,v in names.items()})==data
        assert walk_is_determined(modified)
        private=target+SUFFIX
        private_path='character/bin__/prefab/'+target_row.folder+'/'+private+'.prefab'
        payload[private_path]=modified
        rows.append(Row(private,target_row.folder,target_row.socket,target_row.flag,target_row.extra,target_row.flag2,
                        tuple((names[n],flag) for n,flag in target_row.parts)))
        hide.update(n for n,f in source_row.parts)
        ET.SubElement(rule,'If',Type='Match',TargetPartPrefab=private,MatchPartPrefab=source,WholeWord='True')
        mapping.append([source,private])
    assert len(mapping)==39
    rows.append(lookup[MARKER]);payload[TABLE]=encode(rows,groups)
    postfix=ET.Element('PostfixCondition',Type='Hide',SourcePartPrefabPostfix=SUFFIX)
    for name in sorted(hide):ET.SubElement(postfix,'TargetPart',PartName=name)
    assert hide.isdisjoint({'BJ_Helm','BJ_Helm_Acc'})
    payload[RULES]=(ET.tostring(rule,encoding='unicode')+'\n'+ET.tostring(postfix,encoding='unicode')+'\n').encode('utf-8')
    # DMM treats condition XML as additive, so old rules MUST NOT appear in this file.
    assert rule.attrib=={'SourcePartPrefab':MARKER}
    index={x['path']:x for x in load(ROOT/'research/asset-index.json')}
    files=[];packed={};routing={}
    for path,data in sorted(payload.items()):
        # The manifest's package_group alone is ignored by DMM for an otherwise
        # orphan new PAC. The physical group prefix makes its route unambiguous.
        archive_path='0009/'+path if path.endswith('.pac') else path
        group=Path(index[path]['paz_file']).parent.name if path in index else '0009'
        packed['files/'+archive_path]=data;routing[archive_path]=path
        files.append(dict(path=archive_path,package_group=group,format=Path(path).suffix[1:],size=len(data),sha256=sha(data)))
    prefixes=['character/bin__/prefab/bijiaoneitihuan/','character/modelproperty/bijiaoneitihuan/',
              '0009/character/model/bijiaoneitihuan/',RULES]
    private=sorted(p for p,logical in routing.items() if logical not in index)
    assert len(payload)==61 and len(private)==45
    assert all(any(p.startswith(prefix) for prefix in prefixes) for p in private)
    description='修复0.2.0启动退出：DMM附加条件表只含本Mod规则，新模型明确路由至0009。三位主角限定，固定外观和图标保留，待游戏验收。'
    manifest=dict(format='v1',schema_version=1,kind='mesh_loose_mod',game='Crimson Desert',name='比吉奥内模型替换',
                  version=VERSION,description=description,files_root='files',files_dir='files',manager_targets=['dmm'],
                  new_paths=prefixes,game_build='1.0.0.2850',file_count=len(files),files=files)
    readme='''比吉奥内模型替换 0.2.1（启动问题修复，待游戏验收）

三位可操控角色佩戴/使用比吉奥内时，目标为固定霜降诅咒头盔（Frostcursed Plate Helm）的模型、染色及材质。背包图标替换；名称、说明和属性保留。NPC不添加专用标记，保持原外观。无ASI/INI。

修复：0.2.0把完整条件表交给DMM，DMM将其作为附加规则与原版一起加载，触发重复SourcePartPrefab并终止启动。0.2.1只添加一个专用标记规则及一个专用隐藏后缀，不复制原条件表。原头盔在主角身上由后缀隐藏，新增头盔使用独立部件名称。两个新PAC使用0009目录前缀，避免DMM跳过它们。

安装：在DMM禁用并移除旧0.2.0条目（旧0.1.0也须保持禁用），导入本ZIP，启用后重新挂载，再启动游戏。必须重新挂载，不能只取消勾选就直接启动；需要清除旧版的附加条件文件和旧资源挂载。若仍启动失败，先禁用本Mod重新挂载，并反馈新的Launcher日志。
不要同时启用两个本Mod版本，也不要与覆盖预制体登记表或相同主角appearance的Mod组合。
撤销：在DMM禁用本Mod并重新挂载，重启游戏。

本地已校验：原规则与新增规则合并时不重复；新模型路由有明确组前缀；原模型路径和NPC外观文件不覆盖；新旧头盔的显示部件名互不冲突；原15560条PAPPT记录和2629组保留。
仍待实测：能否正常启动，三位角色佩戴、卸下、切换、使用比吉奥内全过程、NPC对照及材质。不能把本地检查视为已解决全部游戏内问题。
记忆场景中NPC学者左手的独立头盔保持原版；它不属于主角使用动作。
'''
    packed.update({'manifest.json':json_bytes(manifest),'modinfo.json':json_bytes(dict(name=manifest['name'],version=VERSION,description=description)),
                   '使用说明.txt':readme.encode('utf-8-sig')})
    out=ROOT/('build/resource-'+VERSION);entries={}
    for path,data in packed.items():
        dest=(out/path).resolve();assert dest.is_relative_to(out.resolve())
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);entries[path]=sha(data)
    report=dict(name=manifest['name'],version=VERSION,status='local_structure_checks_passed_game_acceptance_pending',game_files_written=False,
        entries=entries,new_path_prefixes=prefixes,new_resource_paths=private,routing=routing,mapping=mapping,
        marker=MARKER,hide_parts=sorted(hide),suffix=SUFFIX,rule_path=RULES,
        previous_package_failed='2c78603d17467c56eef65a54873683c98cfbf9f766bd85212e2b24f74e0896a9',
        expected_conditions='one marker Condition, one private PostfixCondition; never replace vanilla condition XML')
    (out/'BUILD.json').write_bytes(json_bytes(report))
    print('0.2.1 prepared: 61 assets; additive rules only; 2 PAC files explicitly group-routed')

if __name__=='__main__':main()
