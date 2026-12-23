#include "unlock_core.h"
#include "utf8_path.h"
#include "native_record.h"
#include <iostream>
#include <fstream>
#include <algorithm>
#include <cstring>
#include <windows.h>
using namespace Unlock;
unsigned checks=0;
void Check(bool ok,const char*name){if(!ok)throw std::runtime_error(name);++checks;std::cout<<"PASS "<<name<<"\n";}
void Write(const Path&p,const std::vector<uint8_t>&b){std::ofstream f(p,std::ios::binary);f.write((const char*)b.data(),b.size());if(!f)throw std::runtime_error("test write failed");}
template<class F> void Reject(F f,const char*name){bool failed=false;try{f();}catch(const std::exception&e){std::cout<<"REJECT "<<e.what()<<"\n";failed=true;}Check(failed,name);}
int wmain(int argc,wchar_t**argv){try{
 if(argc==3&&std::wstring(argv[1])==L"--expect-rejected"){Session inspected;bool rejected=false;try{inspected.Open(Path(argv[2]));}catch(const std::exception&e){rejected=std::string(e.what()).find("Native mount")!=std::string::npos;std::cout<<e.what()<<"\n";}return rejected?0:1;}
 if(argc==4&&std::wstring(argv[1])==L"--repair-copy"){
  Write(Path(argv[3]),Read(Path(argv[2])));Session actual;actual.Open(Path(argv[3]));const auto before=actual.tree.blob;const auto count=Rows(actual.tree).size();
  Check(CanRepairDragon(actual.tree),"actual failed 0.1.2 copy is repairable");Check(actual.RepairDragon(),"repair actual project copy");const auto repaired=actual.tree.blob;
  Check(repaired.size()==before.size()+43&&Rows(actual.tree).size()==count,"actual repair adds only one 43-byte knowledge entry, no mount");Check(!CanRepairDragon(actual.tree),"actual summon knowledge fix is complete");
  auto backup=actual.Save(true);Check(Read(backup)==Read(Path(argv[2])),"actual repair backup exactly matches failed copy");Session reopened;reopened.Open(Path(argv[3]));Check(reopened.tree.blob==repaired&&!CanRepairDragon(reopened.tree),"actual repair saved and verified");std::cout<<"CHECKS "<<checks<<"\n";return 0;
 }
 if(argc!=3)return 2;Path sample=argv[1],dir=argv[2];std::filesystem::create_directories(dir);auto bytes=Read(sample);
 Path p=dir/L"中文存档.save";Write(p,bytes);Session s;s.Open(p);const auto old=Rows(s.tree);Check(!old.empty(),"native baseline has mount structure");Check(std::none_of(old.begin(),old.end(),[](Row r){return r.character==1000799;}),"baseline has no Blackstar");

 const auto fixture=Read(sample.parent_path().parent_path().parent_path()/L"tests/golden-wyvern-2976.bin");
 NativeRecord::Verify(fixture,s.tree.parsed.schema,0,uint32_t(fixture.size()));Check(true,"native saved Wyvern wire record accepted independently");
 auto faulty=fixture;faulty.erase(faulty.begin()+234);Reject([&]{NativeRecord::Verify(faulty,s.tree.parsed.schema,0,uint32_t(faulty.size()));},"missing native container marker rejected");

 const auto failed=Read(sample.parent_path().parent_path().parent_path()/L"tests/invalid-0.1.0-record.bin");Reject([&]{NativeRecord::Verify(failed,s.tree.parsed.schema,0,uint32_t(failed.size()));},"captured failed 0.1.0 record rejected");
 auto Knowledge=[](const ParcEngine::SaveTree&tree){const SaveParserCpp::GenericFieldValue* list=nullptr;for(const auto&o:tree.parsed.objects)if(o.class_name=="KnowledgeSaveData")for(const auto&f:o.fields)if(f.name=="_list")list=&f;return list;};
 auto KnowledgeLevel=[&](const ParcEngine::SaveTree&tree,unsigned key){for(const auto&e:Knowledge(tree)->list_elements){auto wire=NativeRecord::Read(tree.blob,tree.parsed.schema,e.start_offset,e.end_offset);if(wire.values.at("_key")==key)return wire.values.count("_level")?wire.values.at("_level"):uint64_t(0);}return uint64_t(-1);};
 const auto oldKnowledgeCount=Knowledge(s.tree)->list_count;const auto oldWolf=KnowledgeLevel(s.tree,40068);Check(KnowledgeLevel(s.tree,1000175)==uint64_t(-1),"baseline lacks CallDragon knowledge, reproducing incomplete old implementation");
 const auto before=s.tree.blob;Check(s.AddDragon(),"insert Blackstar");Check(s.dirty,"unsaved state");const auto added=Rows(s.tree);Check(added.size()==old.size()+1&&added.back().character==1000799,"exactly one Blackstar added");Check(s.tree.blob.size()>before.size(),"new record increases stream size");
 const SaveParserCpp::GenericFieldValue* entry=nullptr;for(const auto&o:s.tree.parsed.objects)if(o.class_name=="MercenaryClanSaveData")for(const auto&f:o.fields)if(f.name=="_mercenaryDataList")entry=&f.list_elements.back();Check(entry && entry->end_offset-entry->start_offset==110,"current named record length");
 for(const auto&f:entry->child_fields)if(f.present){if(f.name=="_characterKey"||f.name=="_mercenaryNo")Check(f.decode_kind!="skipped","identity fields decoded");if(f.name=="_isDead")Check(f.value_repr=="false","new dragon is not dead");}
 Check(Knowledge(s.tree)->list_count==oldKnowledgeCount+1&&KnowledgeLevel(s.tree,1000175)==1,"unlock adds exactly one learned CallDragon knowledge");
 Check(KnowledgeLevel(s.tree,40068)==oldWolf,"existing BlackWolf knowledge level preserved");
 Check(s.tree.blob.size()==before.size()+110+43,"mount and knowledge growth is exactly 153 bytes");
 auto unlearned=s;for(const auto&e:Knowledge(unlearned.tree)->list_elements){auto values=NativeRecord::Read(unlearned.tree.blob,unlearned.tree.parsed.schema,e.start_offset,e.end_offset).values;if(values.at("_key")==1000175)for(const auto&f:e.child_fields)if(f.name=="_level"){memset(unlearned.tree.blob.data()+f.start_offset,0,4);}}
 ParcEngine::Reparse(unlearned.tree);const auto unlearnedBefore=unlearned.tree.blob;Check(CanRepairDragon(unlearned.tree)&&unlearned.RepairDragon(),"present but unlearned CallDragon is repaired");Check(unlearned.tree.blob==s.tree.blob&&Knowledge(unlearned.tree)->list_count==Knowledge(s.tree)->list_count,"relearn changes only level, no duplicate knowledge");
 auto noKnowledge=s;for(auto&o:noKnowledge.tree.parsed.objects)if(o.class_name=="KnowledgeSaveData")for(auto&f:o.fields)if(f.name=="_list"){f.list_elements.clear();f.list_count=0;}
 Reject([&]{noKnowledge.RepairDragon();},"incomplete knowledge list refused safely");
 auto changed=s.tree.blob;
 Check(NativeRecord::Read(s.tree.blob,s.tree.parsed.schema,entry->start_offset,entry->end_offset).values.at("_isMainMercenary")==1,"new dragon has native main-mount flag");
 Check(!CanRepairDragon(s.tree)&&!s.RepairDragon()&&s.tree.blob==changed,"already correct dragon repair is a no-op");
 auto legacy=Read(sample.parent_path().parent_path().parent_path()/L"tests/legacy-0.1.1-record.bin");
 auto legacyWire=NativeRecord::Read(legacy,s.tree.parsed.schema,0,uint32_t(legacy.size()));Check(legacyWire.values.at("_isMainMercenary")==0,"captured no-summon 0.1.1 fixture has wrong flag");
 auto repair=s;uint32_t mainOffset=0;for(const auto&f:entry->child_fields)if(f.name=="_isMainMercenary")mainOffset=f.start_offset;repair.tree.blob[mainOffset]=0;ParcEngine::Reparse(repair.tree);repair.dirty=false;
 const auto legacyBlob=repair.tree.blob;Check(CanRepairDragon(repair.tree),"known old record detected");Check(repair.RepairDragon()&&repair.dirty,"old record repaired with unsaved state");Check(repair.tree.blob==changed&&Rows(repair.tree).size()==added.size(),"repair changes only the main flag and keeps list count");
 Check(!repair.RepairDragon()&&repair.tree.blob==changed,"repeat repair is a no-op");
 repair.tree.blob=legacyBlob;uint32_t initialOffset=0;for(const auto&f:entry->child_fields)if(f.name=="_isInitialize")initialOffset=f.start_offset;repair.tree.blob[initialOffset]^=1;ParcEngine::Reparse(repair.tree);const auto foreign=repair.tree.blob;Check(!CanRepairDragon(repair.tree)&&!repair.RepairDragon()&&repair.tree.blob==foreign,"modified third-party sparse record remains untouched");
Check(!s.AddDragon()&&s.tree.blob==changed,"duplicate unlock leaves all bytes unchanged");Check(Read(p)==bytes,"unlock button does not write save");

 auto wire=NativeRecord::Read(s.tree.blob,s.tree.parsed.schema,entry->start_offset,entry->end_offset);Check(wire.values.at("_currentHp")==2500&&wire.values.at("_currentMp")==0,"native wire HP and MP correctly aligned");
 const auto backup=s.Save(true);Check(Read(backup)==bytes,"backup is exact original");Check(!s.dirty,"successful save clears dirty state");Session re;re.Open(p);Check(re.tree.blob==changed,"native compressed HMAC roundtrip");Check(!re.AddDragon(),"existing Blackstar survives reopen");
 Session invalid;auto bad=bytes;bad[0x20]^=1;Path corrupt=dir/L"损坏.save";Write(corrupt,bad);Reject([&]{invalid.Open(corrupt);},"corrupt HMAC rejected");bad.resize(100);Write(corrupt,bad);Reject([&]{invalid.Open(corrupt);},"truncated file rejected");
 Write(p,bytes);s.Open(p);for(auto &type:s.tree.parsed.schema.types)if(type.name=="MercenarySaveData")type.name="UnknownSchema";Reject([&]{s.AddDragon();},"unknown schema refused");
 s.Open(p);s.AddDragon();bad=bytes;bad.back()^=1;Write(p,bad);Reject([&]{s.Save(true);},"external changes refuse save");Check(Read(p)==bad,"externally changed file preserved");
 Write(p,bytes);s.Open(p);s.AddDragon();HANDLE writer=CreateFileW(p.c_str(),GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);Check(writer!=INVALID_HANDLE_VALUE,"project test writer opened");Reject([&]{s.Save(false);},"active external writer blocks replacement");CloseHandle(writer);Check(Read(p)==bytes,"writer-busy rejection preserves original");auto none=s.Save(false);Check(none.empty(),"save without backup supported");re.Open(p);Check(Rows(re.tree).back().character==1000799,"no-backup save roundtrip");
 // Independent structural rejection: clear in-memory count and elements only.
 s.Open(sample);for(auto&o:s.tree.parsed.objects)if(o.class_name=="MercenaryClanSaveData")for(auto&f:o.fields)if(f.name=="_mercenaryDataList"){f.list_elements.clear();f.list_count=0;}
 Reject([&]{s.AddDragon();},"empty mercenary and horse list rejected");Check(Read(sample)==bytes,"research baseline unchanged");
 s.Open(sample);const auto safe=s.tree.blob;for(auto&type:s.tree.parsed.schema.types)if(type.name=="KnowledgeElementSaveData")type.fields[1].meta_size=8;Reject([&]{s.AddDragon();},"changed knowledge field width refused");Check(s.tree.blob==safe&&!s.dirty,"knowledge schema rejection leaves session untouched");
 s.Open(sample);s.AddDragon();s.path=Path(L"E:\\Steam\\steamapps\\common\\Crimson Desert\\forbidden.save");Reject([&]{s.Save(false);},"game source destination refused before staging");

 auto hmacBad=bytes;hmacBad[0x2a]^=1;Write(corrupt,hmacBad);Reject([&]{invalid.Open(corrupt);},"HMAC digest mismatch explicitly refused");

 Path recovery=dir/L"恢复验证.save";Write(recovery,bytes);auto obsolete=recovery;obsolete+=L".unlock-backup-1-2.bak";DeleteFileW(obsolete.c_str());auto backup1=recovery;backup1+=L".unlock-backup-1-1.bak";Write(backup1,bytes);
 const auto recoveryBad=std::vector<uint8_t>{'S','A','V','E',1,2,3};Write(recovery,recoveryBad);
 Check(LastBackup(recovery)==backup1,"latest backup found with malformed current save");

 auto backup2=recovery;backup2+=L".unlock-backup-1-2.bak";Write(backup2,bytes);
 auto SetTime=[&](const Path& file,uint64_t created,uint64_t written){HANDLE h=CreateFileW(file.c_str(),FILE_WRITE_ATTRIBUTES,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,nullptr,OPEN_EXISTING,0,nullptr);FILETIME c{DWORD(created),DWORD(created>>32)},w{DWORD(written),DWORD(written>>32)};if(h==INVALID_HANDLE_VALUE||!SetFileTime(h,&c,nullptr,&w))throw std::runtime_error("fixture time setup");CloseHandle(h);};
 SetTime(backup1,100,400);SetTime(backup2,200,300);Check(LastBackup(recovery)==backup2,"newest creation wins despite copied older modification time");Reject([&]{RestoreBackup(recovery,backup1);},"stale backup selection refused before changing save");
 const auto preserved=RestoreBackup(recovery,backup2);Check(Read(recovery)==bytes,"restore is byte-for-byte original");Check(Read(preserved)==recoveryBad,"pre-restore file preserved exactly");Check(Read(backup1)==bytes,"original backup remains unchanged");
 Reject([&]{LastBackup(dir/L"无备份.save");},"missing backup refuses restoration");
 Write(recovery,recoveryBad);writer=CreateFileW(recovery.c_str(),GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);Reject([&]{RestoreBackup(recovery,backup2);},"active writer blocks restore");CloseHandle(writer);Check(Read(recovery)==recoveryBad,"failed busy restoration retains current file");
 Write(backup2,recoveryBad);Reject([&]{RestoreBackup(recovery,backup2);},"invalid backup refuses restore");Check(Read(recovery)==recoveryBad,"invalid backup refusal retains current file");Write(backup2,bytes);
 std::cout<<"CHECKS "<<checks<<"\n";return 0;
 }catch(const std::exception&e){std::cerr<<"FAIL "<<e.what()<<"\n";return 1;}}
