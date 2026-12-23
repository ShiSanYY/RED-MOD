"""Read the installed Simplified Chinese strings; never mount or modify files."""
from pathlib import Path
import dataclasses, hashlib, json, struct, sys
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path[:0]=[str(ROOT/'mods/冥想功能/tools'),str(ROOT/'mods/冥想功能/research/third_party/crimson-desert-unpacker/python')]
from pamt_readonly import parse_pamt
from paz_crypto import decrypt,lz4_decompress
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    game=Path('E:/Steam/steamapps/common/Crimson Desert');out=MOD/'research/replay'
    e=next(e for e in parse_pamt(game/'0032/0.pamt',game/'0032') if e.path=='gamedata/stringtable/binary__/zho-cn/quest.paloc')
    assert e.flags>>20==3 and e.comp_size==e.orig_size
    with Path(e.paz_file).open('rb') as f:f.seek(e.offset);stored=f.read(e.comp_size)
    assert len(stored)==e.comp_size
    b=decrypt(stored,'quest.paloc');assert b[:5]==b'paloc'
    cs,us=struct.unpack_from('<II',b,9);assert cs==len(b)-512 and us<16*1024*1024
    data=lz4_decompress(b[512:],us);assert len(data)==us
    pos=0;rows=[]
    while pos<len(data)-4:
        flag,zero,n=struct.unpack_from('<III',data,pos);pos+=12
        assert flag==16 and zero==0 and 0<n<1000
        key=data[pos:pos+n].decode();pos+=n
        size=struct.unpack_from('<I',data,pos)[0];pos+=4
        assert pos+size<=len(data)-4
        text=data[pos:pos+size].decode();pos+=size
        rows.append({'key':key,'text':text})
    assert pos==len(data)-4 and struct.unpack_from('<I',data,pos)[0]==len(rows)
    assert len({r['key'] for r in rows})==len(rows)
    keys={'2254838284003836160','13189386400379699456','4811878863615295744','3923818212512235776','12134789075274039552','14006578385996742912'}
    selected=[r for r in rows if r['key'] in keys or r['text'] in ('正在等待的男人','古代矿山')]
    assert keys<={r['key'] for r in selected}
    (out/'quest-zho-cn.paloc').write_bytes(b);(out/'quest-zho-cn.decoded').write_bytes(data)
    (out/'CHINESE-NAMES.json').write_text(json.dumps({'source':dataclasses.asdict(e),'stored_sha256':sha(stored),'decoded_sha256':sha(data),'count':len(rows),'names':selected},ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(selected,ensure_ascii=True))
if __name__=='__main__':main()
