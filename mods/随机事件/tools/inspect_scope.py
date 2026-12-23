"""Bounded read-only prefix inspection. Does not create patches."""
import json,struct
from pathlib import Path
MOD=Path(__file__).resolve().parents[1]
class Cursor:
    def __init__(self,data):self.data=data;self.pos=0
    def raw(self,n):
        assert n>=0 and self.pos+n<=len(self.data)
        b=self.data[self.pos:self.pos+n];self.pos+=n;return b
    def num(self,n):return int.from_bytes(self.raw(n),'little')
    def text(self):
        n=self.num(4);assert n<65536
        return self.raw(n).decode('utf8')
    def loc(self):return {'kind':self.num(1),'hash':self.num(8),'key':self.text()}
    def array(self,n):
        count=self.num(4);assert count<=100000
        return [self.num(n) for _ in range(count)]
def main():
    out=MOD/'research/replay';a=(out/'quest-zho-cn.decoded').read_bytes();c=Cursor(a);local={}
    while c.pos<len(a)-4:
        assert c.num(4)==16 and c.num(4)==0
        key=c.text();local[key]=c.text()
    assert c.num(4)==len(local)
    p=MOD/'research/update-2949';body=(p/'questinfo.staticinfobody').read_bytes();h=Cursor((p/'questinfo.staticinfoheader').read_bytes());n=h.num(4)
    table=[(h.num(4),h.num(4)) for _ in range(n)];assert h.pos==len(h.data)
    rows=[];errors=[]
    for i,(key,offset) in enumerate(table):
        end=table[i+1][1] if i+1<n else len(body);r=body[offset:end];c=Cursor(r)
        try:
            assert c.num(4)==key
            row={'key':key,'offset':offset,'record_size':len(r),'name':c.text()}
            row['blocked']=c.num(1);row['type']=c.num(1);row['category']=c.num(1)
            name=c.loc();row['text_key']=name['key'];row['title']=local.get(name['key']);c.loc()
            row['group']=c.num(2);row['faction']=c.num(4)
            row['faction_state']=c.array(1);row['faction_condition']=c.num(4);c.num(4);c.num(1)
            # 2949 native 15148a0: key/condition, two u32 delays, three bools = 19 bytes.
            row['branch']=c.raw(19).hex()
            # Native 15157c1 reads u16 _factionReblockadingInfo, not the old public label.
            row['faction_reblockading']=c.num(2)
            row['players']=c.array(4)
            branches=c.num(4);assert branches<10000;c.raw(branches*19)
            row['executors']=c.array(4);row['gauges']=c.array(4)
            row['missions']=c.array(4);row['stages']=c.array(4)
            row['start_mission']=c.num(4);row['start_stage']=c.num(4)
            row['icons']=[c.num(4) for _ in range(3)]
            row['mission_count_offset']=c.pos;row['playable_missions']=c.num(4)
            row['playable_stages']=c.num(4)
            row['test_tag']=c.text();row['game_start_stage']=c.num(4)
            row['game_start_timeline']=c.text();row['memo']=c.text()
            row['unparsed_tail_offset']=c.pos
            rows.append(row)
        except (AssertionError,UnicodeError,ValueError) as exc:
            errors.append({'key':key,'cursor':c.pos,'error':str(exc)})
    (out/'PREFIX-DIAGNOSTIC.json').write_text(json.dumps({'rows':rows,'errors':errors},ensure_ascii=False,indent=2),encoding='utf8')
    # Independent cross-check: original patch changed-byte locations are not parser inputs.
    original=json.loads((MOD/'research/original/More Citizen Stories - Max 6.json').read_text())
    for ch in original['patches'][0]['changes']:
        old=bytes.fromhex(ch['original']);new=bytes.fromhex(ch['patched']);key=int.from_bytes(old[:4],'little')
        row=next(r for r in rows if r['key']==key)
        assert [i for i,(x,y) in enumerate(zip(old,new)) if x!=y]==[row['mission_count_offset']]
        assert row['playable_missions']==2
    selected=[r for r in rows if 'CitizenStory' in r['name'] or '一隅' in (r['title'] or '') or r['title'] in ('正在等待的男人','古代矿山')]
    assert not errors and len(rows)==1098
    citizen=[r for r in selected if 'CitizenStory' in r['name']]
    daily=[r for r in selected if '一隅' in (r['title'] or '')]
    assert len(citizen)==6 and {r['playable_missions'] for r in citizen}=={2}
    assert len(daily)==5 and {r['playable_missions'] for r in daily}=={0}
    scope={'name':'随机事件','game_build':'2949','feature':'original mod only: six CitizenStory groups, concurrent limit 2 to 6','task_reset_enabled':False,'daily_story_expansion_enabled':False,'groups':[{'key':r['key'],'name':r['name'],'title':r['title'],'original_playable_mission_count':r['playable_missions'],'missions':r['missions'],'stages':r['stages']} for r in citizen]}
    (MOD/'scope.json').write_text(json.dumps(scope,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    result={'scope':'prefix parser; runtime semantics and tail not validated','records':len(rows),'errors':errors,'selected':selected,'all_records':rows}
    (out/'SCOPE.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print('prefix records',len(rows),'errors',len(errors))
    for r in selected:print(json.dumps({k:v for k,v in r.items() if k not in ('memo','test_tag','icons','branch')},ensure_ascii=True))
if __name__=='__main__':main()
