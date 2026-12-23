"""Bounded VM_READ capture for the two placement previews. No target calls/writes."""
from pathlib import Path
import sys, json, struct, hashlib, argparse
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'mods/马上武器安放/tools'))
from probe_mount import Reader,find_game,capture,scene,weak,name

def resource(r,c,offset):
    p=r.ptr(c+offset)
    if not p:return None
    chars,n=struct.unpack('<QI',r.read(r.ptr(p+0x28),12))
    if not 0<n<256:raise ValueError('resource path length')
    value=r.read(chars,n).decode('ascii')
    if not value.startswith('character/'):raise ValueError('resource path prefix')
    return value

def component(r,c):
    r.bytes_read=0
    d={'address':hex(c),
       'local':struct.unpack('<10f',r.read(c+0x80,40)),
       'enabled':r.read(c+0x58,1)[0],'opacity':struct.unpack('<f',r.read(c+0xf4,4))[0]}
    try:d['model']=resource(r,c,0xd8)
    except (ValueError,OSError,UnicodeError) as ex:d['model_error']=str(ex)
    try:d['skeleton']=resource(r,c,0xe8)
    except (ValueError,OSError,UnicodeError) as ex:d['skeleton_error']=str(ex)
    anim=r.ptr(c+0xa8)
    try:
      if anim:
        active=r.read(anim+0x28,1)[0];assert active<2
        skel=r.ptr(r.ptr(anim+0x18+active*8)+0x68)
        lod=r.read(r.ptr(r.ptr(anim+0x178)+0x1c0)+0xec,1)[0];assert lod<8
        mapping=r.ptr(skel+0x68+lod*8)
        d['animation']={'address':hex(anim),'skeleton':hex(skel),'lod':lod,'mapping':hex(mapping),'matrices':hex(r.ptr(r.ptr(anim+0x90)))}
    except (ValueError,OSError,AssertionError) as ex:d['animation_error']=str(ex)
    return d

def tree(r,root):
    queue=[(root,0)];seen=set();out=[]
    while queue:
        e,depth=queue.pop(0)
        if e in seen:continue
        seen.add(e);assert len(seen)<=128
        r.bytes_read=0;row=scene(r,e);row['components']=[]
        data,n=struct.unpack('<QI',r.read(e+0x210,12));assert n<=96
        for i in range(n):
            c=r.ptr(data+i*8)
            if r.ptr(c)!=r.base+0x5a33e40:continue
            try:row['components'].append(component(r,c))
            except (ValueError,OSError,AssertionError) as ex:row['components'].append({'address':hex(c),'error':str(ex)})
        r.bytes_read=0
        data,n=struct.unpack('<QI',r.read(e+0x230,12));assert n<=96
        if depth<3:queue.extend((r.ptr(data+i*8),depth+1) for i in range(n))
        out.append(row)
    return out

def bones(r,root,components):
    r.bytes_read=0;cache=r.ptr(root+0x110)
    tables,n=struct.unpack('<QI',r.read(cache+0x20,12));assert 0<n<=64
    by_comp={c['address']:c for row in components for c in row['components'] if 'animation' in c}
    for ti in range(n):
        r.bytes_read=0;table=r.ptr(tables+8*ti);rows,count=struct.unpack('<QI',r.read(table,12));assert count<=512
        for i in range(count):
            r.bytes_read=0;c,desc=struct.unpack('<2Q',r.read(rows+i*16,16))
            if hex(c) not in by_comp or r.ptr(desc)!=r.base+0x5a2a530:continue
            co=by_comp[hex(c)];ix=int.from_bytes(r.read(desc+0x58,4),'little');assert ix<512
            label=name(r,int.from_bytes(r.read(desc+0x28,4),'little'))
            a=co['animation'];mapped=int.from_bytes(r.read(int(a['mapping'],16)+ix*2,2),'little');assert mapped<512
            mat=struct.unpack('<16f',r.read(int(a['matrices'],16)+mapped*64,64))
            co.setdefault('bones',{})[label]={'index':ix,'mapped':mapped,'matrix':mat}
    catalog=ROOT/'mods/马上武器安放/research/placement-studio/source/horse-skeleton.json'
    if catalog.exists():
        # The socket table omits facial bones; the validated PAB supplies their
        # indices. Capture the entire main skeleton, not just exposed sockets.
        main=components[0]['components'][0]
        assert main.get('skeleton','').endswith('/cd_r0002_00_horse.pab')
        a=main['animation'];assert a['lod']==0
        for bone in json.loads(catalog.read_text('utf8')):
            r.bytes_read=0;ix=bone['index']
            mapped=int.from_bytes(r.read(int(a['mapping'],16)+ix*2,2),'little');assert mapped<512
            mat=struct.unpack('<16f',r.read(int(a['matrices'],16)+mapped*64,64))
            main['bones'][bone['name']]={'index':ix,'mapped':mapped,'matrix':mat}

def run(mode):
    g=find_game();assert g,'Game is not running'
    assert hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e','Unsupported game'
    r=Reader(*g[:3])
    try:
        equipment=capture(r);root=int(equipment['root'],16)
        out={'pid':g[0],'utc':datetime.now(timezone.utc).isoformat(),'read_only':True,'mode':mode,'equipment':equipment}
        out['player_root']=scene(r,root)
        for a in equipment['attachments']:
            if 'component' in a:
                try:a['model_component']=component(r,int(a['component'],16))
                except (ValueError,OSError,AssertionError) as ex:a['model_error']=str(ex)
        if mode=='mounted':
            r.bytes_read=0;m=r.ptr(r.ptr(g[1]+0x6c2d9f0)+0x30);p=int(equipment['actor'],16)
            h=r.ptr(r.ptr(p+0x68)+55*8);ident=int.from_bytes(r.read(h+0x1c,4),'little');assert ident,'Not mounted'
            array=r.ptr(m+0x128);cap=int.from_bytes(r.read(m+0x134,4),'little');assert 0<cap<=4096
            found=None
            for i in range(cap):
                r.bytes_read=0;c=r.ptr(array+i*8)
                if c<0x10000:continue
                if r.ptr(c)!=g[1]+0x54778f8 or int.from_bytes(r.read(c+0x60,4),'little')!=ident:continue
                control=r.ptr(r.ptr(c+0x68)+0x40);state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28
                found=weak(r,r.ptr(state+0x60));break
            assert found,'Mounted actor missing'
            out['horse_root']=scene(r,found);out['horse_scenes']=tree(r,found)
            bones(r,found,out['horse_scenes'])
        r.bytes_read=0;out['equipment_after']=capture(r)
    finally:r.close()
    mod='马上武器安放' if mode=='mounted' else '冥想功能'
    folder=ROOT/'mods'/mod/'research/placement-studio';folder.mkdir(parents=True,exist_ok=True)
    path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+mode+'.json')
    path.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    print(path)
    print(json.dumps({'models':[(a['name'],a.get('model_component',{}).get('model')) for a in equipment['attachments']],
        'horse_models':[(c.get('model'),len(c.get('bones',{}))) for s in out.get('horse_scenes',[]) for c in s['components']]},ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['mounted','meditation']);run(p.parse_args().mode)
