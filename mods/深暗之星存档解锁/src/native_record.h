#pragma once
#include "save_parser_cpp.h"
#include <cstring>
#include <stdexcept>
#include <map>
namespace NativeRecord {
// Audited from 2976 native reader 0x1381710, skip routine 0x12946e0,
// writer 0x1380860. PARC version 15. No heuristic tail scanning.
struct Result {uint32_t end;std::map<std::string,uint64_t> values;};
inline Result Read(const std::vector<uint8_t>& b,const SaveParserCpp::SchemaInfo& schema,uint32_t start,uint32_t limit,unsigned depth=0){
 auto need=[](bool ok){if(!ok)throw std::runtime_error("Native mount wire format validation failed; restore a backup");};need(depth<8&&start+19<=limit&&limit<=b.size());
 auto u16=[&](uint32_t p){need(p+2<=limit);uint16_t v;memcpy(&v,b.data()+p,2);return v;};
 auto u32=[&](uint32_t p){need(p+4<=limit);uint32_t v;memcpy(&v,b.data()+p,4);return v;};
 auto n=u16(start);need(n>0&&n<=8&&start+17+n<=limit);auto typeIndex=u16(start+2+n);need(typeIndex<schema.types.size());const auto& t=schema.types[typeIndex];
 need(t.name=="MercenarySaveData"||t.name=="ExperienceLevelSaveData"||t.name=="FriendlyDailyCountSaveData"||t.name=="KnowledgeElementSaveData");need(n==(t.fields.size()+7)/8);
 auto payload=start+17+n;need(b[start+4+n]==0 && u32(payload-4)==payload);for(unsigned i=0;i<8;++i)need(b[start+5+n+i]==255);
 // Object-level flags and additional-property count; this unlocker emits none.
 need(u32(payload)==0);uint32_t p=payload+4;Result result{};
 for(size_t i=0;i<t.fields.size();++i){const auto& f=t.fields[i];bool present=b[start+2+i/8]&(1u<<(i%8));
  const bool marker=f.meta_kind==3||f.meta_kind==6||f.meta_kind==7||f.meta_kind==9||f.meta_kind==10;
  if(marker){need(p<limit&&b[p]<=1);const bool defaulted=b[p++]!=0;need(defaulted==!present);if(defaulted)continue;}
  if(!present)continue;
  if(f.meta_kind==0 || f.meta_kind==2){need(f.meta_size>0&&p+f.meta_size<=limit);if(f.meta_size<=8){uint64_t v=0;memcpy(&v,b.data()+p,f.meta_size);result.values[f.name]=v;}p+=f.meta_size;}
  else if(f.meta_kind==1){auto count=u32(p);p+=4;need(uint64_t(p)+uint64_t(count)*f.meta_size<=limit);p+=count*f.meta_size;}
  else if(f.meta_kind==4){auto child=Read(b,schema,p,limit,depth+1);p=child.end;}
  else need(false); // Populated containers/pointers are outside the insertion format.
 }
 need(p+4<=limit&&u32(p)==p-payload);result.end=p+4;return result;
}
inline void Verify(const std::vector<uint8_t>&b,const SaveParserCpp::SchemaInfo&s,uint32_t start,uint32_t end){auto r=Read(b,s,start,end);if(r.end!=end)throw std::runtime_error("Native mount record has unconsumed bytes");}
}
