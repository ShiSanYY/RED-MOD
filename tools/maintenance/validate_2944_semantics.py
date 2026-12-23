"""Independent 2944 release gates for failures found during this update.

This checks documented source contracts against native bytes and resource data.
It does not certify game behavior or replace live initialization/visual tests.
"""
from audit_2944 import ROOT, OUT, NEW, sha, save
import json, re, struct

def check_guard(value):
    if len(value) != 64 or not re.fullmatch('[0-9a-fA-F]{64}', value):
        raise ValueError('Meditation code() requires exactly 32 bytes')

def check_ordinal(value, expected):
    if value != expected:
        raise ValueError('Campfire ordinal differs from the current native table')

def main():
    assert sha(NEW.read_bytes()) == '6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
    med=ROOT/'mods/冥想功能';src=med/'src/game-2944'
    runtime=(src/'sequence_full_trial_runtime.cpp').read_text('utf8')
    assert 'std::strlen(expected)!=64' in runtime
    guards=re.findall(r'code\(0x[0-9a-fA-F]+,"([0-9a-fA-F]+)"\)',runtime)
    assert guards
    for value in guards:check_guard(value)

    table=med/'research/update-2944/assets/0008/gamedata/binarystaticinfo__/bin'
    header=(table/'gimmickinfo.staticinfoheader').read_bytes()
    body=(table/'gimmickinfo.staticinfobody').read_bytes()
    record=json.loads((med/'research/feedback2-init-2944/CAMPFIRE-CURRENT-TABLE.json').read_text('utf8'))
    assert sha(header)==record['header_sha256'] and sha(body)==record['body_sha256']
    count=struct.unpack_from('<H',header)[0];prefix=len(header)-count*8;assert prefix in (2,4)
    entries=[struct.unpack_from('<II',header,prefix+i*8) for i in range(count)]
    matches=[]
    for i,(key,offset) in enumerate(entries):
        data=body[offset:entries[i+1][1] if i+1<count else len(body)]
        strings=re.findall(rb'[ -~]{8,200}',data)
        if key==0xf4f2d and b'/object/cd_gimmick/00_common/craft/gimmick_craft_cook_campfire_05.prefab' in strings:
            matches.append(i)
    assert len(matches)==1;ordinal=matches[0]
    for name in ['campfire_prepare.hpp','campfire_native_descriptor.hpp']:
        values=re.findall(r'ordinal\s*[!=]=\s*(0x[0-9a-fA-F]+)',(src/name).read_text('utf8'))
        assert len(values)==1;check_ordinal(int(values[0],16),ordinal)

    # Reject the exact historical mistakes, rather than accepting only the
    # current source's own copied expectations.
    rejected=[]
    for value in ['49897f60','488d05ef241e02488907','488b4168488b88a00100004881c1f0040000']:
        try:check_guard(value)
        except ValueError:rejected.append('short guard '+str(len(value)//2))
        else:raise AssertionError('Historical short guard was accepted')
    try:check_ordinal(12793,ordinal)
    except ValueError:rejected.append('old campfire ordinal 12793')
    else:raise AssertionError('Historical ordinal was accepted')

    lamp=ROOT/'mods/提灯按需显示'
    target=re.search(r'inline bool target\([^\n]+\)\{([^}]+)\}',(lamp/'src/game-2944/lantern_fx.hpp').read_text('utf8'))
    assert target and re.findall(r'"([^"]+)"',target[1])==['fx_lamp_a__fire2.action.effect']
    assets=lamp/'research/update-2944/assets/0007/effect/binary__/releasebin'
    fire1=(assets/'fx_lamp_a__fire1.pae').read_bytes();fire2=(assets/'fx_lamp_a__fire2.pae').read_bytes()
    assert b'LightComponent' in fire1 and b'emitter/cdem_last_light' in fire1
    assert b'LightComponent' not in fire2
    # This asset check is deliberately narrower than a claim that the final
    # GPU illumination is unchanged; the latter still needs game verification.

    import verify_feedback2_2944
    verify_feedback2_2944.main()  # Native render/field/engine layout + accepted horse reference.
    report={'game_build':'1.0.0.2944','guard_call_count':len(guards),'guard_length_contract':True,
            'campfire_ordinal_from_native_table':ordinal,'historical_failures_rejected':rejected,
            'lantern_target':'fire2 only; fire1/spot1 excluded','native_layout_and_accepted_horse_reference':True,
            'gameplay_certified':False}
    save(OUT/'SEMANTIC-GATES.json',report)
    print('PASS independent semantic gates; four historical failure cases rejected; gameplay not certified.')

if __name__=='__main__':main()
