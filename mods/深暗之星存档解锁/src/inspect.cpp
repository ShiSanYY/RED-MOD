#include "save_parser_cpp.h"
#include "utf8_path.h"
#include <cstdio>
#include <exception>
int wmain(int argc,wchar_t**argv){try{if(argc!=2)return 2;const auto p=SaveParserCpp::ParseFile(WideUtf8(argv[1]));const auto text=SaveParserCpp::ToJson(p);fwrite(text.data(),1,text.size(),stdout);return 0;}catch(const std::exception&e){fprintf(stderr,"%s",e.what());return 1;}}
