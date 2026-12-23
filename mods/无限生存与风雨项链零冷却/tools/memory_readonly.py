"""One read-only observation of an already running CrimsonDesert.exe.

Does not start the game, inject code, install hooks, send keys, write process
memory, or change source files. Prints and saves an explicit unavailable result
when there is no running game. Candidate object offsets remain unverified.
"""
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
from pathlib import Path
import struct
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
K=c.WinDLL('kernel32',use_last_error=True)
INVALID=c.c_void_p(-1).value


class ProcessEntry(c.Structure):
    _fields_=[('size',w.DWORD),('usage',w.DWORD),('pid',w.DWORD),('heap',c.c_size_t),
              ('module',w.DWORD),('threads',w.DWORD),('parent',w.DWORD),('priority',w.LONG),
              ('flags',w.DWORD),('name',w.WCHAR*260)]


class ModuleEntry(c.Structure):
    _fields_=[('size',w.DWORD),('module',w.DWORD),('pid',w.DWORD),('global_usage',w.DWORD),
              ('process_usage',w.DWORD),('base',c.c_void_p),('image_size',w.DWORD),
              ('handle',w.HMODULE),('name',w.WCHAR*256),('path',w.WCHAR*260)]


K.CreateToolhelp32Snapshot.argtypes=[w.DWORD,w.DWORD];K.CreateToolhelp32Snapshot.restype=w.HANDLE
K.CloseHandle.argtypes=[w.HANDLE];K.CloseHandle.restype=w.BOOL
K.Process32FirstW.argtypes=[w.HANDLE,c.POINTER(ProcessEntry)];K.Process32FirstW.restype=w.BOOL
K.Process32NextW.argtypes=[w.HANDLE,c.POINTER(ProcessEntry)];K.Process32NextW.restype=w.BOOL
K.Module32FirstW.argtypes=[w.HANDLE,c.POINTER(ModuleEntry)];K.Module32FirstW.restype=w.BOOL
K.Module32NextW.argtypes=[w.HANDLE,c.POINTER(ModuleEntry)];K.Module32NextW.restype=w.BOOL
K.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];K.OpenProcess.restype=w.HANDLE
K.ReadProcessMemory.argtypes=[w.HANDLE,c.c_void_p,c.c_void_p,c.c_size_t,c.POINTER(c.c_size_t)]
K.ReadProcessMemory.restype=w.BOOL


def snapshot(kind,pid=0):
    handle=K.CreateToolhelp32Snapshot(kind,pid)
    if handle==INVALID:raise c.WinError(c.get_last_error())
    return handle


def find_game():
    handle=snapshot(2);entry=ProcessEntry();entry.size=c.sizeof(entry);matches=[]
    try:
        ok=K.Process32FirstW(handle,c.byref(entry))
        if not ok and c.get_last_error()!=18:raise c.WinError(c.get_last_error())
        while ok:
            if entry.name.lower()=='crimsondesert.exe':matches.append(entry.pid)
            ok=K.Process32NextW(handle,c.byref(entry))
        if c.get_last_error()!=18:raise c.WinError(c.get_last_error())
    finally:K.CloseHandle(handle)
    if len(matches)>1:raise RuntimeError('Multiple game processes: ambiguous target')
    if not matches:return None
    pid=matches[0];handle=snapshot(0x18,pid);entry=ModuleEntry();entry.size=c.sizeof(entry)
    try:
        ok=K.Module32FirstW(handle,c.byref(entry))
        while ok:
            if entry.name.lower()=='crimsondesert.exe':return pid,int(entry.base),entry.image_size,entry.path
            ok=K.Module32NextW(handle,c.byref(entry))
    finally:K.CloseHandle(handle)
    raise RuntimeError('Game module unavailable')


class Reader:
    def __init__(self,pid,base,size):
        # PROCESS_VM_READ only; no write/operation/create-thread permissions.
        self.handle=K.OpenProcess(0x0010,False,pid)
        if not self.handle:raise c.WinError(c.get_last_error())
        self.base,self.size,self.bytes_read=base,size,0
    def close(self):K.CloseHandle(self.handle)
    def read(self,address,length):
        if address<0x10000 or address+length>0x0000800000000000 or not 0<length<=512:
            raise ValueError('Rejected memory address or read length')
        if self.bytes_read+length>65536:raise ValueError('Observation read budget exceeded')
        buffer=c.create_string_buffer(length);done=c.c_size_t()
        if not K.ReadProcessMemory(self.handle,address,buffer,length,c.byref(done)) or done.value!=length:
            raise c.WinError(c.get_last_error())
        self.bytes_read+=length
        return buffer.raw
    def ptr(self,address):return struct.unpack('<Q',self.read(address,8))[0]
    def rtti(self,address):
        vtable=self.ptr(address)
        if not self.base<=vtable<self.base+self.size:raise ValueError('Vtable outside game image')
        locator=self.ptr(vtable-8)
        if not self.base<=locator<self.base+self.size-24:raise ValueError('Invalid RTTI locator')
        signature,offset,cd_offset,type_rva,class_rva,self_rva=struct.unpack('<6I',self.read(locator,24))
        if signature!=1 or locator-self_rva!=self.base or not 0<type_rva<self.size-144:
            raise ValueError('RTTI image relationship not verified')
        typename=self.read(self.base+type_rva+16,128).split(b'\0',1)[0].decode('ascii')
        if not typename.startswith('.?A'):raise ValueError('Invalid MSVC type name')
        return {'type':typename,'subobject_offset':offset,'vtable_rva':hex(vtable-self.base)}


def inspect_actor(reader, user, actor):
    """Bounded read-only component survey; never promotes a capability."""
    result={'components':[], 'identity':'Unknown', 'stable':False}
    if reader.rtti(actor)['type']!='.?AVClientChildOnlyInGameActor@pa@@':
        raise ValueError('Unexpected actor type')
    table=reader.ptr(actor+0x68)
    raw=reader.read(table,64*8)
    control=[]
    for slot,ptr in enumerate(struct.unpack('<64Q',raw)):
        if ptr<0x10000:continue
        try:kind=reader.rtti(ptr)
        except (OSError,ValueError,UnicodeError):continue
        result['components'].append({'slot':slot,'address':hex(ptr),'rtti':kind})
        if kind['type']=='.?AVClientCharacterControlActorComponent@pa@@':control.append(ptr)
    unique=set(control)
    if len(unique)==1:
        try:
            holder=reader.ptr(next(iter(unique))+0x40)
            string=reader.ptr(holder+0x38)
            data=reader.read(string,32)
            length,capacity=struct.unpack_from('<QQ',data,16)
            if 0<length<=159 and length<=capacity<=1048576:
                buffer=struct.unpack_from('<Q',data)[0] if capacity>=16 else string
                encoded=reader.read(buffer,length+1)
                if encoded[-1]!=0:raise ValueError('Appearance path lacks terminator')
                path=encoded[:-1].decode('ascii')
                result['appearance_layout']='MSVC-compatible length/capacity'
            else:
                # The reference resolver also supports a pointer-backed string
                # without assuming standard-library length/capacity fields.
                buffer=struct.unpack_from('<Q',data)[0]
                if not 0x10000<=buffer<0x0000800000000000:
                    raise ValueError('Appearance buffer is not a plausible pointer')
                encoded=reader.read(buffer,160)
                if b'\0' not in encoded:raise ValueError('Appearance path exceeds read limit')
                path=encoded.split(b'\0',1)[0].decode('ascii')
                result['appearance_layout']='bounded pointer-backed ASCII; container layout unknown'
            if not path.startswith('character/appearance/') or not path.endswith('.app_xml'):
                raise ValueError('Unexpected appearance resource path')
            result['appearance_path']=path
            matches=[name for segment,name in [('/cd_phm_macduff/','Kliff'),('/cd_phw_damian/','Damiane'),('/cd_phm_oongka/','Oongka')] if segment in path]
            if len(matches)==1:result['identity']=matches[0]
        except (OSError,ValueError,UnicodeError) as exc:result['appearance_error']=str(exc)
    else:result['appearance_error']='Expected one unique character-control component'
    # Re-read published links to reject replacement during this survey.
    result['stable']=reader.ptr(user+0xd8)==actor and reader.ptr(actor+0x68)==table and reader.read(table,512)==raw
    if not result['stable']:result['identity']='Unknown'
    return result


def inspect():
    game=find_game()
    if game is None:return {'status':'not_running','detail':'No game started or modified. Runtime validation requires an already running test environment.'}
    pid,base,size,path=game
    expected=json.loads((ROOT/'research/executable_inspection.json').read_text(encoding='utf-8'))['sha256']
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):digest.update(chunk)
    if digest.hexdigest()!=expected:raise RuntimeError('Game build changed; update static research first')
    scan=json.loads((ROOT/'research/runtime_candidate_scan.json').read_text(encoding='utf-8'))
    candidates=[p for p in scan['patterns'] if p['role']=='WorldSystem' and len(p['hits'])==1]
    globals_={int(p['hits'][0]['global_pointer_rva'],16) for p in candidates}
    if len(candidates)<2 or len(globals_)!=1:raise RuntimeError('World anchor agreement not established')
    result={'status':'observed_candidates_only','pid':pid,'module_path':path,'module_base':hex(base),'objects':[]}
    reader=Reader(pid,base,size)
    try:
        for p in candidates:
            hit=p['hits'][0];raw=reader.read(base+int(hit['match_rva'],16),len(p['pattern'].split()))
            if any('?' not in token and raw[i]!=int(token,16) for i,token in enumerate(p['pattern'].split())):
                raise RuntimeError('Live world-anchor bytes differ from static evidence')
        world=reader.ptr(base+next(iter(globals_)))
        current=world
        addresses={}
        # Nominal layout from cdcore/controlled_char.hpp. This is a diagnostic
        # walk: observations do not certify those offsets or enable any feature.
        for label,offset in [('world',None),('actor_manager',0x30),('user_actor',0x58),('controlled_actor',0xd8)]:
            if offset is not None:current=reader.ptr(current+offset)
            item={'candidate':label,'address':hex(current),'nominal_offset':offset}
            try:item['rtti']=reader.rtti(current)
            except (OSError,ValueError,UnicodeError) as exc:item['rtti_error']=str(exc)
            result['objects'].append(item)
            addresses[label]=current
            if current<0x10000:break
        if addresses.get('controlled_actor',0)>=0x10000:
            try:result['actor_survey']=inspect_actor(reader,addresses['user_actor'],addresses['controlled_actor'])
            except (OSError,ValueError,UnicodeError) as exc:result['actor_survey']={'error':str(exc)}
        result['bytes_read']=reader.bytes_read
    finally:reader.close()
    return result


def main():
    try:result=inspect()
    except Exception as exc:result={'status':'unavailable','detail':str(exc)}
    result['observed_at_utc']=datetime.now(timezone.utc).isoformat()
    if result['status']=='observed_candidates_only':
        history=ROOT/'research/runtime_observations'
        history.mkdir(exist_ok=True)
        (history/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'research/latest_runtime_observation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result['status']!='observed_candidates_only':raise SystemExit(2)


if __name__=='__main__':main()
