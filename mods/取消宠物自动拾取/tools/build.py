"""Validate a semantic JSON patch against current original condition records."""
from pathlib import Path
import json,hashlib,struct,sys
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 research=MOD/'research/update-2944';out=MOD/'build/game-2944';out.mkdir(parents=True,exist_ok=True)
 b=(research/'conditioninfo.staticinfobody').read_bytes();h=(research/'conditioninfo.staticinfoheader').read_bytes()
 n=int.from_bytes(h[:2],'little');assert len(h)==2+n*8
 rows=[struct.unpack_from('<II',h,2+i*8) for i in range(n)]
 assert len({k for k,o in rows})==n and [o for k,o in rows]==sorted({o for k,o in rows})
 records={k:b[o:rows[i+1][1] if i+1<n else len(b)] for i,(k,o) in enumerate(rows)}
 def split(r):
  key,size=struct.unpack_from('<II',r);name=r[8:8+size];assert b'\0' not in name
  return key,name.decode(),r[8+size:]
 target=records[1000069];key,name,condition=split(target)
 assert name=='InteractionTarget_PetLooting'
 # Independent native donor establishes exact false-tree encoding and tail flags.
 donor=records[1010770];_,donor_name,false=split(donor)
 assert donor_name=='!CheckNone(), parserType:0'
 assert false==bytes.fromhex('00020302000100000c000000')+b'!CheckNone()\0'
 original=MOD/'research/original/Disable_Pet_Loot_Collection.json';patch=json.loads(original.read_text('utf-8-sig'))
 assert patch['format']==3 and patch['allow_partial_apply'] is False
 assert len(patch['targets'])==1 and patch['targets'][0]['file']=='conditioninfo.pabgb'
 intents=patch['targets'][0]['intents'];assert len(intents)==2
 assert all(i['op']=='set' and i['key']==key and i['entry']==name for i in intents)
 assert {i['field'] for i in intents}=={'game_condition','original_string'}
 gc=next(i['new'] for i in intents if i['field']=='game_condition')
 assert gc=={'kind':'decoded','tail_a':1,'tail_b':0,'tail_c':0,'tree':{'case':'UnaryOp','child':{'case':'ConditionData','data':{'base':{'tag':2},'option_block':None,'variant':{'type':'ConditionData_CheckNone'}}}}}
 assert next(i['new'] for i in intents if i['field']=='original_string')=='!CheckNone()'
 patched=target[:8+int.from_bytes(target[4:8],'little')]+false
 assert split(patched)[1:]==(name,false)
 # Rebuild only a research fixture and verify every other record remains byte-identical.
 changed={**records,key:patched};body=bytearray();header=bytearray(h[:2])
 for k,_ in rows:header.extend(struct.pack('<II',k,len(body)));body.extend(changed[k])
 assert sum(records[k]!=changed[k] for k in records)==1
 decoded_rows=[struct.unpack_from('<II',header,2+i*8) for i in range(n)]
 decoded={k:bytes(body[o:decoded_rows[i+1][1] if i+1<n else len(body)]) for i,(k,o) in enumerate(decoded_rows)}
 assert decoded==changed and [k for k in decoded if decoded[k]!=records[k]]==[key]
 (research/'patched-fixture.staticinfobody').write_bytes(body)
 (research/'patched-fixture.staticinfoheader').write_bytes(header)
 info=patch['modinfo'];info.update(title='取消宠物自动拾取',version='1.1.0',game_version='2.03.00',baseline_sha256=sha(b),status='2944 local validation passed; gameplay verification pending',description='关闭宠物自动拾取，目标仅为 InteractionTarget_PetLooting；手动拾取待游戏对照验收。基于 Quackers24 原作，由本项目维护2944适配。')
 info['author']='Quackers24';info['maintainer']='RED MOD project';info['game_exe_version']='1.0.0.2944'
 filename='QuXiaoChongWuZiDongShiQu.json'
 payload=out/'payload';payload.mkdir(exist_ok=True)
 (payload/filename).write_text(json.dumps(patch,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 usage='取消宠物自动拾取 1.1.0\n适配游戏2.03.00／EXE 1.0.0.2944。\n原作者：Quackers24；本项目负责2944适配与后续维护，保留来源，不声称原创。\n\n安装：在DMM停用旧版 Disable Pet Loot Collection，导入本ZIP，启用其中JSON后重新挂载，再启动游戏。仅启用一份同功能规则。无ASI或INI。\n撤销：DMM停用本规则，重新挂载并重启。\n\n本地已核对当前干净表哈希、编号与名称、原生!CheckNone()规则、补丁范围及包完整性。未在游戏中验收宠物停止拾取、手动拾取及猫猫组合；旧版作者的已测试状态不沿用。助手未部署或修改游戏文件、进程、存档。\n'
 (payload/'使用说明.txt').write_text(usage,encoding='utf-8-sig')
 record={'name':'取消宠物自动拾取','version':'1.1.0','build':'2944','kind':'semantic-json','status':'local checks passed; gameplay pending','original_author':'Quackers24','original_sha256':sha(original.read_bytes()),'baseline_sha256':sha(b),'target_record_sha256':sha(target),'native_false_record':1010770,'record_count':n,'changed_record_count':1,'game_files_written':False,'entries':{p.name:sha(p.read_bytes()) for p in payload.iterdir()}}
 (out/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
 (research/'VALIDATION.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
 print('Validated 10798 records; exactly one changed in local fixture; JSON intent unchanged.')
if __name__=='__main__':main()
