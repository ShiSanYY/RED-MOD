"""Survey-tool bounds and stale-object tests; synthetic data is NOT native evidence."""
from pathlib import Path
import struct, sys, unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from probe_horse_stamina import resources

class Memory:
    def __init__(self): self.data={};self.calls=0;self.fail=0
    def put(self,p,data):self.data.update({p+i:v for i,v in enumerate(data)})
    def ptr(self,p):return struct.unpack('<Q',self.read(p,8))[0]
    def read(self,p,n):
        self.calls+=1
        if self.calls==self.fail:raise OSError('injected failed read')
        return bytes(self.data[p+i] for i in range(n))
    def rtti(self,p):return {'type':'synthetic status; not engine verification'}

def fixture():
    m=Memory()
    for at,value in [(0x10068,0x20000),(0x20020,0x30000),(0x30008,0x10000),
                     (0x30018,0x40000),(0x40000,0x30000),(0x40058,0x50000)]:
        m.put(at,struct.pack('<Q',value))
    m.put(0x40060,struct.pack('<I',1))
    raw=bytearray(0x90);struct.pack_into('<i',raw,0,22)
    for off,value in [(8,700),(0x18,1000),(0x20,50),(0x28,0)]:struct.pack_into('<q',raw,off,value)
    m.put(0x50000,raw)
    return m

class Tests(unittest.TestCase):
    def test_values_preserve_raw(self):
        row=resources(fixture(),0x10000)['rows'][0]
        self.assertEqual((row['type'],row['current'],row['maximum'],row['extra'],row['minimum']),(22,700,1000,50,0))
        self.assertEqual(len(bytes.fromhex(row['raw'])),0x90)
    def test_count_bounds(self):
        for n in (0,65,0xffffffff):
            m=fixture();m.put(0x40060,struct.pack('<I',n))
            with self.assertRaisesRegex(ValueError,'count'):resources(m,0x10000)
    def test_wrong_owner(self):
        m=fixture();m.put(0x30008,struct.pack('<Q',0x99999))
        with self.assertRaisesRegex(ValueError,'reciprocal'):resources(m,0x10000)
    def test_disconnected_root(self):
        m=fixture();m.put(0x40000,struct.pack('<Q',0x99999))
        with self.assertRaisesRegex(ValueError,'reciprocal'):resources(m,0x10000)
    def test_every_read_failure(self):
        m=fixture();resources(m,0x10000)
        for i in range(1,m.calls+1):
            bad=fixture();bad.fail=i
            with self.assertRaises(OSError):resources(bad,0x10000)
    def test_replaced_entries(self):
        m=fixture();original=m.read
        def changing(p,n):
            data=original(p,n)
            if n==0x90:m.put(0x40058,struct.pack('<Q',0x60000))
            return data
        m.read=changing
        with self.assertRaisesRegex(ValueError,'changed'):resources(m,0x10000)

if __name__=='__main__':unittest.main()
