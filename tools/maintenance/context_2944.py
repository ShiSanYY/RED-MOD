from audit_2944 import *
import bisect
def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 old.parse_data_directories(directories=[3]);bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in old.DIRECTORY_ENTRY_EXCEPTION);starts=[x[0] for x in bounds]
 md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
 for arg in sys.argv[1:]:
  addr=int(arg,16);idx=bisect.bisect_right(starts,addr)-1;begin,end=bounds[idx]
  print('\nSITE',hex(addr),'FUNCTION',hex(begin),hex(end))
  for i in md.disasm(old.get_data(max(begin,addr-32),min(400,end-max(begin,addr-32))),max(begin,addr-32)):print(hex(i.address),i.mnemonic,i.op_str)
if __name__=='__main__':main()
