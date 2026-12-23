"""Regression fixtures: no process access or game writes."""
import copy, struct, unittest
from gear_plan import plan

def fixture():
    data={'differences':[],'gear_definitions':{g:{'endurance':100} for g in (3381,3370,3386)}}
    for r,base in [('client',0x100000),('server',0x200000)]:
        data[r]={'items':[]}
        for tag,opened in [(0,3),(13,5),(4,2)]:
            raw=bytearray(0xc8);struct.pack_into('<QH',raw,0,100+tag,500+tag);struct.pack_into('<q',raw,16,1);raw[0x70]=opened
            sockets=b''.join(struct.pack('<HHBB',3393 if i==0 and tag!=4 else 3376 if i==1 and tag!=4 else 65535,100,i if i<2 and tag!=4 else 255,0x46) for i in range(5))
            data[r]['items'].append(dict(tag=tag,row=500+tag,instance=100+tag,location='bag',raw=raw.hex(),sockets=sockets.hex(),unlocked=opened,address=hex(base+tag*0x100),socket_address=hex(base+0x10000+tag*0x100)))
    return data

class Cases(unittest.TestCase):
    def test_exact_additions_preserve_other_bytes_and_repeat(self):
        s=fixture();original=copy.deepcopy(s);p=plan(s);self.assertEqual(len(p),8)
        for edit in p:
            item=next(i for i in s[edit['realm']]['items'] if i['tag']==edit['tag'])
            b=bytearray.fromhex(item['sockets']);at=edit['slot']*6;b[at:at+5]=bytes.fromhex(edit['after']);item['sockets']=b.hex()
        self.assertEqual(plan(s),[])
        for realm in ('client','server'):
            for a,b in zip(original[realm]['items'],s[realm]['items']):
                self.assertEqual(a['raw'],b['raw'])
                self.assertEqual(bytes.fromhex(a['sockets'])[5::6],bytes.fromhex(b['sockets'])[5::6])
                if a['tag']!=4:self.assertEqual(a['sockets'][:24],b['sockets'][:24])
    def test_refuses_equipped(self):
        s=fixture();s['client']['items'][0]['location']='equipped'
        with self.assertRaises(ValueError):plan(s)
    def test_refuses_locked_slots(self):
        s=fixture()
        for r in ('client','server'):
            i=s[r]['items'][2];i['unlocked']=0;b=bytearray.fromhex(i['raw']);b[0x70]=0;i['raw']=b.hex()
        with self.assertRaises(ValueError):plan(s)
    def test_refuses_desync_and_alias(self):
        s=fixture();s['differences']=['mismatch']
        with self.assertRaises(ValueError):plan(s)
        s=fixture();s['client']['items'][0]['socket_address']=s['server']['items'][0]['socket_address']
        with self.assertRaises(ValueError):plan(s)
    def test_zero_placeholder_is_empty(self):
        s=fixture()
        for r in ('client','server'):
            i=s[r]['items'][0];b=bytearray.fromhex(i['sockets']);b[12:14]=b'\0\0';i['sockets']=b.hex()
        self.assertEqual(len(plan(s)),8)
if __name__=='__main__':unittest.main()
