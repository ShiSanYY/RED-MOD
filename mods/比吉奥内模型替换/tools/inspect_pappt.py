from pathlib import Path
import struct
ROOT=Path(__file__).resolve().parents[1]
b=(ROOT/'research/assets/character/bin__/partprefabtable.pappt').read_bytes()
p=12
def string():
 global p
 n=b[p];p+=1

 s=b[p:p+n];p+=n
 assert s[-1:]==b'\0',(p,s)
 return s[:-1].decode('utf-8')
count=struct.unpack_from('<I',b,8)[0]
rows=[]
try:
 for i in range(count):
  start=p
  name,folder,socket=string(),string(),string()
  flag0=b[p];p+=1; extra=string(); flag1=b[p];p+=1; flags=bytes([flag0,flag1])
  n=b[p];p+=1
  parts=[]
  for _ in range(n):
   part=string();flag=b[p];p+=1;parts.append((part,flag))
  rows.append((name,folder,socket,flags.hex(),parts,start,p))
 print('parsed',len(rows),'offset',hex(p),'tail',len(b)-p)
 print(rows[-1])
except Exception as e:
 print('failed row',len(rows),'start',hex(start),'at',hex(p),repr(e),'bytes',repr(b[start:start+220]))
 print('previous',rows[-2:])


