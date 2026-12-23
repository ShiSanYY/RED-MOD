"""Build protagonist-only conditional appearance resources using the native loader.

No hooks or inventory writes. Preserve every original PAPPT record and condition;
new branches require a private empty marker added only to six protagonist assets.
"""
from pathlib import Path
import hashlib,re,xml.etree.ElementTree as ET
from build_resource_mod import ROOT,load,sha,json_bytes,decode_prefab_binary,walk_is_determined
from pappt import Row,parse,encode

VERSION='0.2.0'
MARKER='bjan_player_marker'
FOLDER='bijiaoneitihuan/frozen'
TABLE='character/bin__/partprefabtable.pappt'
CONDITIONS='character/descriptors/conditionalpartprefab/conditionalpartprefab_helm_type.xml'
EMPTY='character/bin__/prefab/6_object/tools/cd_t0000_cannonspark_0001.prefab'
PREFIXES=['character/bin__/prefab/bijiaoneitihuan/','character/model/bijiaoneitihuan/','character/modelproperty/bijiaoneitihuan/']

def xml(data): return ET.fromstring('<root>'+data.decode('utf-8-sig')+'</root>')

def main():
    originals=ROOT/'research/assets'
    assets=ROOT/'build/player-only/resources'
    prepared=load(assets/'BUILD.json')
    sequence_proof=load(ROOT/'research/player-only/SEQUENCE-OWNER.json')
    assert sequence_proof['status']=='direct_sequence_helmet_is_attached_to_spawned_npc'
    table=(originals/TABLE).read_bytes()
    rows,groups=parse(table)
    assert len(rows)==15560 and len(groups)==2629 and encode(rows,groups)==table
    lookup={r.name:r for r in rows};assert len(lookup)==len(rows)
    source_socket=lookup['cd_m0001_00_skullknight_hel_0003_c'].socket
    payload={};mappings=[];unmapped=[];extra_rows=[]
    for m in prepared['prefab_mappings']:
        if m['original_name'] not in lookup:
            unmapped.append(m['original_path']);continue
        private=m['private_path'];data=(assets/'files'/private).read_bytes()
        assert sha(data)==prepared['entries'][private]['sha256'] and walk_is_determined(data)
        doc=decode_prefab_binary(data)
        parts=tuple((o.name,1) for o in doc.objects)
        assert all(o.component_type=='SkinnedMeshComponent' for o in doc.objects)
        old=lookup[m['original_name']]
        assert parts==old.parts
        extra_rows.append(Row(m['private_name'],FOLDER,source_socket,old.flag,old.extra,old.flag2,parts))
        payload[private]=data;mappings.append(m)
    assert len(mappings)==39 and len(unmapped)==1 and '/sequenceprefab/' in unmapped[0]
    for path,e in prepared['entries'].items():
        if path.endswith(('.pac','.pac_xml')):
            data=(assets/'files'/path).read_bytes();assert sha(data)==e['sha256'];payload[path]=data
    marker=(originals/EMPTY).read_bytes();doc=decode_prefab_binary(marker)
    assert walk_is_determined(marker) and not doc.objects and not list(doc.all_strings())
    marker_path='character/bin__/prefab/'+FOLDER+'/'+MARKER+'.prefab'
    marker=marker[:6]+hashlib.sha256(marker_path.encode()).digest()[:8]+marker[14:]
    assert walk_is_determined(marker) and not decode_prefab_binary(marker).objects
    payload[marker_path]=marker
    template=lookup['cd_t0000_cannonspark_0001'];assert not template.parts and not template.socket
    extra_rows.append(Row(MARKER,FOLDER,'',template.flag,template.extra,template.flag2,()))
    assert not (set(r.name for r in extra_rows)&set(lookup))
    payload[TABLE]=encode(rows+extra_rows,groups)
    reread,regroups=parse(payload[TABLE]);assert reread[:len(rows)]==rows and regroups==groups
    assert encode(reread[:len(rows)],regroups)==table
    original_conditions=(originals/CONDITIONS).read_bytes();conditions=original_conditions.decode('utf-8-sig')
    original_tree=xml(original_conditions)
    inserted=[]
    for m in mappings:
        tag=f'<If Type="Match" TargetPartPrefab="{m["private_name"]}" MatchPartPrefab="{MARKER}" WholeWord="True"/>'
        pattern=r'(<Condition\s+SourcePartPrefab="'+re.escape(m['original_name'])+r'"\s*>)'
        found=list(re.finditer(pattern,conditions));assert len(found)<=1
        if found: conditions=re.sub(pattern,lambda x:x.group(0)+'\n\t'+tag,conditions,count=1)
        else: conditions+='\n<Condition SourcePartPrefab="'+m['original_name']+'">\n\t'+tag+'\n</Condition>\n'
        inserted.append((m['original_name'],m['private_name']))
    payload[CONDITIONS]=conditions.encode('utf-8')
    current_tree=xml(payload[CONDITIONS])
    # Removing our additions must recover all original XML elements and order.
    original_sources={n.get('SourcePartPrefab') for n in original_tree.findall('Condition')}
    for n in list(current_tree):
        for child in list(n):
            if child.get('MatchPartPrefab')==MARKER: n.remove(child)
        if n.tag=='Condition' and n.get('SourcePartPrefab') not in original_sources:
            assert len(n)==0;current_tree.remove(n)
    def shape(e): return (e.tag,tuple(sorted(e.attrib.items())),tuple(shape(c) for c in e))
    assert shape(current_tree)==shape(original_tree)
    allow=load(ROOT/'research/player-only/SCOPE-VALIDATION.json')['appearance_paths']
    assert len(allow)==6
    for path in allow:
        original=(originals/path).read_bytes();text=original.decode('utf-8-sig')
        assert text.count('<Armor>')==1 and MARKER not in text
        addition='\n\t\t<Prefab Name="'+MARKER+'"/>'
        modified=text.replace('<Armor>','<Armor>'+addition,1)
        assert modified.replace(addition,'',1)==text
        assert len(ET.fromstring(modified).findall('./Armor/Prefab[@Name="'+MARKER+'"]'))==1
        payload[path]=modified.encode('utf-8')
    old=ROOT/'build/resource-0.1.0';old_build=load(old/'BUILD.json')
    icon_paths=[p[6:] for p in old_build['entries'] if p.startswith('files/ui/') and p.endswith('.dds')]
    assert len(icon_paths)==9
    for path in icon_paths:
        data=(old/'files'/path).read_bytes();assert sha(data)==old_build['entries']['files/'+path]
        payload[path]=data
    index={x['path']:x for x in load(ROOT/'research/asset-index.json')}
    new_paths=set(payload)-set(index)
    assert len(new_paths)==44 and all(any(p.startswith(prefix) for prefix in PREFIXES) for p in new_paths)
    allowed_existing={TABLE,CONDITIONS,*allow,*icon_paths}
    assert set(payload)&set(index)==allowed_existing and len(payload)==61
    assert not any(p in index and p.endswith(('.pac','.pac_xml','.prefab')) for p in payload)
    assert all('staticinfo' not in p for p in payload)
    # Every registered private file is present and every model has its matching material.
    for r in extra_rows:
        assert 'character/bin__/prefab/'+r.folder+'/'+r.name+'.prefab' in payload
    for p in payload:
        if p.endswith('.pac'): assert p.replace('/model/','/modelproperty/').replace('.pac','.pac_xml') in payload
    files=[]
    for path,data in sorted(payload.items()):
        group=Path(index[path]['paz_file']).parent.name if path in index else Path(index[TABLE]['paz_file']).parent.name
        files.append(dict(path=path,package_group=group,format=Path(path).suffix[1:],size=len(data),sha256=sha(data)))
    description='三位主角的比吉奥内改为固定霜降诅咒头盔外观；NPC无专用标记时使用原版。原版条件换装方案，待游戏验收。'
    manifest=dict(format='v1',schema_version=1,kind='mesh_loose_mod',game='Crimson Desert',name='比吉奥内模型替换',version=VERSION,
        description=description,files_root='files',files_dir='files',manager_targets=['dmm'],new_paths=PREFIXES,
        game_build='1.0.0.2850',file_count=len(files),files=files)
    readme='''比吉奥内模型替换 0.2.0 — 三位主角条件替换版（待游戏验收）

三位可操控角色佩戴比吉奥内时，使用冻结的霜降诅咒头盔（Frostcursed Plate Helm）外观、染色与材质。背包图标替换，原物品名称、说明与属性保留。
此版使用原版预制体登记和条件换装流程，无ASI/INI。只向三位角色的外观配置加入不含任何组件的专用标记；没有标记的NPC继续使用原版头盔。原版头盔模型、材质和预制体均不覆盖。

安装：在DMM先禁用旧0.1.0，再导入并启用本ZIP，按DMM流程重新挂载，完整重启游戏。仅刷新画面不能清除旧版资源缓存。
不要与覆盖partprefabtable.pappt、头盔条件表或相同角色appearance配置的Mod同时挂载。本包有新增资源路径，DMM必须支持manifest的new_paths；如管理器报告新增文件挂载失败，请停止启用并反馈，勿手动覆盖游戏资源。
卸载：在DMM禁用并重新挂载，重启游戏；原角色配置和原条件表随之恢复。

本地验证：原15560条预制体记录和2629条分组全部保留，新增40条（39头盔+1空标记）；39条头盔替换分支均要求标记匹配。修改6份主角外观配置及9个图标，无游戏目录写入。
仍需游戏实测：三位角色普通佩戴、反复换装/卸下、切换角色、读档、背包预览、NPC对照、固定染色效果以及特殊使用。
使用演出：主角读取记忆的开始、持续和结束动作也属于替换目标，保留原动作流程，头盔由原版条件换装提供。逐个动作和三位角色的画面仍需安装后验收。
NPC记忆场景：已核对唯一直接引用独立头盔预制体的记忆场景，头盔附着在NPC学者的左手，未附着主角；按NPC保持原版的要求保留该资源。这不属于跳过主角的使用演出。
背包图标沿用静态图标替换，因此其他界面使用同一图标时也会显示新图标，不改变NPC实际佩戴的模型。
构建成功不等于游戏验收通过。
'''
    metadata={'manifest.json':json_bytes(manifest),'modinfo.json':json_bytes(dict(name=manifest['name'],version=VERSION,description=description)),'使用说明.txt':readme.encode('utf-8-sig')}
    destination=ROOT/('build/resource-'+VERSION);entries={}
    for path,data in {**{'files/'+p:b for p,b in payload.items()},**metadata}.items():
        dest=(destination/path).resolve();assert dest.is_relative_to(destination.resolve())
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);entries[path]=sha(data)
    report=dict(name=manifest['name'],version=VERSION,status='local_structure_checks_passed_game_acceptance_pending',game_files_written=False,
        entries=entries,new_path_prefixes=PREFIXES,new_resource_paths=sorted(new_paths),
        coverage=dict(private_models=2,private_materials=2,private_prefabs=40,protagonist_appearances=6,conditions=39,icons=9),
        preserved_original_rows=15560,preserved_original_groups=2629,global_model_overrides=0,
        table_source_sha256=sha(table),mapping=inserted,marker=MARKER,preserved_npc_sequence_paths=unmapped,
        sequence_owner_proof_sha256=sha((ROOT/'research/player-only/SEQUENCE-OWNER.json').read_bytes()))
    (destination/'BUILD.json').write_bytes(json_bytes(report))
    print('Native player-only baseline ready: 61 resources; 39 conditional swaps; NPC memory helmet preserved')

if __name__=='__main__': main()
