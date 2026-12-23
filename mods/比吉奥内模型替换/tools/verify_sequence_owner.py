"""Bounded typed-field proof: the one direct helmet belongs to the memory NPC.

This checks immutable offsets against the inspected file SHA and type metadata.
It is not a general sequence decoder and never edits a sequence.
"""
import struct
from build_resource_mod import ROOT,load,sha,json_bytes

def main():
    path='sequencer/binary__/stageseq/memory/cd_seq_memory_hall_0001.paseq'
    data=(ROOT/'research/assets'/path).read_bytes()
    scan=load(ROOT/'research/player-only/SEQUENCE-REFERENCES.json')
    hits=[h for h in scan['hits'] if h['direct']]
    assert len(hits)==1 and hits[0]['path']==path and sha(data)==hits[0]['sha256']
    schema=load(ROOT/'research/player-only/MEMORY-SEQUENCE.json');pool={x['index']:x['text'] for x in schema['pool']}
    def u32(at):return struct.unpack_from('<I',data,at)[0]
    def header(at,type_id,mask):
        width=struct.unpack_from('<H',data,at)[0]
        assert 1<=width<=4 and int.from_bytes(data[at+2:at+2+width],'little')==mask
        assert data[at+2+width:at+5+width]==bytes([type_id,0,0])
        ptr=at+5+width+8
        assert u32(ptr)+16==ptr+4 # Sequence reflection offsets are relative to its 16-byte wrapper.
    header(0x6145,20,0x36145);header(0x6710,20,0xb6145)
    header(0x66b5,2,1);header(0x7aa6,24,0x15000201)
    actor_type=schema['types'][20];assert actor_type['name']=='CharacterActorTrackNode'
    assert [actor_type['members'][i]['name'] for i in (2,6,8)]==['_nodeId','_controlTargetId','_nameForEditor']
    player=dict(node=u32(0x6697),control=u32(0x669b),name=pool[u32(0x669f)],data_type=schema['types'][2]['name'])
    npc=dict(node=u32(0x7a78),control=u32(0x7a7c),name=pool[u32(0x7a80)],data_type=schema['types'][24]['name'],character_key=u32(0x7abf))
    assert player==dict(node=0x20000002,control=0x100,name='PlayerAll',data_type='ActorTrackNodeData_CurrentControl')
    assert npc==dict(node=0x20000004,control=0x101,name='NHW_Citizen_Scholar_3778',data_type='ActorTrackNodeData_SpawnCharacter',character_key=3778)
    # Parent CharacterActor objects close at their declared lengths; neither crosses the next actor.
    assert u32(0x670c)==0x670c-(u32(0x6156)+16)
    assert u32(0x7b5f)==0x7b5f-(u32(0x6721)+16)
    header(0x7b63,41,0x66145);header(0x7ec2,11,0x34)
    attach_type=schema['types'][11];assert attach_type['name']=='GameAttachEventData'
    assert [m['name'] for i,m in enumerate(attach_type['members']) if 0x34>>i&1]==['_targetObjectBoneName','_targetControlTargetId','_attachRule']
    assert u32(0x7ee2)==13 # Four-byte record prefix, two uint32 fields and one byte enum.
    attachment=dict(bone=pool[u32(0x7ed9)],target_control=u32(0x7edd),rule=data[0x7ee1])
    assert attachment['target_control']==npc['control'] and attachment['target_control']!=player['control']
    assert attachment['bone']=='Bip_Weapon_L'
    helmet=dict(node=u32(0x7ef6),control=u32(0x7efa),name=pool[u32(0x7efe)])
    assert helmet==dict(node=0x20000006,control=0x102,name='cd_ani_cd_phm_00_hel_00_0354_01_c.prefab')
    proof=dict(status='direct_sequence_helmet_is_attached_to_spawned_npc',read_only=True,
        file=path,sha256=sha(data),scanned_sequence_action_assets=scan['scanned'],player=player,npc=npc,helmet=helmet,attachment=attachment,
        decision='Preserve this NPC memory helmet. Protagonist use/read-memory animations remain within the native conditional replacement scope.',
        game_acceptance='Pending protagonist equip/use/stop/switch-character visual checks')
    (ROOT/'research/player-only/SEQUENCE-OWNER.json').write_bytes(json_bytes(proof))
    print('Verified: memory helmet target 0x101 = spawned scholar NPC; player target is 0x100; preserve NPC resource')

if __name__=='__main__':main()
