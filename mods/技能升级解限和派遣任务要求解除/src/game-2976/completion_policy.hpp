#pragma once
namespace jineng {
struct CompletionNotice {
 bool announced{},upgraded{};
 void reset(){announced=false;upgraded=false;}
 void observe(unsigned result){if(result==1)upgraded=true;}
 bool eligible(unsigned result,bool foreground,bool busy)const{
  return upgraded&&!announced&&result==4&&foreground&&!busy;
 }
 void started(){announced=true;}
};
}
