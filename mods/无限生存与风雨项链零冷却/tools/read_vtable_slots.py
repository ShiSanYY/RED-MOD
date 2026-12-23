import argparse,json,struct
import pefile
from static_survey import ROOT
p=argparse.ArgumentParser();p.add_argument('--table',required=True,type=lambda x:int(x,0));p.add_argument('--slot',required=True,action='append',type=lambda x:int(x,0));a=p.parse_args()
pe=pefile.PE(str(ROOT/'research/binary_copy/CrimsonDesert.exe'),fast_load=True)
print(json.dumps([{'table':hex(a.table),'slot':hex(s),'target':hex(struct.unpack('<Q',pe.get_data(a.table+s,8))[0]-pe.OPTIONAL_HEADER.ImageBase)} for s in a.slot],indent=2))
