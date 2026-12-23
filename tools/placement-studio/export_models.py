"""Extract only captured models; outputs and caches stay in the owning Mod."""
from pathlib import Path
import sys,json,hashlib,types,struct,argparse
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'mods/冥想功能/tools'))
sys.path.insert(0,str(ROOT/'mods/马上武器安放/research/third_party/crimson-desert-model-browser'))
from pamt_readonly import parse_pamt
def decompress(data,uncompressed_size):
    out=bytearray();p=0
    while p<len(data):
        token=data[p];p+=1;n=token>>4
        if n==15:
            while True:
                v=data[p];p+=1;n+=v
                if v!=255:break
        assert p+n<=len(data) and len(out)+n<=uncompressed_size
        out.extend(data[p:p+n]);p+=n
        if p==len(data):break
        distance=int.from_bytes(data[p:p+2],'little');p+=2;assert 0<distance<=len(out)
        n=(token&15)+4
        if (token&15)==15:
            while True:
                v=data[p];p+=1;n+=v
                if v!=255:break
        assert len(out)+n<=uncompressed_size
        for _ in range(n):out.append(out[-distance])
    assert len(out)==uncompressed_size
    return bytes(out)
lz4=types.ModuleType('lz4');lz4.block=types.ModuleType('lz4.block');lz4.block.decompress=decompress
sys.modules['lz4']=lz4;sys.modules['lz4.block']=lz4.block
from pac_parser import PacParser,decompress_type1_pac
import numpy as np
GAME=Path('E:/Steam/steamapps/common/Crimson Desert')

def export(snapshot):
    snap=json.loads(snapshot.read_text('utf8'));mod=snapshot.parents[2];out=mod/'preview-calibrated/assets';out.mkdir(parents=True,exist_ok=True)
    models={a['model_component']['model'] for a in snap['equipment']['attachments'] if 'Sword' in a['name'] and a.get('model_component',{}).get('model')}
    models.update(c['model'] for s in snap.get('horse_scenes',[]) for c in s['components'] if c.get('model'))
    entries={e.path:e for e in parse_pamt(GAME/'0009/0.pamt',GAME/'0009') if e.path in models}
    assert set(entries)==models,models-set(entries)
    manifest={}
    for path,e in entries.items():
        source=Path(e.paz_file).resolve();assert source.is_relative_to(GAME.resolve()) and 0<e.comp_size<64*1024*1024
        with source.open('rb') as f:f.seek(e.offset);raw=f.read(e.comp_size)
        assert len(raw)==e.comp_size
        key=hashlib.sha256(path.encode()).hexdigest()[:16]
        copy=mod/'research/placement-studio/source'/Path(path).name;copy.parent.mkdir(exist_ok=True);copy.write_bytes(raw)
        parsed=PacParser().parse(decompress_type1_pac(copy.read_bytes(),e.orig_size),lods=[0])
        binary=bytearray();parts=[];positions=[]
        for sm in parsed.submeshes:
            vb,ib=sm.lods[0];pos=vb.positions.astype('<f4');norm=vb.normals.astype('<f4');idx=ib.indices.astype('<u4')
            assert np.isfinite(pos).all() and len(idx)%3==0 and idx.max()<len(pos)
            part={'name':sm.name,'vertices':len(pos),'indices':len(idx),'offset':len(binary)}
            for array in (pos,norm,idx):binary.extend(array.tobytes())
            if vb.bone_indices is not None:
                part['skinOffset']=len(binary)
                # Two packed 3x10-bit index words, followed by six byte weights.
                # The 2 padding bits are NOT a fourth index in either word.
                indices=vb.bone_indices[:,[0,1,2,4,5,6,3,7]].copy()
                weights=vb.bone_weights.copy();part['sixWeightLayout']=not bool(np.any(weights[:,6:]))
                weights[:,6:]=0;weights/=np.maximum(weights.sum(1,keepdims=True),1e-8)
                binary.extend(indices.astype('<u2').tobytes());binary.extend(weights.astype('<f4').tobytes())
            parts.append(part);positions.append(pos)
        points=np.concatenate(positions);(out/(key+'.bin')).write_bytes(binary)
        manifest[path]={'file':key+'.bin','parts':parts,'min':points.min(0).tolist(),'max':points.max(0).tolist(),
          'bones':[{'name':b.name,'inverseBind':b.inverse_bind_matrix.flatten().tolist()} for b in parsed.bones or []],
          'warnings':parsed.warnings,'source_sha256':hashlib.sha256(raw).hexdigest(),'geometry_sha256':hashlib.sha256(binary).hexdigest()}
        print(Path(path).name,'length',round(float(np.ptp(points[:,2])),4),'bones',len(parsed.bones or []),'warnings',parsed.warnings,flush=True)
    (out/'models.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    (out/'capture.json').write_text(json.dumps(snap,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('snapshot',type=Path);export(p.parse_args().snapshot)
