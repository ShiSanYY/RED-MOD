"""Prepare a separate diagnostic source; keep the published 0.1 source intact."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
dest=ROOT/'src/campfire-probe-0.2.0/campfire_probe.cpp'
if dest.exists():raise ValueError('Do not regenerate over existing candidate source')
s=(ROOT/'src/campfire-2850/campfire_probe.cpp').read_text(encoding='utf8')
s=s.replace('struct Sample {','struct Sample {\n    unsigned kind{};\n    std::array<unsigned char,0x598> descriptor{};\n    std::array<void*,16> stack{};\n    USHORT stack_count{};')
s=s.replace('safetyhook::MidHook* hook{};', 'safetyhook::MidHook* hook{};\nsafetyhook::MidHook* instant_hook{};')
at=s.index('void hex(FILE*')
s=s[:at]+'''// Observe the fully initialized InstantGimmick descriptor on its original
// server thread. This never invokes creation or changes native parameters.
void observe_instant(safetyhook::Context& context) noexcept {
    const auto error=GetLastError();const auto csr=_mm_getcsr();
    Memory m;Address vt{};
    if(issued.load(std::memory_order_relaxed)>=limit || !m.read(context.rcx,&vt,8) || vt!=base+0x59ec5a0) {
        _mm_setcsr(csr);SetLastError(error);return;
    }
    const unsigned index=issued.fetch_add(1,std::memory_order_relaxed);
    if(index<limit) {
        auto& sample=samples[index].sample;
        sample.kind=1;sample.task=context.rcx;sample.actor=context.r9;
        sample.thread=GetCurrentThreadId();sample.tick=GetTickCount64();
        const Address args[]={context.rcx,context.rdx,context.r8,context.r9};
        std::memcpy(sample.task_bytes.data(),args,sizeof(args));
        for(std::size_t off=0;off<sample.descriptor.size();off+=512) {
            const auto size=std::min<std::size_t>(512,sample.descriptor.size()-off);
            m.read(context.rcx+off,sample.descriptor.data()+off,size);
        }
        m.read(sample.actor,sample.actor_bytes.data(),sample.actor_bytes.size());
        sample.stack_count=CaptureStackBackTrace(0,16,sample.stack.data(),nullptr);
        samples[index].ready.store(true,std::memory_order_release);
    }
    _mm_setcsr(csr);SetLastError(error);
}
''' +s[at:]
s=s.replace('#include <array>', '#include <array>\n#include <algorithm>')
marker='    wchar_t log_path[1024]{};'
guard='''    constexpr unsigned char instant_expected[]={0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x74,0x24,0x10,0x48,0x89,0x7c,0x24,0x18,0x55,0x41,0x54,0x41,0x55};
    std::array<unsigned char,sizeof(instant_expected)> instant_actual{};
    if(!m.read(base+0x26e2930,instant_actual.data(),instant_actual.size()) || std::memcmp(instant_actual.data(),instant_expected,sizeof(instant_expected))) {
        result=12;return 0;
    }
'''
s=s.replace(marker,guard+marker)
s=s.replace('native-probe-%lu-%llu.jsonl','native-probe-v2-%lu-%llu.jsonl')
marker='    result=0;'
extra='''    auto instant=safetyhook::MidHook::create(reinterpret_cast<void*>(base+0x26e2930),observe_instant,safetyhook::MidHook::StartDisabled);
    if(!instant){std::fclose(file);result=13;return 0;}
    instant_hook=new safetyhook::MidHook(std::move(*instant));
    if(!instant_hook->enable()){std::fclose(file);result=14;return 0;}
    std::fprintf(file,"{\\"event\\":\\"instant_probe_ready\\",\\"rva\\":\\"0x26e2930\\"}\\n");std::fflush(file);
'''
s=s.replace(marker,extra+marker)
marker='        hex(file,s.task_bytes.data(),s.task_bytes.size());'
# Keep the original sample format and add descriptor fields at the end.
old='        std::fprintf(file,"]}\\n");std::fflush(file);++next;'
new='''        std::fprintf(file,"],\\"kind\\":%u,\\"descriptor\\":\\"",s.kind);
        if(s.kind==1)hex(file,s.descriptor.data(),s.descriptor.size());
        std::fprintf(file,"\\",\\"stack\\":[");
        for(unsigned i=0;i<s.stack_count;++i)std::fprintf(file,"%s\\"0x%llx\\"",i?",":"",static_cast<unsigned long long>(reinterpret_cast<Address>(s.stack[i])));
        std::fprintf(file,"]}\\n");std::fflush(file);++next;'''
if old not in s:raise ValueError('Published writer changed')
s=s.replace(old,new)
dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(s,encoding='utf8')
