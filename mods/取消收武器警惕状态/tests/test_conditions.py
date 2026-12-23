import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from decode_graph_conditions import expression, uint

def token(code):return {'opcode':code,'payload_hex':''}

class Conditions(unittest.TestCase):
    def test_nested_prefix(self):
        t=expression(list(map(token,[0x273,0xef,0x275,0x121])))
        self.assertEqual(t['operator'],'AND')
        self.assertEqual(t['children'][1]['operator'],'NOT')
    def test_or(self):self.assertEqual(expression(list(map(token,[0x274,1,2])))['operator'],'OR')
    def test_truncated(self):
        with self.assertRaises(ValueError):expression(list(map(token,[0x273,1])))
    def test_unknown_operator(self):
        with self.assertRaises(ValueError):expression([token(0x272)])
    def test_extra_tokens(self):
        with self.assertRaises(ValueError):expression(list(map(token,[1,2])))
    def test_negative_offset(self):
        with self.assertRaises(ValueError):uint(bytes(4),-1)

if __name__=='__main__':unittest.main()
