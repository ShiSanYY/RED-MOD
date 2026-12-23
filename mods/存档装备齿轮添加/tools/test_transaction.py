import unittest
from test_gear_plan import fixture
from gear_plan import plan
from apply_once import transaction

class Memory:
    def __init__(self,s,fail_at=None):
        self.data={};self.writes=0;self.fail_at=fail_at
        for realm in ('server','client'):
            for item in s[realm]['items']:
                for field,raw in [('address','raw'),('socket_address','sockets')]:
                    self.data.update({int(item[field],16)+i:b for i,b in enumerate(bytes.fromhex(item[raw]))})
    def read(self,at,n):return bytes(self.data[at+i] for i in range(n))
    def write(self,at,b):
        self.writes+=1
        if self.writes==self.fail_at:
            self.data[at]=b[0]
            raise OSError('Simulated partial write')
        self.data.update({at+i:v for i,v in enumerate(b)})

class Cases(unittest.TestCase):
    def test_success_exact_fields(self):
        s=fixture();p=plan(s);m=Memory(s);before=dict(m.data)
        self.assertEqual(transaction(m,s,p),8)
        allowed={int(e['address'],16)+i for e in p for i in range(5)}
        self.assertTrue(all(k in allowed for k,v in m.data.items() if before[k]!=v))
    def test_partial_failure_rolls_back(self):
        for fail in range(1,9):
            s=fixture();m=Memory(s,fail);before=dict(m.data)
            with self.assertRaises(RuntimeError):transaction(m,s,plan(s))
            self.assertEqual(before,m.data)
    def test_identity_change_no_write(self):
        s=fixture();m=Memory(s);m.data[int(s['client']['items'][0]['address'],16)]=99
        with self.assertRaises(RuntimeError):transaction(m,s,plan(s))
        self.assertEqual(m.writes,0)
if __name__=='__main__':unittest.main()
