import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from load_native_trial import known_steam_chain, OVERLAY, OVERLAY_HASH, OVERLAY_PREFIX


class LoaderChainTests(unittest.TestCase):
    def test_only_exact_existing_overlay_chain(self):
        remote=0x70000000; bridge=0x70001000; overlay_base=0x60000000
        target=overlay_base+0xad730
        local=bytes.fromhex('48ff2569470600')+b'\xcc'*25
        raw=b'\xe9'+(bridge-remote-5).to_bytes(4,'little',signed=True)+local[5:]
        thunk=b'\xff\x25\x00\x00\x00\x00'+target.to_bytes(8,'little')
        for mode in range(7):
            with self.subTest(mode=mode):
                mapped=[{'path':OVERLAY,'base':overlay_base,'size':0x200000}]
                data={bridge:thunk,target:OVERLAY_PREFIX}; code=raw; digest=OVERLAY_HASH
                if mode==1: code=b'\x90'+raw[1:]
                if mode==2: data[bridge]=b'\x90'*14
                if mode==3: mapped[0]['path']=Path(r'E:\unrecognized.dll')
                if mode==4: mapped[0]['base']+=8
                if mode==5: digest='bad hash'
                if mode==6: data[target]=b'\x90'*32
                self.assertEqual(known_steam_chain(remote,code,local,mapped,
                    lambda p,n:data.get(p,b'')[:n],lambda _:digest),mode==0)

    def test_relative_bridge_to_same_verified_overlay(self):
        remote=0x70000000;bridge=0x70001000;overlay_base=0x60000000;target=overlay_base+0xad730
        local=bytes.fromhex('48ff2569470600')+b'\xcc'*25
        raw=b'\xe9'+(bridge-remote-5).to_bytes(4,'little',signed=True)+local[5:]
        thunk=b'\xe9'+(target-bridge-5).to_bytes(4,'little',signed=True)+b'\0'*9
        for mode in range(9):
            with self.subTest(mode=mode):
                mapped=[{'path':OVERLAY,'base':overlay_base,'size':0x200000}]
                data={bridge:thunk,target:OVERLAY_PREFIX};code=raw;digest=OVERLAY_HASH
                if mode==1:data[bridge]=thunk[:5]+b'\x90'*9
                if mode==2:data[bridge]=thunk[:5]
                if mode==3:data[bridge]=b'\xe9'+(target-bridge-4).to_bytes(4,'little',signed=True)+b'\0'*9
                if mode==4:digest='bad hash'
                if mode==5:mapped[0]['path']=Path(r'E:\unrecognized.dll')
                if mode==6:data[target]=b'\x90'*32
                if mode==7:code=raw[:-1]+b'\x90'
                if mode==8:code=raw[:5]
                self.assertEqual(known_steam_chain(remote,code,local,mapped,
                    lambda p,n:data.get(p,b'')[:n],lambda _:digest),mode==0)


if __name__=='__main__':
    unittest.main()
