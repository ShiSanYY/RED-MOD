"""Extract only original mission/stage/condition tables into project research."""
import dataclasses,json
from pathlib import Path
from inspect_current import MOD,GAME,VAULT,sha,parse_pamt,decrypt,lz4_decompress
def main():
    assert sha((GAME/'bin64/CrimsonDesert.exe').read_bytes())=='a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a'
    manifest=json.loads((VAULT/'manifest.json').read_text('utf8'));hashes={r['rel']:r for r in manifest['files']}
    index=VAULT/'files/0008/0.pamt';assert sha(index.read_bytes())==hashes['0008/0.pamt']['sha256']
    wanted={f'gamedata/binarystaticinfo__/bin/{n}.staticinfo{s}' for n in ('missioninfo','stageinfo','conditioninfo') for s in ('body','header')}
    out=MOD/'research/replay/assets';out.mkdir(exist_ok=True);rows=[];checked={}
    for e in parse_pamt(index,GAME/'0008'):
        if e.path not in wanted:continue
        name=Path(e.paz_file).name;backup=VAULT/'files/0008'/name;meta=hashes.get('0008/'+name)
        archive=backup if backup.exists() else Path(e.paz_file)
        if name not in checked:
            if meta:
                with archive.open('rb') as f:prefix=f.read(meta['size'])
                assert sha(prefix)==meta['sha256']
                checked[name]={'sha256':meta['sha256'],'original_size':meta['size']}
            else:checked[name]={'sha256':sha(archive.read_bytes()),'original_size':archive.stat().st_size,'note':'No vault archive hash; original-index location used'}
        assert e.offset+e.comp_size<=checked[name]['original_size'] and max(e.comp_size,e.orig_size)<128*1024*1024
        with archive.open('rb') as f:f.seek(e.offset);data=f.read(e.comp_size)
        assert len(data)==e.comp_size
        if e.flags>>20==3:data=decrypt(data,Path(e.path).name)
        else:assert e.flags>>20==0
        if e.comp_size!=e.orig_size:
            assert (e.flags>>16)&15==2;data=lz4_decompress(data,e.orig_size)
        assert len(data)==e.orig_size
        (out/Path(e.path).name).write_bytes(data)
        rows.append({**dataclasses.asdict(e),'sha256':sha(data),'archive':str(archive),'archive_baseline':checked[name]})
    assert len(rows)==len(wanted)
    (out/'EXTRACTION.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
    print([(Path(r['path']).name,r['orig_size']) for r in rows])
if __name__=='__main__':main()
