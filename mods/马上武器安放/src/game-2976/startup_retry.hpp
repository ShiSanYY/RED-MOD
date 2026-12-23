#pragma once
#include <optional>
#include <utility>
namespace survival {
// Only for disabled hook preparation; never retry an enable operation.
template<class Hook,class Validate,class Create,class Report,class Pause>
std::optional<Hook> prepare_retry(Validate validate,Create create,Report report,Pause pause,unsigned attempts=10){
 for(unsigned i=0;i<attempts;++i){
  if(!validate()){report(i+1,90000);return std::nullopt;}
  auto candidate=create();
  const unsigned code=candidate.second;
  report(i+1,code);
  if(code==0)return std::move(candidate.first);
  candidate.first.reset(); // Destroy disabled candidate before another attempt.
  if(i+1<attempts)pause();
 }
 return std::nullopt;
}
}
