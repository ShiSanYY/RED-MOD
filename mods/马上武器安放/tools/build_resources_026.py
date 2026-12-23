"""Align two action durations to their native donor; retain all payloads/actions."""
from pathlib import Path
import importlib.util,hashlib,json,shutil,struct,sys,zipfile
M=Path(__file__).resolve().parents[1];O=M/'build/0.2.6/Resources'
assert not (O.parent/'SEALED.json').exists()
sp=importlib.util.spec_from_file_location('res022',M/'tools/build_handoff_resources_022.py');ref=importlib.util.module_from_spec(sp);sp.loader.exec_module(ref)
layout=ref.layout;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
shutil.copytree(M/'build/0.2.5/Resources',O,dirs_exist_ok=True)
manifest=json.loads((O/'manifest.json').read_text('utf8'));changes=[]
for target,index,donor,donor_index in [('ride_upper',58,'ride_upper',55),('ride_weapon_twohandsword_upper',2,'ride_weapon_upper',23)]:
    path=f'actionchart/bin__/upperaction/1_pc/1_phm/{target}.paac';dest=O/'files'/path
    data=dest.read_bytes();a,t,b,*tail=layout.read_layout(data)
    donor_data=next((M/'research/extracted').rglob(donor+'.paac')).read_bytes();da,dt,*_=layout.read_layout(donor_data)
    assert '_lswd_' in t[1][a[index].clip_index] and '_swd_' in dt[1][da[donor_index].clip_index]
    duration=da[donor_index].duration;assert 1<duration<a[index].duration<3
    reader=layout.Reader(data);reader.value('I');header_at=None
    for i in range(len(a)):
        at=reader.pos;h=reader.take(156);reader.take(struct.unpack_from('<I',h,140)[0]);reader.array(1);reader.array(2);reader.timed();assert reader.value('B')==0
        if i==index:header_at=at
    updated=bytearray(data);struct.pack_into('<f',updated,header_at+4,duration);allowed=set(range(header_at+4,header_at+8));retimed=[]
    for event,offset in zip(a[index].events,ref.event_offsets(data)[index]):
        if event.begin>=duration:
            kind=struct.unpack_from('<H',b,event.word_offset*4)[0]
            # Factory 47bf50[65] -> 4701f0 -> vtable 54763d0,
            # RTTI ClientFrameEventSoundEvent; retain the late sound before exit.
            assert kind==65 and event.end==-1
            end_time=duration-1/30
            struct.pack_into('<f',updated,offset,end_time);allowed.update(range(offset,offset+4))
            retimed.append({'type':kind,'old':event.begin,'new':end_time})
    na,nt,nb,*ntail=layout.read_layout(updated)
    assert a[:index]==na[:index] and a[index+1:]==na[index+1:] and t==nt and bytes(b)==bytes(nb) and tail==ntail
    assert len(data)==len(updated) and {i for i,(x,y) in enumerate(zip(data,updated)) if x!=y}<=allowed
    assert all(0<=e.begin<duration for e in na[index].events)
    assert [e.begin for e in na[index].events]==sorted(e.begin for e in na[index].events)
    dest.write_bytes(updated);changes.append({'path':path,'action':index,'duration_before':a[index].duration,'duration_after':duration,'retimed':retimed,'changed_offsets':sorted(i for i,(x,y) in enumerate(zip(data,updated)) if x!=y)})
for row in manifest['files']:
    p=O/'files'/row['path'];row['sha256']=sha(p);row['size']=p.stat().st_size
manifest['version']='0.2.6';(O/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
paths={r['path'].lower() for r in manifest['files']}
for archive in (M.parents[1]/'mods').glob('*/dist/*.zip'):
    with zipfile.ZipFile(archive) as z:assert not paths.intersection(n.split('files/',1)[-1].lower() for n in z.namelist() if 'files/' in n)
report={'files':manifest['files'],'changes':changes,'all_other_actions_and_payloads_identical':True,'current_release_collisions':[],
        'animation_blend_changed':False,'gameplay_verified':False,'timing_hypothesis':'Remove excess action tail; endpoint posture blending remains to evaluate in game.'}
(M/'research/refinement-0.2.6/RESOURCE-PATCH.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS two donor durations, one late sound before end, all other actions/payloads identical, event boundaries and four hashes')
