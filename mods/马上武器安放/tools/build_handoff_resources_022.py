"""Patch only two mounted secondary-sword actions in verified 2850 copies."""
from pathlib import Path
import hashlib
import importlib.util
import json
import struct
import sys
import zipfile

MOD=Path(__file__).resolve().parents[1]
ROOT=MOD.parents[1]
OUT=MOD/'build/0.2.2/Resources'
sha=lambda data:hashlib.sha256(data).hexdigest()
spec=importlib.util.spec_from_file_location('mounted_layout',MOD/'research/public/CDMW-Full/tools/placement_studio/paac_layout.py')
layout=importlib.util.module_from_spec(spec);sys.modules[spec.name]=layout;spec.loader.exec_module(layout)

def event_offsets(data):
    reader=layout.Reader(data); result=[]
    for _ in range(reader.value('I')):
        header=reader.take(156)
        reader.take(struct.unpack_from('<I',header,140)[0])
        reader.array(1);reader.array(2)
        count=reader.value('B');result.append([reader.pos+i*20 for i in range(count)])
        reader.take(count*20)
        assert reader.value('B')==0
    return result

def patch(data,index,clip,hand_time,old_time,active_offset,disabled_offset):
    actions,tables,blob,*_=layout.read_layout(data)
    action=actions[index];assert tables[1][action.clip_index]==clip
    active=bytes(blob[active_offset:active_offset+48])
    disabled=bytes(blob[disabled_offset:disabled_offset+48])
    assert len(active)==len(disabled)==48
    assert struct.unpack_from('<H',active)[0]==101 and active[8]==6
    assert struct.unpack_from('<H',disabled)[0]==101 and disabled[8]==0
    assert active[9:28]==disabled[9:28] and active[40:]==disabled[40:]
    # Type 101 factory -> ClientFrameEventLimbIK, 0 clears matching limb keys.
    # Reuse this exact action's native release payload; do not edit shared blobs.
    updated=bytearray(data);allowed=set();changes=[]
    for ref,offset in zip(action.events,event_offsets(data)[index]):
        payload=bytes(blob[ref.word_offset*4:ref.word_offset*4+28])
        if ref.word_offset*4==active_offset:
            struct.pack_into('<I',updated,offset+8,disabled_offset//4)
            allowed.update(range(offset+8,offset+12));changes.append('use_native_limb_release')
        if struct.unpack_from('<H',payload)[0]==60 and abs(ref.begin-old_time)<1e-5:
            struct.pack_into('<f',updated,offset,hand_time)
            allowed.update(range(offset,offset+4));changes.append('socket_time')
    assert sorted(changes)==['socket_time','use_native_limb_release']
    # References are time ordered. Keep the original order for equal timestamps
    # so all-parts reset still precedes the explicit secondary hand assignment.
    slots=event_offsets(data)[index]
    refs=[bytes(updated[o:o+20]) for o in slots]
    refs.sort(key=lambda raw:struct.unpack_from('<f',raw)[0])
    for sequence,(offset,raw) in enumerate(zip(slots,refs)):
        updated[offset:offset+20]=raw
        struct.pack_into('<I',updated,offset+12,sequence)
        allowed.update(range(offset,offset+20))
    actual={i for i,(a,b) in enumerate(zip(data,updated)) if a!=b}
    assert actual and actual<=allowed and len(data)==len(updated)
    new_actions,new_tables,new_blob,*new_tail=layout.read_layout(updated)
    assert tables==new_tables and bytes(blob)==bytes(new_blob)
    assert actions[:index]==new_actions[:index] and actions[index+1:]==new_actions[index+1:]
    assert new_tail==list(layout.read_layout(data)[3:])
    assert [r.begin for r in new_actions[index].events]==sorted(r.begin for r in new_actions[index].events)
    expected=[]
    for ref in action.events:
        payload=bytes(blob[ref.word_offset*4:ref.word_offset*4+28])
        time=hand_time if struct.unpack_from('<H',payload)[0]==60 and abs(ref.begin-old_time)<1e-5 else ref.begin
        word=disabled_offset//4 if ref.word_offset*4==active_offset else ref.word_offset
        expected.append((time,ref.end,word,ref.condition))
    observed=[(r.begin,r.end,r.word_offset,r.condition) for r in new_actions[index].events]
    assert sorted(expected)==sorted(observed)
    return bytes(updated),sorted(actual)

def main():
    proof=json.loads((MOD/'research/placement-0.2.2/EVENT-101-PROOF.json').read_text())
    assert proof['static_verified'] and proof['opcode']==101 and proof['rtti']=='ClientFrameEventLimbIK'
    assert proof['game_sha256']=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
    old=MOD/'build/0.2.1/Resources'
    manifest=json.loads((old/'manifest.json').read_text('utf8'))
    entries=[]
    for row in manifest['files']:
        data=(old/'files'/row['path']).read_bytes();assert sha(data)==row['sha256']
        dest=OUT/'files'/row['path'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        entries.append(row)
    extraction=json.loads((MOD/'research/animation-extraction.json').read_text())
    report=[]
    plans=[('ride_weapon_twohandsword_upper',2,'out',0.,.7666667103767395,0x270,0x2a0),
           ('ride_upper',58,'in',1.100000023841858,1.6666667461395264,0x9b4,0x190)]
    for name,index,action,new_time,old_time,active,disabled in plans:
        path=f'actionchart/bin__/upperaction/1_pc/1_phm/{name}.paac'
        source=next((MOD/'research/extracted').rglob(name+'.paac'))
        data=source.read_bytes()
        evidence=extraction[path]
        assert sha(data)==evidence['decoded_sha256'],evidence
        clip=f'1_pc/1_phm/00_riding/cd_prh_lswd_01_01_nor_std_weapon_{action}_00.paa'
        patched,offsets=patch(data,index,clip,new_time,old_time,active,disabled)
        dest=OUT/'files'/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(patched)
        entries.append({'path':path,'package_group':'0010','format':'paac','size':len(patched),'sha256':sha(patched)})
        report.append({'path':path,'action':index,'original_sha256':sha(data),'output_sha256':sha(patched),
                       'changed_byte_offsets':offsets,'socket_seconds_before':old_time,'socket_seconds_after':new_time,
                       'limb_action':'reuse exact native release payload; active hand-target pull removed',
                       'all_other_actions_identical':True,'length_and_shared_payloads_unchanged':True})
    paths={r['path'].lower() for r in entries}
    for p in (ROOT/'mods').glob('*/dist/*.zip'):
        with zipfile.ZipFile(p) as z:
            assert not paths.intersection(n.split('files/',1)[-1].lower() for n in z.namelist() if 'files/' in n),p
    manifest.update(version='0.2.2',file_count=len(entries),files=entries,
                    description='克里夫骑乘副剑腰间拔收：同步两处挂点时机，解除两段旧动作的手臂追踪。')
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    (MOD/'research/placement-0.2.2/RESOURCE-PATCH.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('PASS two action-local reference edits, all other actions/payloads identical; four resource hashes and current package collisions')

if __name__=='__main__':main()
