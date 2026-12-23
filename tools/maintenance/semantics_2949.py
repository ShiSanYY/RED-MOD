"""Independent native/resource gates, including historical regression rejection."""
from audit_2949 import *
import pefile,re,struct
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
sys.path.insert(0,str(ROOT/'mods/冥想功能/tools'))
from match_action_name_hashes import name_hash
sys.path.insert(0,str(ROOT/'mods/劲法颜色调整/tools'))
from inspect_sequences import header
from validate_2944_semantics import check_guard,check_ordinal

def main():
    assert sha(NEW.read_bytes())==NEW_HASH
    p=pefile.PE(str(NEW),fast_load=True);md=Cs(CS_ARCH_X86,CS_MODE_64)
    d=json.loads((OUT/'relocation-evidence.json').read_text('utf8'))
    def relocated(a):return int(d[hex(a)]['new'],16)
    def ins(a,n):return [(i.mnemonic,i.op_str) for i in md.disasm(p.get_data(relocated(a),n),relocated(a))]
    med=ROOT/'mods/冥想功能';src=med/'src/game-2949'
    assert ('mov','rdx, qword ptr [rax + 0x1b8]') in ins(0x2c7beec,0x49)
    ctor=ins(0x10c7bded,0x57)
    assert ('lea','rdx, [rbx + 0x4f0]') in ctor
    assert ('mov','qword ptr [rdx + 0x10], r8') in ctor and ('mov','qword ptr [rdx + 0x50], r8') in ctor
    assert ('mov','qword ptr [r15 + 0x60], rdi') in ins(0x3dc907f,4)
    assert p.get_data(relocated(0x28fb845),18).hex()=='488b4168488b88a00100004881c1f0040000'
    # Constructor stores a RIP-relative address resolving to Environment's RTTI vtable.
    at=relocated(0x3b3e1aa);raw=p.get_data(at,10)
    assert raw[:3]==bytes.fromhex('488d05') and raw[7:]==bytes.fromhex('488907')
    assert at+7+struct.unpack('<i',raw[3:7])[0]==0x5d206a0
    runtime=(src/'sequence_full_trial_runtime.cpp').read_text('utf8')
    assert 'std::strlen(expected)!=64' in runtime
    guards=re.findall(r'code\(0x[0-9a-fA-F]+,"([0-9a-fA-F]+)"\)',runtime)
    assert guards
    for v in guards:check_guard(v)
    rejected=[]
    for v in ['49897f60','488d05ef241e02488907','488b4168488b88a00100004881c1f0040000']:
        try:check_guard(v)
        except ValueError:rejected.append('short guard '+str(len(v)//2))
        else:raise AssertionError('Historical short guard accepted')
    table=med/'research/update-2949/assets/0008/gamedata/binarystaticinfo__/bin'
    h=(table/'gimmickinfo.staticinfoheader').read_bytes();b=(table/'gimmickinfo.staticinfobody').read_bytes()
    count=struct.unpack_from('<H',h)[0];prefix=len(h)-count*8;assert prefix in (2,4)
    entries=[struct.unpack_from('<II',h,prefix+i*8) for i in range(count)];matches=[]
    for i,(key,offset) in enumerate(entries):
        record=b[offset:entries[i+1][1] if i+1<count else len(b)]
        if key==0xf4f2d and b'/object/cd_gimmick/00_common/craft/gimmick_craft_cook_campfire_05.prefab' in record:matches.append(i)
    assert len(matches)==1
    try:check_ordinal(12793,matches[0])
    except ValueError:rejected.append('old campfire ordinal 12793')
    else:raise AssertionError('Historical ordinal accepted')
    for f in ['campfire_prepare.hpp','campfire_native_descriptor.hpp']:
        values=re.findall(r'ordinal\s*[!=]=\s*(0x[0-9a-fA-F]+)',(src/f).read_text('utf8'));assert len(values)==1 and int(values[0],16)==matches[0]
    names=[]
    for file in ['action_catalog.hpp','native_dance_catalog.hpp']:
        for key,hsh,slot,name in re.findall(r'\{(0x[0-9a-fA-F]+)ULL,(0x[0-9a-fA-F]+),(0x[0-9a-fA-F]+),"([^"]+)"\}',(src/file).read_text('utf8')):
            expected=name_hash(name.encode());assert int(hsh,16)==expected,(name,hsh,hex(expected))
            names.append({'name':name,'key':key,'hash':hex(expected),'slot':slot})
    assert len(names)==16
    assert name_hash(b'cd_seq_skill_learned_basic_01') not in (0x3f35098,0x3f350a8)
    sequence=[]
    for row in json.loads((med/'research/update-2949/RESOURCES.json').read_text('utf8'))['assets']:
        if not row['path'].endswith('.paseq') or row['same']:continue
        old=(ROOT/row['prior']).read_bytes();new=(med/'research/update-2949/assets'/row['path']).read_bytes()
        ha=header(old);hb=header(new);assert ha==hb and len(old)==len(new)
        diffs=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
        assert all(hb['blob']+16<=i<hb['blob']+16+hb['length'] for i in diffs)
        sequence.append({'path':row['path'],'size':len(new),'schema_and_strings_unchanged':True,'changed_bytes':len(diffs),'offsets':diffs,'scope':'native body values changed; no replaced asset or old row offset used; final animation remains gameplay pending'})
    horse=ROOT/'mods/马上武器安放'
    reference=json.loads((horse/'research/distance-angle/LIVE-27560.json').read_text('utf8'))
    ref=next(v['reference'] for v in reference['symbols'] if v['name'].endswith('::bone_follower'))
    text=(horse/'src/game-2949/bone_follow.hpp').read_text('utf8')
    for key,expected in [('position',ref[7:10]),('rotation',ref[3:7])]:
        values=[float(x.strip().removesuffix('f')) for x in re.search(r'reference\.'+key+r'=\{([^}]+)\}',text)[1].split(',')]
        assert struct.pack('<'+'f'*len(values),*values)==struct.pack('<'+'f'*len(expected),*expected)
    lamp=ROOT/'mods/提灯按需显示';target=re.search(r'inline bool target\([^\n]+\)\{([^}]+)\}',(lamp/'src/game-2949/lantern_fx.hpp').read_text('utf8'))
    assert re.findall(r'"([^"]+)"',target[1])==['fx_lamp_a__fire2.action.effect']
    assets=lamp/'research/update-2949/assets/0007/effect/binary__/releasebin'
    assert b'LightComponent' in (assets/'fx_lamp_a__fire1.pae').read_bytes() and b'LightComponent' not in (assets/'fx_lamp_a__fire2.pae').read_bytes()
    live=json.loads((OUT/'LIVE-GATES.json').read_text('utf8'))
    assert live['all_code_original'] and live['resource_commit_constant']['pass'] and live['clock_registry']['pass']
    reader=json.loads((med/'research/update-2949/LIVE-READER.json').read_text('utf-8-sig'))
    assert all(reader[k] for k in ['lifecycle','sequence_context','day_clock','equipment','menu','native_input','native_input_code','campfire_context','environment','weather'])
    assert reader['dance_mask']==31 and reader['action_mask']==2047
    report={'game_sha256':NEW_HASH,'native_fields_verified':True,'campfire_ordinal':matches[0],'sequence_names':names,'native_sequence_changes':sequence,'horse_saved_reference_retained':True,'lamp_visual_light_separation':True,'live_preflights':reader,'historical_errors_rejected':['short code protection inputs','campfire ordinal 12793','action-name hash misclassified as code RVA 0x3f35098 / 0x3f350a8'],'gameplay_verified':False}
    report['executed_rejections']=rejected
    save(OUT/'SEMANTIC-GATES.json',report);print('PASS native fields, campfire',matches[0],',16 names/hashes, saved horse reference, lamp assets and live preflights')

if __name__=='__main__':main()
