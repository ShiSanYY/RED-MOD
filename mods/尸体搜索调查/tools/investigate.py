"""Read-only current archive extraction for corpse-search research; no game writes."""
from pathlib import Path
import sys, re, json, hashlib, dataclasses
sys.dont_write_bytecode = True
MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
GAME = Path('E:/Steam/steamapps/common/Crimson Desert')
sys.path[:0] = [str(ROOT/'mods/冥想功能/tools'), str(ROOT/'mods/冥想功能/research/third_party/crimson-desert-unpacker/python')]
from pamt_readonly import parse_pamt
from paz_crypto import decrypt, lz4_decompress
OUT = MOD/'research'

def extract(row):
    source = Path(row['paz_file']).resolve()
    assert source.is_relative_to(GAME.resolve()) and source.suffix == '.paz'
    assert 0 < max(row['comp_size'], row['orig_size']) < 96*1024*1024
    with source.open('rb') as f:
        f.seek(row['offset']); raw = f.read(row['comp_size'])
    assert len(raw) == row['comp_size']
    rawpath = OUT/'raw'/f"{row['group']}_{source.stem}_{row['offset']:x}.bin"
    rawpath.parent.mkdir(parents=True, exist_ok=True); rawpath.write_bytes(raw)
    data = rawpath.read_bytes()
    if row['flags'] >> 20 == 3: data = decrypt(data, Path(row['path']).name)
    else: assert row['flags'] >> 20 == 0
    if row['comp_size'] != row['orig_size']:
        assert (row['flags'] >> 16) & 15 == 2
        data = lz4_decompress(data, row['orig_size'])
    assert len(data) == row['orig_size']
    dest = (OUT/'extracted'/row['group']/row['path']).resolve()
    assert dest.is_relative_to(OUT.resolve())
    dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
    return {**row, 'sha256':hashlib.sha256(data).hexdigest(), 'local':str(dest.relative_to(MOD))}

def main():
    rows = json.loads((OUT/'path-hits.json').read_text('utf8'))
    selected = [r for r in rows if r['path'].startswith(('character/motion/1_pc/1_phm/', 'actionchart/bin__/animmeta/1_pc/1_phm/')) and re.search(r'corpse.*search|searchcorpse', r['path'])]
    for group in ('0008','0010'):
        for e in parse_pamt(GAME/group/'0.pamt', GAME/group):
            p = e.path
            table = re.search(r'/(interactioninfo|conditioninfo|buffinfo|crimeinfo)\.staticinfo(body|header)$', p)
            chart = '/1_pc/1_phm/' in p and p.endswith('.paac') and ('/basic_' in p or '/common_' in p)
            if table or chart: selected.append({'group':group, **dataclasses.asdict(e)})
    manifest = [extract(r) for r in selected]
    (OUT/'extraction.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    hits = []
    for r in manifest:
        if r['path'].endswith('.paa'): continue
        b = (MOD/r['local']).read_bytes()
        strings = [{'offset':hex(m.start()),'text':m.group().decode('ascii')} for m in re.finditer(rb'[\x20-\x7e]{4,}',b) if re.search(rb'loot|corpse|deadbody|searchcorpse',m.group(),re.I)]
        if strings: hits.append({'file':r['local'],'hits':strings})
    (OUT/'resource-strings.json').write_text(json.dumps(hits,ensure_ascii=False,indent=2),encoding='utf8')
    print('Extracted',len(manifest),'files;',sum(r['orig_size'] for r in manifest),'bytes;',len(hits),'files with strings')
    for h in hits:
        print(h['file'])
        for s in h['hits'][:50]: print(' ',s['offset'],s['text'])

if __name__ == '__main__': main()
