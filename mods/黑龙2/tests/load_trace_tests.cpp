#include "game/crash_trace.h"
#include <windows.h>
#include <cstdio>
#include <fstream>
#include <string>
#include <filesystem>
volatile LONG continued{},ignored{};
LONG CALLBACK after(EXCEPTION_POINTERS*x){if(x->ExceptionRecord->ExceptionCode==EXCEPTION_ACCESS_VIOLATION){InterlockedIncrement(&continued);return EXCEPTION_CONTINUE_EXECUTION;}if(x->ExceptionRecord->ExceptionCode==0xe0424242){InterlockedIncrement(&ignored);return EXCEPTION_CONTINUE_EXECUTION;}return EXCEPTION_CONTINUE_SEARCH;}
int wmain(int argc,wchar_t**argv){if(argc!=2)return 2;auto path=std::filesystem::path(argv[1]);if(std::filesystem::exists(path))return 3;if(heilong::crashtrace::Start((path.parent_path()/L"nonexistent-trace-test"/L"trace.log").c_str()))return 4;if(!heilong::crashtrace::Start(path.c_str()))return 5;auto h=AddVectoredExceptionHandler(0,after);if(!h)return 6;ULONG_PTR params[]={1,0x1234};RaiseException(0xe0424242,0,0,nullptr);for(int i=0;i<10;++i)RaiseException(EXCEPTION_ACCESS_VIOLATION,0,2,params);if(continued!=10||ignored!=1)return 7;RemoveVectoredExceptionHandler(h);std::ifstream f(path,std::ios::binary);std::string text((std::istreambuf_iterator<char>(f)),{});unsigned events=0,ends=0;for(size_t p=0;(p=text.find("EXCEPTION event=",p))!=std::string::npos;++p)++events;for(size_t p=0;(p=text.find("END_EXCEPTION",p))!=std::string::npos;++p)++ends;if(events!=8||ends!=8||text.find("e0424242")!=std::string::npos||text.find("operation=1 address=0x1234")==std::string::npos||text.find("module=")==std::string::npos||text.find("RSP=")==std::string::npos)return 8;puts("PASS observer did not consume any of 10 exceptions; downstream handler ran exactly 10 times");puts("PASS unrelated exceptions ignored and downstream preserved");puts("PASS failed output path safely refused");puts("PASS event bound 8, complete records, RIP module, register and fault address captured");return 0;}

