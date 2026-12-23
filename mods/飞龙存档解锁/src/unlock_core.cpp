#include "unlock_core.h"
#include "schema_2976.h"
#include "native_record.h"

#include "utf8_path.h"
#include "save_writer.h"
#include <windows.h>
#include <fstream>
#include <algorithm>
#include <limits>
#include <set>
#include <map>
#include <cstring>
#include <regex>
namespace Unlock {
using namespace SaveParserCpp;
void Need(bool ok,const char*message){if(!ok)throw std::runtime_error(message);}
uint32_t U32(const std::vector<uint8_t>&b,size_t p){Need(p+4<=b.size(),"Truncated numeric field");uint32_t x;memcpy(&x,b.data()+p,4);return x;}
uint64_t U64(const std::vector<uint8_t>&b,size_t p){Need(p+8<=b.size(),"Truncated numeric field");uint64_t x;memcpy(&x,b.data()+p,8);return x;}
std::vector<uint8_t> Read(const Path&path){std::ifstream f(path,std::ios::binary);Need(bool(f),"Cannot read selected save");f.seekg(0,std::ios::end);const auto size=f.tellg();Need(size>=0 && size<=64*1024*1024,"Save size outside supported limit");f.seekg(0);std::vector<uint8_t>b(size);f.read(reinterpret_cast<char*>(b.data()),size);Need(bool(f),"Incomplete file read");return b;}
const GenericFieldValue& List(const ParcEngine::SaveTree&t){
 const GenericFieldValue* result=nullptr;unsigned blocks=0;
 for(const auto&o:t.parsed.objects)if(o.class_name=="MercenaryClanSaveData"){
 ++blocks;for(const auto&f:o.fields)if(f.name=="_mercenaryDataList" && f.present)result=&f;
 }
 Need(blocks==1 && result,"Exactly one player mount list is required");Need(result->list_count==result->list_elements.size() && result->list_count_format!=0,"Incomplete mount list or unknown count encoding");
 return *result;
}
std::vector<Row> Rows(const ParcEngine::SaveTree&t){
 std::vector<Row> result;for(const auto&e:List(t).list_elements){
 Need(e.child_type_name=="MercenarySaveData","Unexpected mount record type");Row r{};bool key=false,no=false;
 for(const auto&f:e.child_fields)if(f.present){if(f.name=="_characterKey"){Need(f.end_offset-f.start_offset==4,"Wrong character key width");r.character=U32(t.blob,f.start_offset);key=true;}
 if(f.name=="_mercenaryNo"){Need(f.end_offset-f.start_offset==8,"Wrong mercenary number width");r.number=U64(t.blob,f.start_offset);no=true;}}
 Need(key&&no,"Mount record is missing its identity");result.push_back(r);
 }return result;
}
void Validate(const ParcEngine::SaveTree&t){Need(t.blob.size()>18 && U32(t.blob,14)==15,"Unsupported native PARC wire version");RequireKnownSchema(t.parsed.schema);Need(t.parsed.toc.stream_size==t.blob.size(),"Incorrect PARC stream size");
 uint64_t end=t.parsed.schema.schema_end+12+20ULL*t.parsed.toc.entries.size();
 for(const auto&e:t.parsed.toc.entries){Need(e.data_offset>=end && uint64_t(e.data_offset)+e.data_size<=t.blob.size(),"Invalid or overlapping object bounds");end=uint64_t(e.data_offset)+e.data_size;}
 const auto rows=Rows(t);const auto& list=List(t);
 for(size_t i=0;i<rows.size();++i)if((rows[i].character==1004233||rows[i].character==1000799) && (list.list_elements[i].child_mask_bytes==std::vector<uint8_t>({0x0d,0x01,0x00,0x31,0x00,0x03})||list.list_elements[i].child_mask_bytes==std::vector<uint8_t>({0x05,0x01,0x00,0x31,0x00,0x03})))NativeRecord::Verify(t.blob,t.parsed.schema,list.list_elements[i].start_offset,list.list_elements[i].end_offset);
}
void Session::Open(const Path&p){
 auto bytes=Read(p);Need(bytes.size()>=0x80 && !memcmp(bytes.data(),"SAVE",4),"Select a full .save game save, not a lobby or raw stream");Need(bytes[4]==2 && bytes[5]==0,"Only SAVE container version 2 is supported");Need(U32(bytes,0x12)<=64*1024*1024 && uint64_t(U32(bytes,0x16))+0x80==bytes.size(),"Invalid save payload length");
 auto loaded=ParcEngine::LoadSave(WideUtf8(p.wstring()));Need(loaded.parsed.container.hmac_ok,"Save integrity check failed");Validate(loaded);Need(Read(p)==bytes,"Save changed while opening; reopen it before editing");
 path=p;source=std::move(bytes);tree=std::move(loaded);dirty=false;
}
// Only structurally confirmed self-relative locator metadata is relocated.
std::vector<uint32_t> LocatorPositions(const ParcEngine::SaveTree&t){
 std::vector<uint32_t> out;const auto&b=t.blob;
 for(uint32_t p=0;p+12<=b.size();++p){bool zero=true,ff=true;for(unsigned i=0;i<8;++i){zero&=b[p+i]==0;ff&=b[p+i]==255;}
 if(!(zero||ff) || U32(b,p+8)!=p+12)continue;
 bool valid=ff;
 if(zero)for(unsigned mask=1;mask<=16;++mask){if(p<5+mask)continue;const auto start=p-5-mask;uint16_t n,ti;memcpy(&n,b.data()+start,2);memcpy(&ti,b.data()+p-3,2);if(n==mask && ti<t.parsed.schema.types.size()){valid=true;break;}}
 if(valid)out.push_back(p+8);
 }return out;
}
auto Scalar=[](uint64_t value,size_t bytes){std::vector<uint8_t> b(bytes);memcpy(b.data(),&value,bytes);return b;};
std::vector<uint8_t> Object(const SaveParserCpp::SchemaInfo&schema,const char* name,const std::map<std::string,std::vector<uint8_t>>& values){
  const SaveParserCpp::TypeDef* type=nullptr;for(const auto& t:schema.types)if(t.name==name)type=&t;
  Need(type,"Required record schema missing");const size_t n=(type->fields.size()+7)/8;
  std::vector<uint8_t> b(2+n+3+12);uint16_t maskSize=uint16_t(n),ti=uint16_t(type->index);memcpy(b.data(),&maskSize,2);memcpy(b.data()+2+n,&ti,2);std::fill(b.end()-12,b.end()-4,255);
  const size_t payload=b.size();b.resize(payload+4);unsigned used=0;
  for(size_t i=0;i<type->fields.size();++i){const auto& f=type->fields[i];auto it=values.find(f.name);
   // Native 2976 writer 0x13813a4 and reader 0x1381e20: container
   // fields carry one default marker even when their mask bit is absent.
   const bool marker=f.meta_kind==3||f.meta_kind==6||f.meta_kind==7||f.meta_kind==9||f.meta_kind==10;
   if(marker)b.push_back(it==values.end()?1:0);
   if(it==values.end())continue;++used;b[2+i/8]|=uint8_t(1<<(i%8));b.insert(b.end(),it->second.begin(),it->second.end());}
  Need(used==values.size(),"Unknown field in Wyvern record");const auto size=Scalar(b.size()-payload,4);b.insert(b.end(),size.begin(),size.end());return b;
 }

const GenericFieldValue& KnowledgeList(const ParcEngine::SaveTree&t){
 const GenericFieldValue* list=nullptr;unsigned blocks=0;for(const auto&o:t.parsed.objects)if(o.class_name=="KnowledgeSaveData"){++blocks;for(const auto&f:o.fields)if(f.name=="_list"&&f.present)list=&f;}
 Need(blocks==1&&list,"Exactly one knowledge list is required");Need(list->list_count==list->list_elements.size()&&list->list_count_format!=0,"Incomplete knowledge list");return *list;
}
const GenericFieldValue* CallKnowledge(const ParcEngine::SaveTree&t,uint32_t knowledgeKey=1000175){
 const GenericFieldValue* found=nullptr;for(const auto&e:KnowledgeList(t).list_elements){
  Need(e.child_type_name=="KnowledgeElementSaveData","Unexpected knowledge entry type");
  for(const auto&f:e.child_fields)if(f.name=="_key"&&f.present&&f.end_offset-f.start_offset==4&&U32(t.blob,f.start_offset)==knowledgeKey){Need(!found,"Duplicate required mount knowledge entries");found=&e;}}
 return found;
}
bool NeedsCallKnowledge(const ParcEngine::SaveTree&t,uint32_t knowledgeKey=1000175){const auto*e=CallKnowledge(t,knowledgeKey);if(!e)return true;for(const auto&f:e->child_fields)if(f.name=="_level"&&f.present&&f.end_offset-f.start_offset==4)return U32(t.blob,f.start_offset)==0;return true;}
bool AddCallKnowledge(ParcEngine::SaveTree&tree,uint32_t knowledgeKey=1000175){
 if(!NeedsCallKnowledge(tree,knowledgeKey))return false;const auto* existing=CallKnowledge(tree,knowledgeKey);auto changed=tree;
 if(existing){
  uint32_t level=0;for(const auto&f:existing->child_fields)if(f.name=="_level"&&f.present&&f.end_offset-f.start_offset==4)level=f.start_offset;
  Need(level,"Existing CallDragon entry lacks a supported level field");const uint32_t value=1;memcpy(changed.blob.data()+level,&value,4);ParcEngine::Reparse(changed);Validate(changed);
  for(size_t p=0;p<tree.blob.size();++p){const uint8_t expected=p>=level&&p<level+4?uint8_t(value>>(8*(p-level))):tree.blob[p];Need(changed.blob[p]==expected,"Knowledge re-learn changed unrelated bytes");}
 }else{
  const auto&list=KnowledgeList(tree);Need(!list.list_elements.empty()&&list.list_count<65535,"An existing knowledge entry is required");
  // Match upstream _insert_knowledge_keys: clone the last valid knowledge entry,
  // override only key/level, and re-anchor its locator during the splice.
  const auto&last=list.list_elements.back();NativeRecord::Verify(tree.blob,tree.parsed.schema,last.start_offset,last.end_offset);
  std::vector<uint8_t> record(tree.blob.begin()+last.start_offset,tree.blob.begin()+last.end_offset);bool key=false,level=false;
  for(const auto&f:last.child_fields)if(f.present&&f.end_offset-f.start_offset==4){
   if(f.name=="_key"){const uint32_t value=knowledgeKey;memcpy(record.data()+f.start_offset-last.start_offset,&value,4);key=true;}
   if(f.name=="_level"){const uint32_t value=1;memcpy(record.data()+f.start_offset-last.start_offset,&value,4);level=true;}}
  Need(key&&level,"Existing knowledge template requires key and level");
  const auto insert=list.list_elements.back().end_offset;const auto positions=LocatorPositions(tree);
  auto result=ParcEngine::SpliceIntoList(changed,"KnowledgeSaveData","_list",record,list.list_elements.back().start_offset);
  Need(result.ok&&result.growth==int(record.size())&&result.insert_offset==insert,"Knowledge insertion failed");
  for(auto p:positions)if(p>=insert){const uint32_t dest=p+result.growth,value=dest+4;memcpy(changed.blob.data()+dest,&value,4);}
  ParcEngine::Reparse(changed);Validate(changed);const auto&now=KnowledgeList(changed);Need(now.list_count==list.list_count+1,"Wrong knowledge count after insertion");
  NativeRecord::Verify(changed.blob,changed.parsed.schema,now.list_elements.back().start_offset,now.list_elements.back().end_offset);
  // All pre-existing records and other knowledge lists are byte-preserved except
  // the self-relative locator relocation required by insertion.
  std::set<uint32_t> po(positions.begin(),positions.end());std::set<uint32_t> allowed;
  const unsigned width=list.list_count_format==1?4:list.list_count_format==2?3:2;
  for(unsigned i=0;i<width;++i)allowed.insert(list.start_offset+list.list_count_offset+i);
  // Object table and stream size are checked by the engine; verify object bodies separately.
  for(const auto&e:tree.parsed.toc.entries)for(uint32_t p=e.data_offset;p<e.data_offset+e.data_size;++p){if(allowed.count(p))continue;
   const auto dest=p+(p>=insert?result.growth:0);uint8_t expected=tree.blob[p];for(unsigned k=0;k<4;++k)if(p>=k&&po.count(p-k)&&p-k>=insert){const uint32_t value=p-k+result.growth+4;expected=uint8_t(value>>(8*k));break;}
   Need(changed.blob[dest]==expected,"Knowledge insertion changed unrelated save data");}
 }
 Need(!NeedsCallKnowledge(changed,knowledgeKey),"CallDragon knowledge remains unlearned");tree=std::move(changed);return true;
}
// The terminal native CharacterLevelData is level 3, experience 0. The eleven
// hidden native skills reference only the following mount knowledge entries.
constexpr uint32_t kRequiredKnowledge[]={1000175,1004189,1004190,1004191,1004192,1004193,1004194,1004195,1004196,1004197,1004198,1004199};
const GenericFieldValue* AdultWyvern(const ParcEngine::SaveTree&t){
 const GenericFieldValue* result=nullptr;const auto rows=Rows(t);const auto&list=List(t);
 for(size_t i=0;i<rows.size();++i)if(rows[i].character==1004233){Need(!result,"Multiple adult Wyverns require an explicit selection");result=&list.list_elements[i];}
 return result;
}
const GenericFieldValue& LevelField(const GenericFieldValue&e,const char*name){
 for(const auto&f:e.child_fields)if(f.name=="_levelData"&&f.present)for(const auto&child:f.child_fields)if(child.name==name&&child.present)return child;
 throw std::runtime_error("Adult Wyvern level schema is incomplete");
}
bool CanRepairDragon(const ParcEngine::SaveTree&t){
 const auto*e=AdultWyvern(t);if(!e)return false;const auto&level=LevelField(*e,"_level");Need(level.end_offset-level.start_offset==4,"Unknown Wyvern level width");const auto value=U32(t.blob,level.start_offset);Need(value>=1&&value<=3,"Wyvern level is outside the audited native range");
 bool main=false,initial=false;for(const auto&f:e->child_fields)if(f.present){if(f.name=="_isMainMercenary")main=f.end_offset-f.start_offset==1&&t.blob[f.start_offset]==1;if(f.name=="_isInitialize")initial=f.end_offset-f.start_offset==1&&t.blob[f.start_offset]==1;if(f.name=="_isDead")Need(f.end_offset-f.start_offset==1&&t.blob[f.start_offset]==0,"Dead Wyvern requires native revival before completing");}
 Need(main&&initial,"Wyvern ownership or initialization requires native registration");
 if(value<3)return true;for(auto key:kRequiredKnowledge)if(NeedsCallKnowledge(t,key))return true;return false;
}
void CompleteKnowledge(ParcEngine::SaveTree&t){for(auto key:kRequiredKnowledge)AddCallKnowledge(t,key);}
bool Session::RepairDragon(){
 Validate(tree);if(!CanRepairDragon(tree))return false;auto changed=tree;const auto*e=AdultWyvern(tree);const auto&level=LevelField(*e,"_level");const auto&exp=LevelField(*e,"_exp");Need(exp.end_offset-exp.start_offset==8,"Unknown Wyvern experience width");
 if(U32(tree.blob,level.start_offset)<3){const uint32_t terminal=3;memcpy(changed.blob.data()+level.start_offset,&terminal,4);memset(changed.blob.data()+exp.start_offset,0,8);ParcEngine::Reparse(changed);Validate(changed);
  for(size_t p=0;p<tree.blob.size();++p)if(!(p>=level.start_offset&&p<level.start_offset+4)&&!(p>=exp.start_offset&&p<exp.start_offset+8))Need(changed.blob[p]==tree.blob[p],"Wyvern completion changed unrelated bytes");}
 CompleteKnowledge(changed);Validate(changed);Need(!CanRepairDragon(changed),"Wyvern completion remains incomplete");tree=std::move(changed);dirty=true;return true;
}
bool Session::AddDragon(){
 Validate(tree);const auto oldRows=Rows(tree);if(std::any_of(oldRows.begin(),oldRows.end(),[](Row r){return r.character==1004233;}))return false;
 Need(!oldRows.empty(),"At least one mercenary or horse is required");Need(oldRows.size()<65535,"Mount list is full");uint64_t number=0;for(auto r:oldRows)number=std::max(number,r.number);Need(number<std::numeric_limits<uint64_t>::max()-1,"Mercenary number exhausted");++number;
 auto changed=tree;
 // Build a record using schema names and the native version-15 wire rules.
 // Container default markers are mandatory; mask bits alone are insufficient.
 // Native 2976 field getter 0x18ab750 maps _isMainMercenary to +0xec;
 // clan loader 0x2147b7b uses it to assign the owner and main-mount state.
 auto level=Object(tree.parsed.schema,"ExperienceLevelSaveData",{{"_level",Scalar(3,4)},{"_exp",Scalar(0,8)}});
 std::map<std::string,std::vector<uint8_t>> fields={{"_characterKey",Scalar(1004233,4)},{"_mercenaryNo",Scalar(number,8)},
  {"_levelData",level},{"_lastSummoned",Scalar(0,1)},{"_isMainMercenary",Scalar(1,1)},{"_isInitialize",Scalar(1,1)},
  {"_currentHp",Scalar(1200,8)},{"_currentMp",Scalar(0,8)}};
 // Preserve the owner's stable key from an existing owned entry, not its name,
 // inventory, equipment, skills or location.
 for(const auto&e:List(tree).list_elements){bool found=false;for(const auto&f:e.child_fields)if(f.name=="_ownedCharacterKey" && f.present && f.end_offset-f.start_offset==4){fields["_ownedCharacterKey"]=Scalar(U32(tree.blob,f.start_offset),4);found=true;break;}if(found)break;}
 auto tmpl=Object(tree.parsed.schema,"MercenarySaveData",fields);
 const auto insert=List(tree).list_elements.back().end_offset;const auto positions=LocatorPositions(tree);
 auto result=ParcEngine::SpliceIntoList(changed,"MercenaryClanSaveData","_mercenaryDataList",tmpl,List(tree).list_elements.back().start_offset);
 Need(result.ok && result.growth==int(tmpl.size()) && result.insert_offset==insert,"Native splice failed");
 for(auto p:positions)if(p>=insert){const uint32_t newpos=p+result.growth,value=newpos+4;memcpy(changed.blob.data()+newpos,&value,4);}
 ParcEngine::Reparse(changed);Validate(changed);const auto now=Rows(changed);Need(now.size()==oldRows.size()+1 && now.back().character==1004233 && now.back().number==number,"Inserted dragon record failed validation");
 const auto& added=List(changed).list_elements.back();
 NativeRecord::Verify(changed.blob,changed.parsed.schema,added.start_offset,added.end_offset);
 for(size_t i=0;i<oldRows.size();++i){Need(now[i].character==oldRows[i].character && now[i].number==oldRows[i].number,"Existing mount identity changed");const auto&e=List(tree).list_elements[i];Need(std::equal(tree.blob.begin()+e.start_offset,tree.blob.begin()+e.end_offset,changed.blob.begin()+e.start_offset),"Existing mount bytes changed");}
 // Non-target objects must match exactly, allowing only confirmed locator relocation.
 std::set<uint32_t> po(positions.begin(),positions.end());for(const auto&e:tree.parsed.toc.entries)if(e.class_name!="MercenaryClanSaveData"){
 for(uint32_t p=e.data_offset;p<e.data_offset+e.data_size;++p){const auto dest=p+(p>=insert?result.growth:0);uint8_t expected=tree.blob[p];
 for(unsigned k=0;k<4;++k)if(p>=k && po.count(p-k) && p-k>=insert){const uint32_t value=p-k+result.growth+4;expected=uint8_t(value>>(8*k));break;}
 Need(changed.blob[dest]==expected,"Unrelated save object changed");}}
 CompleteKnowledge(changed);Validate(changed);tree=std::move(changed);dirty=true;return true;
}
Path Session::Save(bool backup){
 Need(dirty,"No pending change to save");Validate(tree);const auto full=std::filesystem::absolute(path).lexically_normal().wstring();
 const std::wstring game=L"E:\\Steam\\steamapps\\common\\Crimson Desert\\";Need(full.size()<game.size() || _wcsnicmp(full.c_str(),game.c_str(),game.size())!=0,"Writing inside the game source directory is forbidden");
 HANDLE original=CreateFileW(path.c_str(),GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_DELETE,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
 Need(original!=INVALID_HANDLE_VALUE,"Save is busy or cannot be opened exclusively for saving");
 struct OriginalGuard{HANDLE h;~OriginalGuard(){CloseHandle(h);}} originalGuard{original};
 wchar_t resolved[32768];BY_HANDLE_FILE_INFORMATION info{};
 const DWORD length=GetFinalPathNameByHandleW(original,resolved,32768,FILE_NAME_NORMALIZED);
 const bool fileInfo=GetFileInformationByHandle(original,&info);
 Need(length>0 && length<32768 && fileInfo && info.nNumberOfLinks==1,"Linked or unresolved saves cannot be overwritten");
 std::wstring actual=resolved;if(actual.rfind(L"\\\\?\\",0)==0)actual.erase(0,4);
 Need(actual.size()<game.size() || _wcsnicmp(actual.c_str(),game.c_str(),game.size())!=0,"Writing inside the game source directory is forbidden");
 Need(Read(path)==source,"Save changed since opening; reopen it before saving");
 const auto tag=std::to_wstring(GetCurrentProcessId())+L"-"+std::to_wstring(GetTickCount64());Path temp=path;temp+=L".unlock-temp-"+tag;Path backupPath;
 HANDLE claim=CreateFileW(temp.c_str(),GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);Need(claim!=INVALID_HANDLE_VALUE,"Cannot create save staging file");CloseHandle(claim);
 try{
 SaveWriter::WriteSaveFile(WideUtf8(temp.wstring()),tree.blob,tree.original_header);auto checked=ParcEngine::LoadSave(WideUtf8(temp.wstring()));Need(checked.parsed.container.hmac_ok && checked.blob==tree.blob,"Saved container roundtrip verification failed");Validate(checked);
 if(backup){backupPath=path;backupPath+=L".unlock-backup-"+tag+L".bak";Need(CopyFileW(path.c_str(),backupPath.c_str(),TRUE),"Backup failed; original save was not replaced");Need(Read(backupPath)==source,"Backup contents mismatch; original save was not replaced");}
 Need(Read(path)==source,"Save changed during validation; original save was not replaced");
 Need(ReplaceFileW(path.c_str(),temp.c_str(),nullptr,0,nullptr,nullptr),"Atomic save replacement failed; original save retained");
 source=Read(path);tree=std::move(checked);dirty=false;return backupPath;
 }catch(...){DeleteFileW(temp.c_str());throw;}
}
Path LastBackup(const Path& path){
 const auto prefix=path.filename().wstring()+L".unlock-backup-";Path latest;uint64_t newest=0;
 for(const auto& entry:std::filesystem::directory_iterator(path.parent_path())){
  const auto name=entry.path().filename().wstring();if(name.rfind(prefix,0)!=0 || !std::regex_match(name.substr(prefix.size()),std::wregex(L"[0-9]+-[0-9]+\\.bak")))continue;
  WIN32_FILE_ATTRIBUTE_DATA data{};if(!GetFileAttributesExW(entry.path().c_str(),GetFileExInfoStandard,&data) || (data.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)))continue;
  const uint64_t created=(uint64_t(data.ftCreationTime.dwHighDateTime)<<32)|data.ftCreationTime.dwLowDateTime;
  if(latest.empty() || created>newest || (created==newest && name>latest.filename().wstring())){latest=entry.path();newest=created;}
 }
 Need(!latest.empty(),"No unlock backup found beside selected save");return latest;
}
Path RestoreBackup(const Path& path,const Path& backup){
 Need(LastBackup(path)==backup,"Backup selection changed; select the latest backup again");
 const std::wstring game=L"E:\\Steam\\steamapps\\common\\Crimson Desert\\";
 const auto full=std::filesystem::absolute(path).lexically_normal().wstring();Need(full.size()<game.size() || _wcsnicmp(full.c_str(),game.c_str(),game.size())!=0,"Writing inside the game source directory is forbidden");
 Session checked;checked.Open(backup);const auto wanted=checked.source;
 HANDLE original=CreateFileW(path.c_str(),GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_DELETE,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);Need(original!=INVALID_HANDLE_VALUE,"Save is busy or cannot be opened for restoration");
 struct Guard{HANDLE h;~Guard(){CloseHandle(h);}} guard{original};
 wchar_t resolved[32768];BY_HANDLE_FILE_INFORMATION info{};auto length=GetFinalPathNameByHandleW(original,resolved,32768,FILE_NAME_NORMALIZED);
 Need(length>0&&length<32768&&GetFileInformationByHandle(original,&info)&&info.nNumberOfLinks==1,"Linked or unresolved saves cannot be restored");
 std::wstring actual=resolved;if(actual.rfind(L"\\\\?\\",0)==0)actual.erase(0,4);Need(actual.size()<game.size() || _wcsnicmp(actual.c_str(),game.c_str(),game.size())!=0,"Writing inside the game source directory is forbidden");
 const auto current=Read(path);const auto tag=std::to_wstring(GetCurrentProcessId())+L"-"+std::to_wstring(GetTickCount64());Path preserved=path;preserved+=L".unlock-before-restore-"+tag+L".bak";Path temp=path;temp+=L".unlock-restore-temp-"+tag;
 Need(CopyFileW(path.c_str(),preserved.c_str(),TRUE),"Backup of current save failed; restore cancelled");Need(Read(preserved)==current,"Backup of current save mismatched; restore cancelled");
 bool ownTemp=false;try{
  Need(CopyFileW(backup.c_str(),temp.c_str(),TRUE),"Cannot create restoration staging file");ownTemp=true;
  Need(Read(temp)==wanted&&Read(backup)==wanted,"Backup changed during restoration");Need(Read(path)==current,"Save changed during restoration");
  Need(ReplaceFileW(path.c_str(),temp.c_str(),nullptr,0,nullptr,nullptr),"Atomic restoration failed; current save retained");ownTemp=false;
  Need(Read(path)==wanted,"Restored file verification failed");return preserved;
 }catch(...){if(ownTemp)DeleteFileW(temp.c_str());throw;}
}

}
