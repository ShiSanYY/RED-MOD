"""Static 2949 code/RTTI evidence only. Does not execute game code."""
from pathlib import Path
import argparse,bisect,hashlib,json,re,struct
import pefile
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
MOD=Path(__file__).resolve().parents[1];OUT=MOD/'research/replay'
GAME=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['types','dump','xrefs']);ap.add_argument('values',nargs='+');args=ap.parse_args()
    data=GAME.read_bytes();assert hashlib.sha256(data).hexdigest()=='a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a'
    pe=pefile.PE(data=data,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
    sections=[(s.VirtualAddress,s.get_data(),bool(s.Characteristics&0x20000000)) for s in pe.sections]
    def hits(buf,needle):
        at=buf.find(needle)
        while at>=0:yield at;at=buf.find(needle,at+1)
    def executable(at):return any(r<=at<r+len(b) for r,b,c in sections if c)
    if args.mode=='types':
        rows=[]
        for name in args.values:
            for at in hits(data,('.?AV'+name+'@pa@@\0').encode()):
                typ=pe.get_rva_from_offset(at)-16
                for sr,sb,code in sections:
                    if code:continue
                    for off in hits(sb,struct.pack('<I',typ)):
                        if off<12:continue
                        col=sr+off-12
                        sig,objoff,cd,td,ch,selfr=struct.unpack('<6I',pe.get_data(col,24))
                        if sig!=1 or td!=typ or selfr!=col:continue
                        for vr,vb,vc in sections:
                            if vc:continue
                            for vp in hits(vb,struct.pack('<Q',base+col)):
                                table=vr+vp+8
                                if table%8:continue
                                funcs=[]
                                for slot in range(96):
                                    target=struct.unpack('<Q',pe.get_data(table+slot*8,8))[0]-base
                                    if not executable(target):break
                                    funcs.append(hex(target))
                                rows.append({'name':name,'type':hex(typ),'col':hex(col),'object_offset':objoff,'vtable':hex(table),'functions':funcs})
        (OUT/'RESET-TYPES.json').write_text(json.dumps(rows,indent=2),encoding='utf8');print(json.dumps(rows))
    elif args.mode=='xrefs':
        targets={int(v,16) for v in args.values};rows=[]
        for sr,b,code in sections:
            if not code:continue
            for hit in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]|[\xe8\xe9]',b):
                i=hit.start();n=5 if b[i] in (0xe8,0xe9) else 7
                if i+n>len(b):continue
                t=sr+i+n+struct.unpack_from('<i',b,i+n-4)[0]
                if t in targets:rows.append({'at':hex(sr+i),'target':hex(t),'kind':'branch' if n==5 else 'lea'})
        (OUT/('XREF-'+args.values[0]+'.json')).write_text(json.dumps(rows,indent=2));print(json.dumps(rows))
    else:
        dd=pe.OPTIONAL_HEADER.DATA_DIRECTORY[3];pd=pe.get_data(dd.VirtualAddress,dd.Size)
        bounds=sorted(struct.iter_unpack('<III',pd[:len(pd)//12*12]));starts=[r[0] for r in bounds];md=Cs(CS_ARCH_X86,CS_MODE_64)
        for value in args.values:
            address=int(value,16);idx=bisect.bisect_right(starts,address)-1;a,b,_=bounds[idx]
            leaf=not (a<=address<b)
            if leaf:a,b=address,address+128
            assert b-a<200000
            lines=[]
            for ins in md.disasm(pe.get_data(a,b-a),a):
                s=f'{ins.address:x} {ins.mnemonic} {ins.op_str}'
                if ins.mnemonic=='lea' and 'rip +' in ins.op_str:
                    try:
                        t=ins.address+ins.size+int(ins.op_str.split('rip + ')[1].split(']')[0],16);raw=pe.get_data(t,240).split(b'\0')[0]
                        if len(raw)>4 and all(c>=32 or c in (9,10,13) for c in raw):s+=' ; '+raw.decode('utf8')
                    except (ValueError,UnicodeError):pass
                lines.append(s)
                if leaf and ins.mnemonic in ('ret','jmp'):break
            dest=OUT/f'CODE-{a:x}.txt';dest.write_text('\n'.join(lines),encoding='utf8');print(dest,hex(a),hex(b),len(lines))
if __name__=='__main__':main()
