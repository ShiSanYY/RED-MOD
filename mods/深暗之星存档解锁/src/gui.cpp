#define UNICODE
#define _UNICODE
#include <windows.h>
#include <commdlg.h>
#include <iostream>
#include <fstream>
#include "unlock_core.h"
#include "utf8_path.h"
namespace {
constexpr int OpenId=101,UnlockId=102,SaveId=103,ListId=104,PathId=105,StatusId=106,RestoreId=107;
Unlock::Session session;Unlock::Path selectedPath;HWND root,pathLabel,status,list,unlockButton,saveButton,restoreButton;HFONT font;bool opened=false;
void Error(const std::exception&e){
 std::wstring text=L"操作未完成。请检查存档文件和所在目录。\n\n";
 std::string why=e.what();
 if(why.find("Native mount")!=std::string::npos)text=L"这个存档含有旧版解锁器生成的异常记录。请关闭此提示，点击“恢复上次备份”，先恢复原存档。\n\n";
 else if(why.find("busy")!=std::string::npos)text=L"存档正在被其他程序使用，本次未覆盖。请等游戏保存完成后再试。\n\n";
 else if(why.find("schema")!=std::string::npos)text=L"这个存档的数据结构与已验证版本不同，工具已停止修改。\n请先在当前游戏加载它，另存到新槽，再打开新存档。\n\n";
 else if(why.find("At least")!=std::string::npos)text=L"存档需要已有至少一名佣兵或一匹马，才能解锁。\n\n";
 else if(why.find("changed")!=std::string::npos)text=L"存档在打开后被其他程序改动，请重新打开后再操作。\n\n";
 else if(why.find("Backup")!=std::string::npos)text=L"备份失败，本次未覆盖原存档。请检查目录权限和磁盘空间。\n\n";
 else if(why.find("integrity")!=std::string::npos||why.find("LZ4")!=std::string::npos||why.find("Truncated")!=std::string::npos)text=L"存档校验或解压失败，请使用完整、未损坏的 .save 文件。\n\n";
 else if(why.find("forbidden")!=std::string::npos||why.find("Linked")!=std::string::npos)text=L"此文件位置受保护，或文件使用了链接。请改用普通存档文件。\n\n";
 text+=L"诊断："+Utf8Wide(why);MessageBoxW(root,text.c_str(),L"深暗之星解锁器",MB_OK|MB_ICONERROR);
}
void Refresh(){
 SendMessageW(list,LB_RESETCONTENT,0,0);bool exists=false;
 if(opened){for(auto r:Unlock::Rows(session.tree)){exists|=r.character==1000799;
  std::wstring name=r.character==1000799?L"深暗之星":r.character==1004233?L"飞龙":L"佣兵／坐骑";
  std::wstring line=name+L"    角色编号："+std::to_wstring(r.character)+L"    记录编号："+std::to_wstring(r.number);SendMessageW(list,LB_ADDSTRING,0,(LPARAM)line.c_str());}
 }
 const bool repair=opened&&Unlock::CanRepairDragon(session.tree);SetWindowTextW(unlockButton,repair?L"修复深暗之星召唤":L"解锁深暗之星");
 EnableWindow(unlockButton,opened&&(!exists||repair));EnableWindow(saveButton,opened&&session.dirty);
 bool haveBackup=false;if(!selectedPath.empty())try{haveBackup=!Unlock::LastBackup(selectedPath).empty();}catch(...){} EnableWindow(restoreButton,haveBackup);
 std::wstring statusText=opened?(session.dirty?L"深暗之星记录已更新，尚未保存。按 Ctrl+S 保存。":repair?L"发现解锁缺项。点击“修复深暗之星召唤”，再按 Ctrl+S 保存。":exists?L"这个存档已有深暗之星，无需重复解锁。":L"已打开存档。点击“解锁深暗之星”，确认后按 Ctrl+S 保存。"):!selectedPath.empty()?L"此存档无法解析。若已有备份，可以点击“恢复上次备份”。":L"先打开要修改的 .save 存档。";
 SetWindowTextW(status,statusText.c_str());SetWindowTextW(pathLabel,!selectedPath.empty()?selectedPath.c_str():L"尚未打开存档");
 SetWindowTextW(root,session.dirty?L"深暗之星解锁器 0.1.3（测试） * 未保存":L"深暗之星解锁器 0.1.3（测试）");
}
bool Save(){if(!opened||!session.dirty)return true;
 int choice=MessageBoxW(root,L"保存前是否建立备份？\n\n建议选择“是”。备份保存在原存档旁，文件名以 .bak 结尾。",L"保存存档",MB_YESNOCANCEL|MB_ICONQUESTION|MB_DEFBUTTON1);
 if(choice==IDCANCEL)return false;
 try{auto backup=session.Save(choice==IDYES);Refresh();std::wstring text=L"保存完成。\n请在游戏中重新加载刚修改的存档。";if(!backup.empty())text+=L"\n\n备份位置：\n"+backup.wstring();MessageBoxW(root,text.c_str(),L"保存完成",MB_OK|MB_ICONINFORMATION);return true;}catch(const std::exception&e){Error(e);return false;}
}
bool Pending(){if(!session.dirty)return true;const auto choice=MessageBoxW(root,L"当前修改尚未保存，是否先保存？",L"未保存的修改",MB_YESNOCANCEL|MB_ICONQUESTION);return choice==IDNO||(choice==IDYES&&Save());}
void Open(){if(!Pending())return;wchar_t file[32768]{};wchar_t local[32768]{};GetEnvironmentVariableW(L"LOCALAPPDATA",local,32768);std::wstring initial=std::wstring(local)+L"\\Pearl Abyss\\CD\\save";
 OPENFILENAMEW dialog{};dialog.lStructSize=sizeof(dialog);dialog.hwndOwner=root;dialog.lpstrFilter=L"游戏存档 (*.save)\0*.save\0所有文件\0*.*\0";dialog.lpstrFile=file;dialog.nMaxFile=32768;dialog.lpstrInitialDir=initial.c_str();dialog.lpstrTitle=L"打开要修改的存档";dialog.Flags=OFN_FILEMUSTEXIST|OFN_PATHMUSTEXIST|OFN_NOCHANGEDIR;
 if(!GetOpenFileNameW(&dialog))return;
 selectedPath=Unlock::Path(file);session=Unlock::Session{};opened=false;
 try{session.Open(selectedPath);opened=true;Refresh();}catch(const std::exception&e){Refresh();Error(e);}
}
void Restore(){if(selectedPath.empty())return;
 try{const auto backup=Unlock::LastBackup(selectedPath);std::wstring text=L"恢复下面这份最近备份？\n\n"+backup.wstring()+L"\n\n当前存档会另存为 .unlock-before-restore-… .bak，再将备份原样恢复。未保存的修改会放弃。\n\n请先退出游戏，避免游戏随后自动覆盖恢复结果。";
  if(MessageBoxW(root,text.c_str(),L"恢复上次备份",MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2)!=IDYES)return;
  auto preserved=Unlock::RestoreBackup(selectedPath,backup);session.Open(selectedPath);opened=true;Refresh();text=L"备份已原样恢复，原备份仍保留。\n\n恢复前的文件另存于：\n"+preserved.wstring()+L"\n\n请重新启动游戏并加载此存档。";MessageBoxW(root,text.c_str(),L"恢复完成",MB_OK|MB_ICONINFORMATION);
 }catch(const std::exception&e){Error(e);}
}
void UnlockDragon(){if(!opened)return;const bool repair=Unlock::CanRepairDragon(session.tree);
 const auto text=repair?L"修复旧版加入的深暗之星记录？\n\n补齐“召唤飞龙”知识，必要时修正本工具的归属标志。\n不重复插入，不推进任务或其他知识。\n确认后请按 Ctrl+S 保存，建议建立备份。":L"向这个存档加入深暗之星（角色编号 1000799）？\n\n存档需要已有至少一名佣兵或一匹马。\n同时补齐“召唤飞龙”知识，不推进任务。\n确认后请按 Ctrl+S 保存。";
 int answer=MessageBoxW(root,text,repair?L"修复深暗之星召唤":L"解锁深暗之星",MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2);if(answer!=IDYES)return;
 try{if(repair)session.RepairDragon();else session.AddDragon();Refresh();}catch(const std::exception&e){Error(e);}
}
HWND Control(const wchar_t*kind,const wchar_t*text,DWORD style,int x,int y,int w,int h,int id=0){auto hwnd=CreateWindowExW(0,kind,text,WS_CHILD|WS_VISIBLE|style,x,y,w,h,root,(HMENU)(INT_PTR)id,GetModuleHandleW(nullptr),nullptr);SendMessageW(hwnd,WM_SETFONT,(WPARAM)font,TRUE);return hwnd;}
LRESULT CALLBACK Proc(HWND hwnd,UINT message,WPARAM w,LPARAM l){switch(message){
 case WM_CREATE:root=hwnd;font=CreateFontW(-18,0,0,0,FW_NORMAL,FALSE,FALSE,FALSE,DEFAULT_CHARSET,OUT_DEFAULT_PRECIS,CLIP_DEFAULT_PRECIS,CLEARTYPE_QUALITY,DEFAULT_PITCH,L"Microsoft YaHei UI");
  Control(L"STATIC",L"深暗之星存档解锁",0,24,18,400,30);Control(L"BUTTON",L"打开 .save…",WS_TABSTOP,580,14,160,38,OpenId);
  pathLabel=Control(L"EDIT",L"",ES_READONLY|ES_AUTOHSCROLL|WS_BORDER,24,64,716,32,PathId);
  Control(L"BUTTON",L"佣兵／坐骑",BS_GROUPBOX,24,112,716,230);
  list=Control(L"LISTBOX",L"",WS_BORDER|WS_VSCROLL|LBS_NOINTEGRALHEIGHT,40,148,684,176,ListId);
  unlockButton=Control(L"BUTTON",L"解锁深暗之星",WS_TABSTOP,24,360,205,40,UnlockId);saveButton=Control(L"BUTTON",L"保存（Ctrl+S）",WS_TABSTOP,535,360,205,40,SaveId);
  restoreButton=Control(L"BUTTON",L"恢复上次备份",WS_TABSTOP,245,360,205,40,RestoreId);
  status=Control(L"STATIC",L"",0,24,414,716,32,StatusId);Control(L"STATIC",L"修复测试版 · 支持直接修复旧版记录 · 游戏召唤待验收",0,24,456,716,30);Refresh();return 0;
 case WM_COMMAND:if(HIWORD(w)==BN_CLICKED||HIWORD(w)==1){switch(LOWORD(w)){case OpenId:Open();break;case UnlockId:UnlockDragon();break;case SaveId:Save();break;case RestoreId:Restore();break;}return 0;}break;
 case WM_CLOSE:if(Pending())DestroyWindow(hwnd);return 0;
 case WM_DESTROY:DeleteObject(font);PostQuitMessage(0);return 0;
 }return DefWindowProcW(hwnd,message,w,l);}
}
int wmain(int argc,wchar_t**argv){SetProcessDPIAware();HINSTANCE instance=GetModuleHandleW(nullptr);WNDCLASSW klass{};klass.lpfnWndProc=Proc;klass.hInstance=instance;klass.lpszClassName=L"BlackstarSaveUnlocker";klass.hCursor=LoadCursorW(nullptr,IDC_ARROW);klass.hbrBackground=(HBRUSH)(COLOR_WINDOW+1);if(!RegisterClassW(&klass))return 2;
 RECT rect{0,0,768,504};AdjustWindowRect(&rect,WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU|WS_MINIMIZEBOX,FALSE);auto hwnd=CreateWindowW(klass.lpszClassName,L"深暗之星解锁器",WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU|WS_MINIMIZEBOX,CW_USEDEFAULT,CW_USEDEFAULT,rect.right-rect.left,rect.bottom-rect.top,nullptr,nullptr,instance,nullptr);if(!hwnd)return 3;
 if(argc==3&&std::wstring(argv[1])==L"--self-test-repair"){
  try{selectedPath=Unlock::Path(argv[2]);session.Open(selectedPath);opened=true;const auto count=Unlock::Rows(session.tree).size();Refresh();wchar_t label[80]{};GetWindowTextW(unlockButton,label,80);
   if(!IsWindowEnabled(unlockButton)||IsWindowEnabled(saveButton)||std::wstring(label)!=L"修复深暗之星召唤")throw std::runtime_error("missing knowledge repair UI state");
   session.RepairDragon();Refresh();if(IsWindowEnabled(unlockButton)||!IsWindowEnabled(saveButton)||SendMessageW(list,LB_GETCOUNT,0,0)!=LRESULT(count))throw std::runtime_error("knowledge repaired UI state");
   session.dirty=false;DestroyWindow(hwnd);std::cout<<"PASS existing dragon missing knowledge: repair button, unsaved state, unchanged mount count\n";return 0;
  }catch(const std::exception&e){std::cerr<<e.what();session.dirty=false;DestroyWindow(hwnd);return 1;}
 }
 if(argc==3&&std::wstring(argv[1])==L"--self-test"){
  try{if(IsWindowEnabled(unlockButton)||IsWindowEnabled(saveButton))throw std::runtime_error("initial button state");selectedPath=Unlock::Path(argv[2]);session.Open(selectedPath);opened=true;const auto expected=Unlock::Rows(session.tree).size()+1;Refresh();if(!IsWindowEnabled(unlockButton)||IsWindowEnabled(saveButton))throw std::runtime_error("loaded button state");session.AddDragon();Refresh();if(IsWindowEnabled(unlockButton)||!IsWindowEnabled(saveButton)||SendMessageW(list,LB_GETCOUNT,0,0)!=LRESULT(expected))throw std::runtime_error("changed UI state");session.dirty=false;
   for(const auto&o:session.tree.parsed.objects)if(o.class_name=="MercenaryClanSaveData")for(const auto&f:o.fields)if(f.name=="_mercenaryDataList")for(const auto&field:f.list_elements.back().child_fields)if(field.name=="_isMainMercenary")session.tree.blob[field.start_offset]=0;
   ParcEngine::Reparse(session.tree);Refresh();wchar_t label[80]{};GetWindowTextW(unlockButton,label,80);if(!IsWindowEnabled(unlockButton)||std::wstring(label)!=L"修复深暗之星召唤"||IsWindowEnabled(saveButton))throw std::runtime_error("legacy repair UI state");
   session.RepairDragon();Refresh();if(IsWindowEnabled(unlockButton)||!IsWindowEnabled(saveButton)||SendMessageW(list,LB_GETCOUNT,0,0)!=LRESULT(expected))throw std::runtime_error("repaired UI state");session.dirty=false;
   auto copy=Unlock::Path(argv[0]).parent_path()/L"gui-restore-test.save";auto backup=copy;backup+=L".unlock-backup-1-1.bak";CopyFileW(argv[2],backup.c_str(),FALSE);std::ofstream damaged(copy,std::ios::binary);damaged<<"damaged";damaged.close();selectedPath=copy;session=Unlock::Session{};opened=false;
   bool rejected=false;try{session.Open(copy);}catch(...){rejected=true;}Refresh();if(!rejected||!IsWindowEnabled(restoreButton)||IsWindowEnabled(unlockButton)||IsWindowEnabled(saveButton))throw std::runtime_error("restore-only UI state");
   auto preserved=Unlock::RestoreBackup(copy,Unlock::LastBackup(copy));session.Open(copy);opened=true;Refresh();if(!IsWindowEnabled(unlockButton)||IsWindowEnabled(saveButton)||!IsWindowEnabled(restoreButton))throw std::runtime_error("restored UI state");
   session.dirty=false;DestroyWindow(hwnd);std::cout<<"PASS hidden window controls, Chinese labels, loaded, unsaved, unreadable-file restore-only and restored states\n";return 0;}catch(const std::exception&e){std::cerr<<e.what();session.dirty=false;DestroyWindow(hwnd);return 1;}
 }
 ShowWindow(hwnd,SW_SHOWDEFAULT);UpdateWindow(hwnd);ACCEL keys[2]={{FVIRTKEY|FCONTROL,'S',SaveId},{FVIRTKEY|FCONTROL,'O',OpenId}};auto accelerators=CreateAcceleratorTableW(keys,2);MSG msg{};
 while(GetMessageW(&msg,nullptr,0,0)>0)if(!TranslateAcceleratorW(hwnd,accelerators,&msg)&&!IsDialogMessageW(hwnd,&msg)){TranslateMessage(&msg);DispatchMessageW(&msg);}DestroyAcceleratorTable(accelerators);return 0;
}
