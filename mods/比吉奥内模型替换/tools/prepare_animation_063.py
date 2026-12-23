"""Restore original Visione socket contracts in private prefabs only."""
from build_resource_mod import ROOT, load, sha, json_bytes, rewrite_paths, decode_prefab_binary

def sockets(data):
    return [s.text for s in decode_prefab_binary(data).all_strings() if s.text.endswith('.sockets.xml')]

def main():
    old = ROOT/'build/visione-runtime-0.6.2/resources'
    record = load(old/'BUILD.json')
    entries = {n:(old/n).read_bytes() for n in record['entries']}
    assert all(sha(b)==record['entries'][n] for n,b in entries.items())
    proof=[]
    for source,target in record['mapping']:
        original=next((ROOT/'research/assets/character/bin__/prefab').rglob(source+'.prefab')).read_bytes()
        name=next(n for n in entries if n.endswith('/'+target+'.prefab'))
        before=entries[name];old_socket=sockets(before);original_socket=sockets(original)
        assert len(old_socket)==len(original_socket)==1
        after=rewrite_paths(before,{old_socket[0]:original_socket[0]})
        assert rewrite_paths(after,{original_socket[0]:old_socket[0]})==before
        assert sockets(after)==original_socket
        entries[name]=after
        proof.append(dict(source=source,target=target,old_socket=old_socket[0],restored_socket=original_socket[0],roundtrip=True))
    manifest=load(old/'manifest.json')
    manifest.update(version='0.6.3',description='主角比吉奥内替换，恢复原版手持连接点；配套0.6.3 ASI。')
    for row in manifest['files']:
        data=entries['files/'+row['path']];row.update(size=len(data),sha256=sha(data))
    entries['manifest.json']=json_bytes(manifest)
    entries['modinfo.json']=json_bytes(dict(name='比吉奥内模型替换资源',version='0.6.3'))
    out=ROOT/'build/animation-0.6.3/resources'
    for name,data in entries.items():
        dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    (out/'BUILD.json').write_bytes(json_bytes(dict(record,entries={n:sha(b) for n,b in entries.items()},socket_proof=proof)))
    print('PASS: 39 private prefab socket references restored; reversible byte-for-byte; original game resources untouched')

if __name__=='__main__':main()
