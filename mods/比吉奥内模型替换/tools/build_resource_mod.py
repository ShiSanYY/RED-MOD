"""Build an existing-path-only visual replacement; never deploy into the game.

Prefab grammar and relocation helpers: CDMW-Full, MIT, pinned vendor sources.
Our name-record editor is limited to the fully decoded source helmet prefab.
"""
import sys,json,struct,hashlib,shutil,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'build/vendor'))
from cdmw.core.prefab_binary import decode_prefab_binary,walk_is_determined

def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def json_bytes(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode('utf-8')

def rename_components(data,names):
    doc=decode_prefab_binary(data)
    if not walk_is_determined(data):raise ValueError('Ambiguous prefab grammar')
    edits=[]
    for obj in doc.objects:
        old=obj.name;new=names.get(old,old)
        if old==new:continue
        encoded=struct.pack('<I',len(old))+old.encode()
        positions=[m.start() for m in re.finditer(re.escape(encoded),data)]
        if len(positions)!=1:raise ValueError('Ambiguous component name record')
        at=positions[0]
        # Exact single-name pointee: self ptr, u16 zero, u16 count=1, u16 zero, string.
        if data[at-6:at]!=b'\0\0\1\0\0\0' or struct.unpack_from('<I',data,at-10)[0]!=at-6:
            raise ValueError('Unsupported name record')
        if not obj.offset<at:raise ValueError('Name outside component group')
        edits.append((at,at+len(encoded),struct.pack('<I',len(new))+new.encode(),len(new)-len(old)))
    output=_rebuild(data,doc,edits)
    rebuilt=decode_prefab_binary(output)
    assert [o.name for o in rebuilt.objects]==[names.get(o.name,o.name) for o in doc.objects]
    assert [o.component_type for o in rebuilt.objects]==[o.component_type for o in doc.objects]
    assert [(s.text) for s in rebuilt.all_strings()]==[(s.text) for s in doc.all_strings()]
    return output

def _rebuild(data,doc,edits):
    edits.sort()
    known_fields=dict(doc.pointee_length_fields)
    for ptr in doc.pointers:
        if ptr.site in known_fields:continue
        # The source helmet's component-name records have no trailing length.
        at=ptr.target+6
        assert data[ptr.target:at]==b'\0\0\1\0\0\0'
        length=struct.unpack_from('<I',data,at)[0]
        assert data[at+4:at+4+length].decode() in [o.name for o in doc.objects]
    def shift(x):return x+sum(delta for a,b,c,delta in edits if b<=x)
    output=bytearray();pos=0
    for a,b,rep,delta in edits:output+=data[pos:a]+rep;pos=b
    output+=data[pos:]
    for ptr in doc.pointers:
        moved=shift(ptr.site);struct.pack_into('<I',output,moved,moved+4)
    for site,field in doc.pointee_length_fields:
        struct.pack_into('<I',output,shift(field),shift(field)-shift(site+4))
    delta=len(output)-len(data);header=doc.blob_offset-28
    struct.pack_into('<I',output,header+4,len(output));struct.pack_into('<I',output,header+24,doc.blob_length+delta)
    rebuilt=decode_prefab_binary(bytes(output))
    if not walk_is_determined(bytes(output)):raise ValueError('Renamed prefab did not decode')
    return bytes(output)

def rewrite_paths(data,replacements):
    doc=decode_prefab_binary(data);assert walk_is_determined(data)
    edits=[]
    for s in doc.all_strings():
        if s.text not in replacements:continue
        old=s.text.encode();new=replacements[s.text].encode();at=s.offset
        assert data[at:at+4+len(old)]==struct.pack('<I',len(old))+old
        edits.append((at,at+4+len(old),struct.pack('<I',len(new))+new,len(new)-len(old)))
    assert len(edits)==len(replacements)
    output=_rebuild(data,doc,edits);final=decode_prefab_binary(output)
    assert [s.text for s in final.all_strings()]==[replacements.get(s.text,s.text) for s in doc.all_strings()]
    assert [o.name for o in final.objects]==[o.name for o in doc.objects]
    return output

def main():
    frozen=ROOT/'build/frozen-input';snap=load(frozen/'snapshot.json')
    materials=ROOT/'build/fixed-materials';mat_build=load(materials/'BUILD.json')
    for n,h in mat_build['files'].items():assert sha((materials/n).read_bytes())==h
    asset={Path(x['path']).suffix:[] for x in snap['assets']}
    for a in snap['assets']:
        b=(frozen/'assets'/a['path']).read_bytes();assert sha(b)==a['sha256'];asset[Path(a['path']).suffix].append((a['path'],b))
    main_model=next(x for x in asset['.pac'] if x[0].endswith('_0003.pac'))
    acc_model=next(x for x in asset['.pac'] if x[0].endswith('_0003_01.pac'))
    source_prefab=asset['.prefab'][0][1];icon=asset['.dds'][0][1]
    rows=load(ROOT/'research/target-resources.json');index={e['path']:e for e in rows}
    model_paths={e['path'] for e in rows if e['path'].endswith('.pac')}
    assert len(model_paths)==49
    payload={};proof=[]
    for path in sorted(model_paths):
        source=acc_model if '_sub01.pac' in path else main_model
        payload[path]=source[1]
        material=path.replace('/model/','/modelproperty/').removesuffix('.pac')+'.pac_xml'
        assert material in index
        payload[material]=(materials/(Path(source[0]).stem+'.pac_xml')).read_bytes()
    for path,e in sorted(index.items()):
        if not path.endswith('.prefab'):continue
        original=(ROOT/'research/assets'/path).read_bytes();doc=decode_prefab_binary(original)
        if not walk_is_determined(original) or any(o.component_type!='SkinnedMeshComponent' for o in doc.objects):
            raise ValueError('Target contains unhandled nonvisual components')
        refs=[s.text for s in doc.resource_strings() if s.text.endswith('.pac')]
        assert len(refs) in (1,2) and all(p in model_paths for p in refs)
        # Sequence prefab has one original component; add the source helmet chain.
        # Existing external component names remain intact for original callers.
        name_map={'CD_Helm':doc.objects[0].name,'CD_Helm_Acc':doc.objects[1].name if len(doc.objects)>1 else 'CD_Helm_Acc'}
        renamed=rename_components(source_prefab,name_map)
        assert rename_components(renamed,{v:k for k,v in name_map.items()})==source_prefab
        belt=refs[1] if len(refs)>1 else 'character/model/1_pc/1_phm/armor/13_hel/cd_phm_00_hel_00_0354_sub01.pac'
        assert belt in model_paths
        replacements={main_model[0]:refs[0],acc_model[0]:belt}
        rewritten=rewrite_paths(renamed,replacements)
        assert rewrite_paths(rewritten,{v:k for k,v in replacements.items()})==renamed
        # Preserve original serialized asset identity (v4's two u32 identifiers).
        assert original[:6]==source_prefab[:6] and original[2:4]==b'\4\0'
        data=rewritten[:6]+original[6:14]+rewritten[14:]
        final=decode_prefab_binary(data);assert walk_is_determined(data)
        assert [s.text for s in final.resource_strings() if s.text.endswith('.pac')]==[refs[0],belt]
        payload[path]=data
        proof.append(dict(path=path,original_sha256=sha(original),output_sha256=sha(data),component_names=[o.name for o in final.objects],model_paths=[refs[0],belt],roundtrip=True))
    for path in index:
        if path.startswith('ui/texture/icon/itemicon_prefab_') and path.endswith('.dds'):payload[path]=icon
    assert len(proof)==40 and len(payload)==147
    assert all(p in index for p in payload),'No new game paths allowed'
    assert not any('skullknight' in p or 'staticinfo' in p for p in payload),'Do not alter source equipment or item data'
    for target in snap['target_candidates']:
        for prefab in target['prefabs']:assert any(Path(p).stem==prefab for p in payload)
        assert any(Path(p).stem.lower()==target['icon'].lower() for p in payload)
    destination=ROOT/'build/resource-0.1.0';destination.mkdir(parents=True,exist_ok=True)
    entries={}
    for p,b in payload.items():
        dest=(destination/'files'/p).resolve();assert dest.is_relative_to(destination.resolve())
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);entries['files/'+p]=sha(b)
    files=[dict(path=p,package_group=Path(index[p]['paz_file']).parent.name,format=Path(p).suffix[1:],sha256=sha(b),size=len(b)) for p,b in sorted(payload.items())]
    description='固定替换比吉奥内系列头盔外观、当前染色材质与背包图标；名称、说明与属性保留。0.1.0待游戏验收。'
    manifest=dict(format='v1',schema_version=1,kind='mesh_loose_mod',game='Crimson Desert',name='比吉奥内模型替换',version='0.1.0',description=description,files_root='files',files_dir='files',manager_targets=['dmm'],new_paths=[],game_build='1.0.0.2850',file_count=len(files),files=files)
    readme='比吉奥内模型替换 0.1.0（待游戏验收）\n\n固定采用已记录的骷髅骑士头盔及其染色材质，替换比吉奥内系列外观及图标，名称、说明和属性保留。\n这是资源替换包，无ASI或INI；BiJiAoNeiTiHuan为项目标识。\n\n安装：在DMM导入本ZIP，启用并按管理器流程挂载，随后重启游戏。不要与其他替换相同比吉奥内资源的Mod同时启用。\n撤销：在DMM禁用本Mod并重新挂载，随后重启游戏。\n\n本地已核对49个模型、对应材质、40个预制体与9个图标，所有输出使用已有游戏资源路径。未修改物品数据、剧情或存档；助手未部署游戏目录。\n待实测：普通装备、背包预览/图标、比吉奥内的特殊使用、剧情与任务物品、其他角色和远近显示。资源覆盖不等于所有场景效果已验收，尤其特殊演出对骨骼/部件运动的兼容性需确认。\n'
    metadata={'manifest.json':json_bytes(manifest),'modinfo.json':json_bytes(dict(name=manifest['name'],version='0.1.0',author='Local project',description=description)),'使用说明.txt':readme.encode('utf-8-sig')}
    for p,b in metadata.items():(destination/p).write_bytes(b);entries[p]=sha(b)
    build=dict(name=manifest['name'],version='0.1.0',status='local_structure_checks_passed_game_acceptance_pending',game_files_written=False,entries=entries,coverage=dict(models=49,materials=49,prefabs=40,icons=9),prefab_proof=proof,material_build_sha256=sha((materials/'BUILD.json').read_bytes()),source_capture_sha256=snap['capture_sha256'])
    (destination/'BUILD.json').write_bytes(json_bytes(build))
    print(json.dumps(build['coverage']),'; 40 prefab edits round-tripped; package input ready')

if __name__=='__main__':main()
