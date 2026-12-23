"""Verify saved archive slices, decoded outputs and validated string tables."""
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
from extract_selected import GAME, decrypt, lz4_decompress
from inspect_tables import discover

ROOT=Path(__file__).resolve().parents[1]

def sha(data):return hashlib.sha256(data).hexdigest()

def local(relative):
    path=(ROOT/relative).resolve()
    if not path.is_relative_to(ROOT):raise ValueError('Evidence path escapes Mod')
    return path

def main():
    manifest=json.loads((ROOT/'research/extraction_manifest.json').read_text(encoding='utf-8'))
    rows=[]
    for key,item in manifest.items():
        source=Path(item['paz_file']).resolve()
        if not source.is_relative_to(GAME):raise ValueError('Source outside game directory')
        stored=local(item['raw_copy']).read_bytes()
        with source.open('rb') as f:
            f.seek(int(item['offset'])); current=f.read(int(item['comp_size']))
        flags=int(item['flags']);decoded=stored
        if flags>>20==3:decoded=decrypt(decoded,Path(item['path']).name)
        elif flags>>20!=0:raise ValueError('Unsupported encryption')
        if int(item['comp_size'])!=int(item['orig_size']):
            if (flags>>16)&15!=2:raise ValueError('Unsupported compression')
            decoded=lz4_decompress(decoded,int(item['orig_size']))
        saved=local(item['output']).read_bytes()
        ok=(current==stored and len(stored)==int(item['comp_size']) and sha(stored)==item['stored_sha256']
            and saved==decoded and len(saved)==int(item['orig_size']) and sha(saved)==item['decoded_sha256'])
        if not ok:raise ValueError('Evidence validation failed: '+key)
        rows.append({'asset':key,'verified':True})
    upper=next((ROOT/'research/extracted').rglob('sub_pistol_upper.paac'))
    tables=discover(upper.read_bytes())
    animations=[t for t in tables if all(e['text'].endswith('.paa') for e in t['entries'])]
    if len(animations)!=1:raise ValueError('Ambiguous animation table')
    expected={336:'cd_phm_msk_',337:'cd_phw_msk_',338:'cd_phm_shotgun_',339:'cd_phw_shotgun_'}
    for idx,prefix in expected.items():
        entry=animations[0]['entries'][idx]['text']
        if prefix not in entry or not entry.endswith('_reload_00.paa'):raise ValueError('Reload mapping changed')
    index=json.loads((ROOT/'research/index_validation.json').read_text())
    if sha(Path(index['source']).read_bytes())!=index['catalog_index_sha256']:raise ValueError('Archive index changed')
    report={'assets':rows,'verified_count':len(rows),'reload_names_verified':4,'index_matches':True,
            'scope':'Read-only evidence checks, NOT game functionality or safe patch validation'}
    (ROOT/'research/evidence_verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='assets'}))

if __name__=='__main__':main()
