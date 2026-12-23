"""Offline release acceptance. Does not imply game acceptance or deploy anything."""
import sys,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from build_resource_mod import ROOT,load,sha,json_bytes,decode_prefab_binary,walk_is_determined
from build_player_mod import TABLE,CONDITIONS,MARKER,VERSION,xml
from pappt import parse,encode

def main():
    base=ROOT/('build/resource-'+VERSION);report=load(base/'BUILD.json')
    files={n[6:]: (base/n).read_bytes() for n in report['entries'] if n.startswith('files/')}
    for n,h in report['entries'].items():assert sha((base/n).read_bytes())==h
    originals=ROOT/'research/assets'
    old_rows,old_groups=parse((originals/TABLE).read_bytes());rows,groups=parse(files[TABLE])
    assert rows[:len(old_rows)]==old_rows and groups==old_groups and len(rows)==15600
    assert encode(old_rows,groups)==(originals/TABLE).read_bytes()
    names={r.name:r for r in rows};assert len(names)==len(rows)
    current=xml(files[CONDITIONS]);old=xml((originals/CONDITIONS).read_bytes())
    old_conditions={c.get('SourcePartPrefab'):c for c in old.findall('Condition')}
    conditions={c.get('SourcePartPrefab'):c for c in current.findall('Condition')}
    def structure(n):return n.tag,tuple(sorted(n.attrib.items())),tuple(structure(c) for c in n)
    # Simulate all original branch predicates false/true in turn, with/without marker.
    scenarios=0
    for src,dst in report['mapping']:
        assert src in names and dst in names
        now=conditions[src];first=now[0]
        assert first.attrib==dict(Type='Match',TargetPartPrefab=dst,MatchPartPrefab=MARKER,WholeWord='True')
        before=list(old_conditions[src]) if src in old_conditions else []
        assert [structure(x) for x in list(now)[1:]]==[structure(x) for x in before]
        for selected in range(-1,len(before)):
            original_result=src if selected<0 else before[selected].get('TargetPartPrefab',src)
            # Original branches unchanged when there is no exact marker.
            for marker in ('', 'npc', MARKER+'_npc', MARKER):
                result=src
                for index,branch in enumerate(now):
                    if branch.get('MatchPartPrefab')==MARKER:
                        matched=(marker==branch.get('MatchPartPrefab')) if branch.get('WholeWord')=='True' else branch.get('MatchPartPrefab') in marker
                    else: matched=(index-1==selected)
                    if matched:
                        result=branch.get('TargetPartPrefab',src);break
                assert result==(dst if marker==MARKER else original_result)
                scenarios+=1
    for src,node in old_conditions.items():
        if src not in dict(report['mapping']): assert structure(conditions[src])==structure(node)
    appearances=[p for p in files if p.startswith('character/appearance/')]
    expected=load(ROOT/'research/player-only/SCOPE-VALIDATION.json')['appearance_paths']
    assert set(appearances)==set(expected) and len(appearances)==6
    for p in appearances:
        tree=ET.fromstring(files[p]);before=ET.fromstring((originals/p).read_bytes())
        marker=tree.findall('./Armor/Prefab[@Name="'+MARKER+'"]');assert len(marker)==1
        tree.find('Armor').remove(marker[0]);assert structure(tree)==structure(before)
    for p,b in files.items():
        if p.endswith('.prefab'):
            assert p.startswith('character/bin__/prefab/bijiaoneitihuan/')
            assert walk_is_determined(b);doc=decode_prefab_binary(b)
            if Path(p).stem==MARKER:assert not doc.objects and not list(doc.all_strings())
            else:
                assert len(doc.objects)==2 and all(o.component_type=='SkinnedMeshComponent' for o in doc.objects)
                for s in doc.resource_strings():
                    if s.text.endswith('.pac'):assert s.text in files
        if p.endswith('.pac_xml'):ET.fromstring('<root>'+b.decode('utf-8-sig')+'</root>')
        if p.endswith('.pac'):assert b.startswith(b'PAR ')
        if p.endswith('.dds'):assert b.startswith(b'DDS ')
    for r in rows[len(old_rows):]:
        p='character/bin__/prefab/'+r.folder+'/'+r.name+'.prefab'
        assert p in files
        assert tuple(o.name for o in decode_prefab_binary(files[p]).objects)==tuple(x[0] for x in r.parts)
    # All malformed/truncated inputs must fail rather than producing a partial table.
    rejected=0
    original=(originals/TABLE).read_bytes()
    for bad in (original[:-1],b'\1'+original[1:],original[:14],original+b'\0'):
        try:parse(bad)
        except (ValueError,UnicodeError):rejected+=1
    assert rejected==4
    package_status='not_requested'
    package_sha=None
    if '--zip' in sys.argv:
        path=ROOT/'dist'/f'比吉奥内模型替换-{VERSION}-2850-DMM.zip'
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None and set(z.namelist())==set(report['entries'])
            for n,h in report['entries'].items():assert sha(z.read(n))==h
        package_sha=sha(path.read_bytes())
        assert path.with_suffix('.zip.sha256').read_text('utf-8').split()[0]==package_sha
        package_status='crc_and_all_hashes_passed'
    result=dict(status='offline_checks_passed_game_acceptance_pending',game_files_written=False,
        resource_files=len(files),original_rows_preserved=len(old_rows),original_groups_preserved=len(old_groups),
        npc_branch_preservation_cases=scenarios,protagonist_appearances=6,conditional_replacements=39,
        malformed_tables_rejected=rejected,package_status=package_status,package_sha256=package_sha,
        baseline_sha256=sha((base/'BUILD.json').read_bytes()),
        preserved_npc_sequence_paths=report['preserved_npc_sequence_paths'])
    assert sha((ROOT/'research/player-only/SEQUENCE-OWNER.json').read_bytes())==report['sequence_owner_proof_sha256']
    (ROOT/'research/player-only/NATIVE-VALIDATION.json').write_bytes(json_bytes(result))
    print('Native conditional resources verified:',len(files),'files;',scenarios,'branch-preservation cases;',package_status)

if __name__=='__main__':main()
