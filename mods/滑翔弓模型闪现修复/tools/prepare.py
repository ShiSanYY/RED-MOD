from pathlib import Path
import shutil
R=Path(__file__).resolve().parents[1];L=R.parent/'提灯按需显示'
for d in ['src/vendor','tests','build']: (R/d).mkdir(parents=True,exist_ok=True)
for f in ['observer_host.hpp','prepare_hook.hpp','startup_retry.hpp']:shutil.copyfile(L/'src/vendor'/f,R/'src/vendor'/f)
shutil.copyfile(L/'THIRD_PARTY_NOTICES.txt',R/'THIRD_PARTY_NOTICES.txt')
p=(L/'src/lantern_policy.hpp').read_text().replace('namespace lantern','namespace backbow')
a=p.index('enum class Pose');b=p.index('// Only material')
p=p[:a]+'''inline bool on_back(std::string_view socket,std::string_view pivot) {
    return socket=="Spine2_B_RangeWeapon_Socket" && pivot=="Spine2_B_RangeWeapon_ChildSocket";
}
'''+p[b:]
(R/'src/bow_policy.hpp').write_text(p)
m=(L/'src/lantern_memory.hpp').read_text().replace('lantern_policy.hpp','bow_policy.hpp').replace('namespace lantern','namespace backbow').replace('std::array<Model,3>','std::array<Model,7>')
a=m.index('        unsigned index=');b=m.index('        auto& a=s.models[index]',a)
m=m[:a]+'''        constexpr std::array<std::string_view,7> parts={"CD_MainWeapon_Bow","CD_MainWeapon_Quiver","CD_MainWeapon_Quiver_Arw","CD_MainWeapon_Quiver_Arw_01","CD_MainWeapon_Quiver_Arw_02","CD_MainWeapon_Quiver_Arw_03","CD_MainWeapon_Arw"};
        unsigned index=parts.size();for(unsigned j=0;j<parts.size();++j)if(parts[j]==label.data())index=j;
        if(index==parts.size())continue;
'''+m[b:]
m=m.replace('    // The wagon ring is a second mesh component on the lantern\'s SAME entity.','    // Arrow components may share the quiver entity.')
(R/'src/bow_memory.hpp').write_text(m)
s=(L/'src/runtime.cpp').read_text().replace('lantern_memory.hpp','bow_memory.hpp').replace('lantern::','backbow::').replace('>,3>','>,7>')
a=s.index('    const auto p=');b=s.index('    Api api;',a)
s=s[:a]+s[b:]
s=s.replace('if(!model.record||!model.enabled||model.opacity==0.f)continue;','if(!model.record||!model.enabled||model.opacity==0.f||!backbow::on_back(model.socket.data(),model.pivot.data()))continue;')
s=s.replace('0xa55e9a','0xa55e89').replace('0xa55edc','0xa55fa5')
s=s.replace('498b5760498b4718488b4868c5fa105268c5fa104a64488b8900100000e8b4699a02','498b4760c5fa104864').replace('0f84b5000000','488d542420')
s=s.replace('0x49,0x8b,0x57,0x60,0x49,0x8b,0x47,0x18','0x49,0x8b,0x47,0x60,0xc5,0xfa,0x10,0x48,0x64').replace('0x0f,0x84,0xb5,0x00,0x00,0x00','0x48,0x8d,0x54,0x24,0x20').replace('),pre,8,','),pre,9,').replace('),post,6,','),post,5,')
a=s.index('    // Both sites');b=s.index('    if(!before_hook',a)
s=s[:a]+'    // Disjoint from lantern pre/post and idle-action return-site guards.\n'+s[b:]
s=s.replace('if(!before_hook->enable()||!after_hook->enable()){status=4;return 6;}','if(!before_hook->enable()||!after_hook->enable()){(void)before_hook->disable();(void)after_hook->disable();status=4;return 6;}')
s=s.replace('LanternVisibility','BackBowVisibility').replace('LanternHiddenFrames','BackBowHiddenFrames').replace('LanternRaisedFrames','BackBowRaisedFrames')
(R/'src/runtime.cpp').write_text(s)
for f in ['load_host.cpp','reader_host.cpp']:
    t=(L/'tests'/f).read_text().replace('lantern_memory.hpp','bow_memory.hpp').replace('lantern::','backbow::').replace('LanternVisibility','BackBowVisibility')
    if f=='reader_host.cpp':
        a=t.index('    if(ok)std::printf');b=t.index('    std::printf("}',a)
        t=t[:a]+'''    if(ok){std::printf(",\\\"models\\\":[");bool first=true;for(const auto& x:s.models)if(x.record){if(!first)std::printf(",");first=false;std::printf("{\\\"socket\\\":\\\"%s\\\",\\\"pivot\\\":\\\"%s\\\",\\\"target_back\\\":%s}",x.socket.data(),x.pivot.data(),backbow::on_back(x.socket.data(),x.pivot.data())?"true":"false");}std::printf("]");}
'''+t[b:]
    (R/'tests'/f).write_text(t)
b=(L/'tools/build.ps1').read_text().replace('CrimsonLanternVisibility','CrimsonBackBowHide').replace("$BuildName='release-1.0.0'","$BuildName='candidate-0.1.0'")
(R/'tools/build.ps1').write_text(b)
