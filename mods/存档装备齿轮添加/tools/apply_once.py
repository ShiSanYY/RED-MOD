"""One-shot heap-data operation on selected, UNEQUIPPED equipment. No save/file/code writes."""
import argparse, ctypes as c, json, os, time
from ctypes import wintypes as w
from capture_targets import capture, ROOT, EXPECTED, Reader, find_game, hashlib, Path
from gear_plan import plan, plan_with_armor_unlock
from memory_readonly import K

# Independently checked constructor instructions in disasm-2409910.txt.
NATIVE_GUARDS={0x240996e:'488d7160',0x240997d:'885e10',
               0x2409aa0:'8939c64104ff',
               0x2409ba1:'40887e10',
               0x188cfd1:'0fb647704c8b7d4041884779',
               0x188cf14:'488b47604c8d3448',
               0x188cf70:'410fb74602668945d8'}

def transaction(memory,snapshot,edits):
    records={i['address']:i for realm in ('server','client') for i in snapshot[realm]['items']}
    expected={key:bytearray.fromhex(i['sockets']) for key,i in records.items()}
    expected_raw={key:bytearray.fromhex(i['raw']) for key,i in records.items()}
    for edit in edits:
        item=records[edit['item_address']]
        if edit.get('kind')=='unlock_count':
            if item['tag']!=4 or item['row']!=5433 or item.get('key')!='Mercenary_Leather_Armor' or edit['before']!='00' or edit['after']!='02' or int(edit['address'],16)!=int(item['address'],16)+0x70:raise ValueError('Invalid unlock write')
        elif len(bytes.fromhex(edit['after']))!=5 or int(edit['address'],16)!=int(item['socket_address'],16)+edit['slot']*6 or not 0<=edit['slot']<5:
            raise ValueError('Invalid socket write')
    done=[]
    def stable():
        for key,item in records.items():
            if memory.read(int(key,16),0xc8)!=bytes(expected_raw[key]):raise RuntimeError('Equipment moved/changed; transaction refused')
            if memory.read(int(item['socket_address'],16),30)!=bytes(expected[key]):raise RuntimeError('Socket state changed; transaction refused')
    try:
        stable()
        for edit in edits:
            stable()
            at=int(edit['address'],16);before=bytes.fromhex(edit['before']);after=bytes.fromhex(edit['after'])
            if memory.read(at,len(before))!=before:raise RuntimeError('Record changed before write')
            # Track the attempted range even if WriteProcessMemory reports partial failure.
            done.append(edit)
            memory.write(at,after)
            if edit.get('kind')=='unlock_count':expected_raw[edit['item_address']][0x70]=2
            else:expected[edit['item_address']][edit['slot']*6:edit['slot']*6+5]=after
            if memory.read(at,len(after))!=after:raise RuntimeError('Write readback failed')
        stable()
    except Exception as exc:
        rollback_errors=[]
        for edit in reversed(done):
            try:
                item=records[edit['item_address']]
                raw=bytearray(memory.read(int(item['address'],16),0xc8));wanted=bytearray(expected_raw[edit['item_address']])
                if edit.get('kind')=='unlock_count' and raw[0x70] in (0,2):raw[0x70]=wanted[0x70]
                if raw!=wanted:raise RuntimeError('Identity changed; rollback refused')
                at=int(edit['address'],16);current=memory.read(at,len(bytes.fromhex(edit['before'])))
                before=bytes.fromhex(edit['before']);after=bytes.fromhex(edit['after'])
                if any(v not in (a,b) for v,a,b in zip(current,before,after)):raise RuntimeError('Third-party write; rollback refused')
                memory.write(at,before)
                if edit.get('kind')=='unlock_count':expected_raw[edit['item_address']][0x70]=before[0]
                if memory.read(at,len(before))!=before:raise RuntimeError('Rollback readback failed')
            except Exception as rollback:rollback_errors.append(str(rollback))
        raise RuntimeError(f'{exc}; rollback_errors={rollback_errors}') from exc
    return len(done)

class Writer(Reader):
    def __init__(self,pid,base,size):
        self.handle=K.OpenProcess(0x38,False,pid)
        if not self.handle:raise c.WinError(c.get_last_error())
        self.base,self.size,self.bytes_read=base,size,0
    def write(self,at,data):
        if len(data) not in (1,5) or not 0x10000<=at<0x800000000000-5:raise ValueError('Only validated socket/count fields are writable')
        if self.base<=at<self.base+self.size:raise ValueError('Game image writes forbidden')
        done=c.c_size_t();buffer=c.create_string_buffer(data)
        if not K.WriteProcessMemory(self.handle,at,buffer,len(data),c.byref(done)) or done.value!=len(data):raise c.WinError(c.get_last_error())

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--selection',type=Path,required=True);ap.add_argument('--apply',action='store_true');ap.add_argument('--open-armor-two',action='store_true');args=ap.parse_args()
    selection_path=args.selection.resolve()
    if not selection_path.is_relative_to(ROOT.resolve()):raise ValueError('Selection must be a saved project snapshot')
    old=json.loads(selection_path.read_text('utf8'))
    if old['sha256']!=EXPECTED:raise ValueError('Wrong selection build')
    selection={i['instance']:i for i in old['client']['items']}
    if len(selection)!=3:raise ValueError('Ambiguous selection')
    evidence=None
    if args.open_armor_two:
        from unlock_evidence import check
        evidence=check()
    snapshot=capture(selection)
    if snapshot['pid']!=old['pid']:raise ValueError('Game restarted; create a new selection first')
    edits=plan_with_armor_unlock(snapshot) if args.open_armor_two else plan(snapshot)
    record=dict(selection=str(selection_path),snapshot=snapshot,edits=edits,unlock_evidence=evidence,status='preview',gameplay_verified=False,persistence_verified=False)
    path=ROOT/'research'/f'transaction-{snapshot["pid"]}-{time.time_ns()}.json'
    def save():
        with path.open('w',encoding='utf8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
    save();print('Transaction report:',path,'planned edits:',len(edits))
    if not args.apply or not edits:return
    K.CreateMutexW.argtypes=[c.c_void_p,w.BOOL,w.LPCWSTR];K.CreateMutexW.restype=w.HANDLE
    K.WaitForSingleObject.argtypes=[w.HANDLE,w.DWORD];K.WaitForSingleObject.restype=w.DWORD
    K.ReleaseMutex.argtypes=[w.HANDLE];K.ReleaseMutex.restype=w.BOOL
    K.WriteProcessMemory.argtypes=[w.HANDLE,c.c_void_p,c.c_void_p,c.c_size_t,c.POINTER(c.c_size_t)];K.WriteProcessMemory.restype=w.BOOL
    mutex=K.CreateMutexW(None,False,f'Local\\REDMOD.PatchCoordinator.v1.{snapshot["pid"]}')
    if not mutex:raise c.WinError(c.get_last_error())
    owned=False;memory=None
    try:
        owned=K.WaitForSingleObject(mutex,10000) in (0,0x80)
        if not owned:raise RuntimeError('Another project modification is active')
        game=find_game()
        if game[0]!=snapshot['pid'] or hex(game[1])!=snapshot['base']:raise RuntimeError('Process identity changed')
        memory=Writer(*game[:3])
        for rva,code in NATIVE_GUARDS.items():
            expected=bytes.fromhex(code)
            if memory.read(game[1]+rva,len(expected))!=expected:raise RuntimeError(f'Native evidence mismatch at {rva:x}')
        record['status']='applying';save()
        record['writes']=transaction(memory,snapshot,edits)
        record['status']='written_and_readback_verified';save()
    except Exception as exc:
        record['status']='failed';record['error']=str(exc);save();raise
    finally:
        if memory:memory.close()
        if owned:K.ReleaseMutex(mutex)
        K.CloseHandle(mutex)
    after=capture(selection)
    if plan(after):raise RuntimeError('Post-capture is not idempotent; inspect transaction report')
    record['after']=after;record['status']='both_realms_verified_idempotent';save()
    print('Added requested gears. Equip the three items in-game; save only if desired.')
if __name__=='__main__':main()
