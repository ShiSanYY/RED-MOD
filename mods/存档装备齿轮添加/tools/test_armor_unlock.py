import copy,struct,unittest
from test_gear_plan import fixture
from test_transaction import Memory
from gear_plan import plan,plan_with_armor_unlock
from apply_once import transaction

def closed():
    s=fixture()
    for realm in ('client','server'):
        item=s[realm]['items'][2];item['unlocked']=0;item['row']=5433;item['key']='Mercenary_Leather_Armor'
        item['sockets']='ffff0000ff02ffff0000ff00ffff0000ff00ffff0000ff00ffff0000ff00'
        b=bytearray.fromhex(item['raw']);b[0x70]=0;struct.pack_into('<H',b,8,5433);item['raw']=b.hex()
    return s

class Cases(unittest.TestCase):
    def test_open_and_add_exactly(self):
        s=closed();m=Memory(s);before=dict(m.data);p=plan_with_armor_unlock(s)
        self.assertEqual(len(p),10);self.assertEqual(transaction(m,s,p),10)
        allowed={int(e['address'],16)+i for e in p for i in range(len(bytes.fromhex(e['after'])))}
        self.assertTrue(all(k in allowed for k,v in m.data.items() if before[k]!=v))
        after=copy.deepcopy(s)
        for realm in ('client','server'):
            for i in after[realm]['items']:
                i['raw']=m.read(int(i['address'],16),0xc8).hex();i['unlocked']=bytes.fromhex(i['raw'])[0x70]
                i['sockets']=m.read(int(i['socket_address'],16),30).hex()
        self.assertEqual(plan(after),[]);self.assertEqual(plan_with_armor_unlock(after),[])
    def test_all_partial_failure_positions(self):
        for n in range(1,11):
            s=closed();m=Memory(s,n);before=dict(m.data)
            with self.assertRaises(RuntimeError):transaction(m,s,plan_with_armor_unlock(s))
            self.assertEqual(m.data,before)
    def test_unknown_armor_refused(self):
        s=closed();s['client']['items'][2]['key']='Unknown'
        with self.assertRaises(ValueError):plan_with_armor_unlock(s)
    def test_unexpected_locked_content_refused(self):
        s=closed();i=s['client']['items'][2];b=bytearray.fromhex(i['sockets']);b[0]=42;i['sockets']=b.hex()
        with self.assertRaises(ValueError):plan_with_armor_unlock(s)
    def test_equipped_refused(self):
        s=closed();s['client']['items'][2]['location']='equipped'
        with self.assertRaises(ValueError):plan_with_armor_unlock(s)
if __name__=='__main__':unittest.main()
