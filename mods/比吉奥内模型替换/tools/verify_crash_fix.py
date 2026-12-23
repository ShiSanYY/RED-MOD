"""Regression for the DMM 2.8.0 mount behaviour observed in the failed install."""
import sys,zipfile,collections,xml.etree.ElementTree as ET
from build_resource_mod import ROOT,load,sha,json_bytes,decode_prefab_binary,walk_is_determined
from build_player_mod import TABLE,CONDITIONS,xml
from build_crash_fix import VERSION,RULES,MARKER,SUFFIX
from pappt import parse,encode

def main():
    out=ROOT/('build/resource-'+VERSION);build=load(out/'BUILD.json')
    data={n:(out/n).read_bytes() for n in build['entries']}
    assert all(sha(b)==build['entries'][n] for n,b in data.items())
    logical={p:data['files/'+a] for a,p in build['routing'].items()}
    assert len(logical)==61
    originals=ROOT/'research/assets'
    original_xml=(originals/CONDITIONS).read_bytes()
    bad=(ROOT/'build/resource-0.2.0/files'/CONDITIONS).read_bytes()
    def keys(payload):
        return [n.get('SourcePartPrefab') or n.get('SourcePartPrefabPostfix') for n in xml(payload)
                if n.tag in ('Condition','PostfixCondition')]
    def duplicates(paths):return [k for k,n in collections.Counter(k for p in paths for k in keys(p)).items() if n>1]
    # Reproduce the exact launcher failure when DMM appends the old full XML.
    duplicate=duplicates([original_xml,bad]);assert 'cd_phm_00_hel_0047_05_index01_i' in duplicate
    native=[p.read_bytes() for p in (originals/'character/descriptors/conditionalpartprefab').glob('*.xml')]
    new=logical[RULES];assert not duplicates(native+[new])
    assert CONDITIONS not in logical and set(keys(new))=={MARKER,SUFFIX}
    rules=xml(new);source=rules.find('Condition');postfix=rules.find('PostfixCondition')
    assert source.get('SourcePartPrefab')==MARKER and len(source)==39
    assert postfix.attrib=={'Type':'Hide','SourcePartPrefabPostfix':SUFFIX}
    assert len({n.get('MatchPartPrefab') for n in source})==39
    hidden={n.get('PartName') for n in postfix};assert hidden==set(build['hide_parts'])
    oldrows,oldgroups=parse((originals/TABLE).read_bytes());rows,groups=parse(logical[TABLE])
    assert rows[:len(oldrows)]==oldrows and groups==oldgroups and len(rows)==15600
    assert encode(rows[:len(oldrows)],groups)==(originals/TABLE).read_bytes()
    registered={r.name:r for r in rows};assert len(registered)==len(rows)
    for name,target in build['mapping']:
        rule=next(n for n in source if n.get('MatchPartPrefab')==name)
        assert rule.attrib==dict(Type='Match',TargetPartPrefab=target,MatchPartPrefab=name,WholeWord='True')
        assert target.endswith(SUFFIX) and name!=MARKER and not name.endswith(SUFFIX)
        assert {n for n,f in registered[name].parts}<=hidden
        assert {n for n,f in registered[target].parts}.isdisjoint(hidden)
    for row in rows[len(oldrows):]:
        path='character/bin__/prefab/'+row.folder+'/'+row.name+'.prefab'
        b=logical[path];assert walk_is_determined(b)
        doc=decode_prefab_binary(b)
        assert tuple(o.name for o in doc.objects)==tuple(n for n,f in row.parts)
        if row.name==MARKER:assert not doc.objects and not list(doc.all_strings())
        else:
            assert {o.name for o in doc.objects}=={'BJ_Helm','BJ_Helm_Acc'}
            for s in doc.resource_strings():
                if s.text.endswith('.pac'):assert s.text in logical
    # Match the physical group-prefix route documented by the DMM warning.
    pac=[a for a in build['routing'] if a.endswith('.pac')]
    assert len(pac)==2 and all(a.startswith('0009/character/model/bijiaoneitihuan/') for a in pac)
    for a in pac:
        p=build['routing'][a];assert p==a[5:] and logical[p].startswith(b'PAR ')
        assert p.replace('/model/','/modelproperty/').replace('.pac','.pac_xml') in logical
    player_files=[p for p in logical if p.startswith('character/appearance/')]
    assert set(player_files)==set(load(ROOT/'research/player-only/SCOPE-VALIDATION.json')['appearance_paths'])
    for p in player_files:
        assert ET.fromstring(logical[p]).find('./Armor/Prefab[@Name="'+MARKER+'"]') is not None
    # Three player marker states and an NPC lacking it: equip, switch, remove.
    simulations=0
    for actor in ('kliff','damiane','oongka','npc'):
        for equipped in (None,*dict(build['mapping'])):
            active=None
            if actor!='npc':
                for r in source:
                    if equipped==r.get('MatchPartPrefab'):active=r.get('TargetPartPrefab');break
            assert active==(dict(build['mapping']).get(equipped) if actor!='npc' else None)
            hide_active=bool(active and active.endswith(postfix.get('SourcePartPrefabPostfix')))
            assert hide_active==(actor!='npc' and equipped is not None)
            simulations+=1
    package=None
    if '--zip' in sys.argv:
        path=ROOT/'dist'/f'比吉奥内模型替换-{VERSION}-2850-DMM.zip'
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None and set(z.namelist())==set(data)
            assert all(z.read(n)==b for n,b in data.items())
        package=sha(path.read_bytes());assert path.with_suffix('.zip.sha256').read_text('utf-8').split()[0]==package
    result=dict(status='local_regression_passed_game_acceptance_pending',game_files_written=False,
        reproduced_old_duplicate=duplicate[0],new_duplicate_keys=0,original_records_preserved=len(oldrows),original_groups_preserved=len(groups),
        group_routed_pac=2,actor_equip_cases=simulations,package_sha256=package,
        baseline_sha256=sha((out/'BUILD.json').read_bytes()),
        limitation='Offline checks reproduce the reported loader error and check intended mount routing; no new in-game run performed.')
    (ROOT/'research/crash-0.2.0/FIX-VALIDATION.json').write_bytes(json_bytes(result))
    print('0.2.1 regression passed: old duplicate reproduced, new rules unique, 2 explicit PAC routes,',simulations,'actor/equip cases; ZIP',bool(package))

if __name__=='__main__':main()
