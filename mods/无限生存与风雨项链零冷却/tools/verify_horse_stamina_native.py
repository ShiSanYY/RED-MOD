"""Independent native evidence; this does not assert a live horse resource layout."""
from prepare_horse_stamina import *
import sys, struct

def main():
    sys.path.insert(0,str(ROOT/'tools/maintenance'))
    from resource_2944 import extract
    assets={}
    for suffix in ['staticinfoheader','staticinfobody']:
        name='gamedata/binarystaticinfo__/bin/statusinfo.'+suffix
        assets[suffix]=extract(MOD.name,'0008',name)
    header=assets['staticinfoheader'];body=assets['staticinfobody']
    count=struct.unpack_from('<H',header)[0];prefix=len(header)-count*8
    assert prefix in (2,4)
    rows=[struct.unpack_from('<II',header,prefix+i*8) for i in range(count)]
    found=[]
    for i,(key,offset) in enumerate(rows):
        record=body[offset:rows[i+1][1] if i+1<count else len(body)]
        if key!=1000026: continue
        n=struct.unpack_from('<I',record,4)[0];name=record[8:8+n].rstrip(b'\0').decode('ascii')
        index=struct.unpack_from('<I',record,10+n)[0]
        assert name=='Stamina' and index==i
        found.append({'key':key,'name':name,'row':i,'record_sha256':sha(record),'raw':record.hex()})
    assert len(found)==1 and found[0]['row']==22
    data=GAME.read_bytes();assert sha(data)==EXPECTED
    pe=pefile.PE(data=data,fast_load=True)
    # Bytes taken from independently inspected native listings, not implementation constants.
    evidence={
      'resource_stride_0x90':(0x17addaf,'488d04d248c1e00448034658'),
      'upper_bound_maximum_plus_extra':(0xcaf7105,'4c8d71184889cf488b49204c89c349030e'),
      'current_value_store':(0xcaf7225,'48895f08'),
      'evaluated_current_value':(0x17b40ec,'488b4308488907'),
    }
    checks=[]
    for name,(rva,expected) in evidence.items():
        raw=pe.get_data(rva,len(bytes.fromhex(expected)));assert raw.hex()==expected
        checks.append({'meaning':name,'rva':hex(rva),'bytes':raw.hex()})
    save(OUT/'NATIVE-EVIDENCE.json',{'game_sha256':EXPECTED,
         'status_table':{k:sha(v) for k,v in assets.items()},'stamina':found[0],
         'native_checks':checks,'horse_status_layout_verified':False,
         'horse_client_server_relationship_verified':False,
         'horse_consumption_path_verified':False,'gameplay_verified':False})
    print('PASS current-table Stamina key 1000026 / row 22; four native layout checks. Horse mapping still requires live evidence.')

if __name__=='__main__':main()
