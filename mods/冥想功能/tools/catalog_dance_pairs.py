"""Verify full body resource paths embedded in local camera sequence copies."""
import hashlib
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def catalog():
    pairs=[]
    for variant in range(5):
        body=f'character/motion/1_pc/1_phm/cd_phm_swd_00_01_nor_std_skilltree_active_{variant:02}.paa'
        suffix=f'_{variant:02}' if variant else ''
        sequence=f'sequencer/baseseq/animationcamera/skill_learn_sword_camera{suffix}.paseq'
        body_bytes=(ROOT/'research/extracted/0009'/body).read_bytes()
        sequence_bytes=(ROOT/'research/extracted/0014'/sequence).read_bytes()
        matches=list(re.finditer(rb'character/motion/1_pc/1_phm/cd_phm_swd_00_01_nor_std_skilltree_active_\d\d\.paa',sequence_bytes))
        found={m.group().decode('ascii') for m in matches}
        if found!={body}:
            raise ValueError(f'{sequence}: unexpected body associations {found}')
        if b'CameraSelectorEventData' not in sequence_bytes:
            raise ValueError('Camera selector event missing')
        pairs.append({'variant':variant,'body':body,'camera_sequence':sequence,
            'body_path_offsets':[m.start() for m in matches],
            'body_sha256':hashlib.sha256(body_bytes).hexdigest(),
            'sequence_sha256':hashlib.sha256(sequence_bytes).hexdigest(),
            'pairing_verified_in_file':True,'native_pair_playback_verified':False})
    return {'scope':'Project copies only; resource association is not runtime camera playback validation.', 'pairs':pairs}


if __name__=='__main__':
    data=catalog(); out=ROOT/'research/dance_pair_catalog.json'
    out.write_text(json.dumps(data,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(out),'verified_pairs':len(data['pairs'])}))
