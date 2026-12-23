"""Bounded, version-pinned read-only lantern attachment observation."""
from pathlib import Path
import sys, json, struct, hashlib, time, argparse
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT.parent / '冥想功能/tools'))
from probe_running_game import Reader, find_game
EXPECTED = 'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'

def observe(m, base):
    links = []
    def ptr(at):
        v = m.ptr(at); links.append((at, v)); return v
    def weak(ref):
        sub = ptr(ref + 8)
        if m.read(sub + 0x15, 1) != b'\0': raise ValueError('Expired weak reference')
        return sub - 0x28
    pool = ptr(base + 0x6b52e30); strings = ptr(pool + 0x58)
    limit = int.from_bytes(m.read(pool + 0x54, 4), 'little')
    if not 0 < limit <= 0x30000: raise ValueError('Name pool bound')
    def name(key):
        if not 0 <= key < limit: raise ValueError('Name key bound')
        raw = m.read(strings + key * 16, 16)
        chars = struct.unpack_from('<Q', raw)[0]; length = struct.unpack_from('<H', raw, 12)[0]
        if not 0 < length < 240: raise ValueError('Name length bound')
        value = m.read(chars, length + 1)
        if value[-1]: raise ValueError('Name terminator')
        return value[:-1].decode('ascii')
    world = ptr(base + 0x6c2d9f0); user = ptr(ptr(world + 0x30) + 0x58)
    actor = ptr(user + 0xd8); table = ptr(actor + 0x68); control = ptr(table + 0x40)
    if ptr(control + 8) != actor: raise ValueError('Foreign controller')
    state = ptr(ptr(ptr(control + 0x130)) + 8) - 0x28
    if ptr(state) != base + 0x5a28090: raise ValueError('Wrong model state')
    root = weak(ptr(state + 0x60)); amap = ptr(state + 0xa0); rows = ptr(amap + 0x58)
    count = int.from_bytes(m.read(amap + 0x60, 4), 'little')
    if not 0 < count <= 64: raise ValueError('Attachment bound')
    result = {'actor':hex(actor), 'root':hex(root), 'models':[], 'attachments':[]}
    try:
        holder = ptr(ptr(control + 0xe8) + 0x88)
        slot = ptr(holder + 0x88); package = ptr(slot); context = ptr(slot + 0x10)
        chars = ptr(ptr(package + 0x18))
        result['upper'] = {'package':m.read(chars,128).split(b'\0',1)[0].decode('ascii'),
          'index':int.from_bytes(m.read(context+0x54,4),'little'), 'slot':hex(slot)}
        leaf = ptr(slot+0x18); config = ptr(leaf+0x38)
        result['upper']['animation'] = list(struct.unpack('<HH',m.read(config+0x90,4)))
        owner=ptr(leaf+0x10); result['upper']['state_package']=m.read(ptr(ptr(owner+0x18)),128).split(b'\0',1)[0].decode('ascii')
        result['upper']['state']=hex(leaf)
    except (ValueError,OSError,UnicodeError) as e: result['upper_error'] = str(e)
    for i in range(count):
        key, _, record = struct.unpack('<IIQ', m.read(rows + i * 16, 16))
        label = name(key)
        result['attachments'].append({'name':label,'record':hex(record)})
        if label not in ('CD_Lantern', 'CD_Lantern_Ring','CD_Wagon_Lantern_Ring'): continue
        component = weak(ptr(record + 0x28)); entity = weak(ptr(component + 0x60))
        sockets = struct.unpack('<II', m.read(entity + 0x258, 8))
        model = {'name':label, 'record':hex(record), 'component':hex(component), 'entity':hex(entity),
          'component_vtable':hex(ptr(component)-base), 'parent':hex(weak(ptr(entity + 0x80))),
          'socket':name(sockets[0]), 'pivot':name(sockets[1]),
          'enabled':m.read(component + 0x58, 1)[0], 'opacity':struct.unpack('<f', m.read(component + 0xf4, 4))[0],
          'inherit':m.read(entity + 0x1a0, 3).hex(), 'local':m.read(entity + 0x1cc,44).hex(),
          'components':[]}
        n = int.from_bytes(m.read(entity + 0x218, 4),'little')
        if n > 16: raise ValueError('Component bound')
        entries = ptr(entity + 0x210)
        for j in range(n):
            c = ptr(entries + j * 8)
            try: model['components'].append({'address':hex(c), 'type':m.rtti(c)})
            except (ValueError,OSError): model['components'].append({'address':hex(c), 'type':'unresolved'})
        result['models'].append(model)
    result['stable'] = all(m.ptr(at) == v for at,v in links)
    return result

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--seconds',type=int,default=0)
    args = parser.parse_args()
    if not 0 <= args.seconds <= 300: raise SystemExit('Duration bound')
    game = find_game()
    report = {'read_only':True, 'time':datetime.now(timezone.utc).isoformat()}
    if not game: report['status'] = 'game_not_running'
    else:
        pid,base,size,path = game
        with open(path,'rb') as f: digest = hashlib.file_digest(f,'sha256').hexdigest()
        report.update(pid=pid, game_sha256=digest)
        if digest != EXPECTED: raise SystemExit('Unsupported game version')
        m = Reader(pid,base,size)
        try:
            if args.seconds:
                out = ROOT/'research'/('timeline-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.jsonl')
                out.parent.mkdir(exist_ok=True)
                print('CAPTURE_STARTED '+str(out),flush=True)
                start=time.monotonic(); last=None; total=0
                with out.open('x',encoding='utf8') as f:
                    while time.monotonic()-start < args.seconds:
                        m.bytes_read=0
                        try: row=observe(m,base)
                        except (ValueError,OSError,UnicodeError) as e: row={'error':str(e)}
                        row.update(t=round(time.monotonic()-start,3),pid=pid,read_only=True)
                        f.write(json.dumps(row,ensure_ascii=False)+'\n'); f.flush(); total+=1
                        signature=json.dumps([row.get('upper'),[(v['name'],v['socket'],v['pivot']) for v in row.get('models',[])],row.get('error')],sort_keys=True)
                        if signature!=last:
                            print(json.dumps({'t':row['t'],'state':signature},ensure_ascii=False),flush=True);last=signature
                        time.sleep(.1)
                print(json.dumps({'capture_finished':str(out),'samples':total}),flush=True)
                return
            report.update(observe(m,base)); report['bytes_read'] = m.bytes_read
        except (ValueError,OSError) as e: report['error'] = str(e)
        finally: m.close()
    out = ROOT / 'research' / ('observation-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(out), **report},ensure_ascii=False,indent=2))

if __name__ == '__main__': main()
