"""Isolated 2949 sources; replacements are bound to reviewed native mappings."""
from audit_2949 import *
import re,pefile
VERSIONS={'滑翔弓模型闪现修复':('1.0.2','1.0.3'),'火枪免装弹':('1.0.7','1.0.8'),'冥想功能':('1.7.20','1.7.21'),'取消收武器警惕状态':('1.0.4','1.0.5'),'提灯按需显示':('1.0.5','1.0.6'),'无限生存与风雨项链零冷却':('1.0.8','1.0.9'),'猫猫':('0.2.1','0.2.2'),'技能升级解限和派遣任务要求解除':('0.3.8','0.3.9'),'马上武器安放':('0.2.18','0.2.19'),'比吉奥内模型替换':('0.6.6','0.6.7'),'劲法颜色调整':('0.2.0','0.2.1')}

def main():
    configure();assert sha(NEW.read_bytes())==NEW_HASH
    old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
    mapping={int(k,16):int(v['new'],16) for k,v in json.loads((OUT/'relocation-evidence.json').read_text('utf8')).items()}
    mapping.pop(0x3f35098,None) # Historical action-name hash mistaken for an RVA.
    for mod,spec in SPECS.items():
        if len(sys.argv)>1 and mod not in sys.argv[1:]:continue
        base=ROOT/'mods'/mod;src=base/'src'/spec[0];dest=base/'src/game-2949'
        assert not dest.exists(),str(dest)+' already exists; preserve edits'
        files=prior.sources(mod,*spec)
        if mod=='劲法颜色调整':
            p=ROOT/'mods/提灯按需显示/src/game-2944/vendor/observer_host.hpp';files[p]=p.read_text('utf8')
        if mod=='冥想功能':
            p=base/'build/game-2944/entity_guards.hpp';files[p]=p.read_text('utf8')
        records=[]
        for p,text in files.items():
            relative=p.relative_to(src) if p.is_relative_to(src) else Path(p.name)
            target=dest/relative;target.parent.mkdir(parents=True,exist_ok=True)
            guards=[]
            # Guard strings and byte arrays must match actual old native bytes.
            refs={int(v,16) for v in re.findall(r'\b0x([0-9a-fA-F]{5,8})(?=[uUlL]*\b)',text)}&set(mapping)
            def update_bytes(raw):
                if len(raw)<4:return raw
                matches=[a for a in refs if old.get_data(a,len(raw))==raw]
                if not matches:return raw
                values={new.get_data(mapping[a],len(raw)) for a in matches}
                if len(values)!=1:
                    # Identical small prologues can differ later; unchanged raw is
                    # valid only if all independently matched sites agree.
                    raise ValueError((mod,p.name,'ambiguous guard',raw.hex(),list(map(hex,matches))))
                result=next(iter(values))
                guards.append({'old_rvas':list(map(hex,matches)),'new_rvas':[hex(mapping[a]) for a in matches],'old_bytes':raw.hex(),'new_bytes':result.hex()})
                return result
            text=re.sub(r'"([a-fA-F0-9]{8,})"',lambda m:'"'+update_bytes(bytes.fromhex(m[1])).hex()+'"' if len(m[1])%2==0 and len(m[1])!=64 else m[0],text)
            # 32-byte code guards are also 64 hex characters; don't confuse them
            # with the single host SHA-256 string.
            text=re.sub(r'"([a-fA-F0-9]{64})"',lambda m:'"'+update_bytes(bytes.fromhex(m[1])).hex()+'"' if m[1].lower()!=OLD_HASH else m[0],text)
            def array(m):
                raw=bytes(int(v,16) for v in re.findall(r'0x([0-9a-fA-F]{1,2})(?=\s*[,}])',m[1]+','))
                if not raw or len(re.findall(r'0x',m[1]))!=len(raw):return m[0]
                result=update_bytes(raw)
                return '{'+','.join('0x'+format(v,'02x') for v in result)+'}' if result!=raw else m[0]
            text=re.sub(r'\{((?:\s*0x[0-9a-fA-F]{1,2}\s*,?)+)\}',array,text)
            text=re.sub(r'\b0x([0-9a-fA-F]{5,8})(?=[uUlL]*\b)',lambda m:hex(mapping[int(m[1],16)]) if int(m[1],16) in mapping else m[0],text)
            text=text.replace(OLD_HASH,NEW_HASH)
            oa=','.join('0x'+OLD_HASH[i:i+2] for i in range(0,64,2));na=','.join('0x'+NEW_HASH[i:i+2] for i in range(0,64,2))
            text=text.replace(oa,na).replace('1.0.0.2944','1.0.0.2949')
            text=text.replace('../skill-diagnostic/observer_host.hpp','observer_host.hpp')
            if mod=='冥想功能' and p.name=='action_catalog.hpp':text=text.replace('0x3f35098','0x03e44328')
            # Preserve chosen feature logic and reference transforms.
            before,after=VERSIONS[mod];text=text.replace('"'+before+'"','"'+after+'"')
            target.write_text(text,encoding='utf8')
            records.append({'source':str(p.relative_to(ROOT)),'destination':str(target.relative_to(ROOT)),'prior_sha256':sha(p.read_bytes()),'new_sha256':sha(target.read_bytes()),'guards':guards})
        save(base/'research/update-2949/PREPARED.json',{'game_sha256':NEW_HASH,'version':VERSIONS[mod][1],'status':'development; independent semantic and initialization checks pending','files':records})
        print(mod,'files',len(records),'guards',sum(len(r['guards']) for r in records),flush=True)

if __name__=='__main__':main()
