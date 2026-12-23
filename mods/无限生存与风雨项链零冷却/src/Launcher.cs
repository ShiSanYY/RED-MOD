using System;
using System.IO;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
public static class SurvivalHost {
 [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] struct Entry {
  public uint size,module,pid,globalUsage,processUsage;public IntPtr address;public uint imageSize;public IntPtr moduleHandle;
  [MarshalAs(UnmanagedType.ByValTStr,SizeConst=256)]public string name;
  [MarshalAs(UnmanagedType.ByValTStr,SizeConst=260)]public string path;
 }
 public class Module {public long Address;public uint Size;public string Path;}
 [DllImport("kernel32",SetLastError=true)]static extern IntPtr CreateToolhelp32Snapshot(uint flags,uint pid);
 [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]static extern bool Module32FirstW(IntPtr h,ref Entry e);
 [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]static extern bool Module32NextW(IntPtr h,ref Entry e);
 [DllImport("kernel32",SetLastError=true)]public static extern bool CloseHandle(IntPtr h);
 [DllImport("kernel32",SetLastError=true)]static extern IntPtr OpenProcess(uint rights,bool inherit,uint pid);
 [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]static extern bool QueryFullProcessImageNameW(IntPtr h,uint flags,System.Text.StringBuilder s,ref uint size);
 [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]static extern IntPtr GetModuleHandleW(string name);
 [DllImport("kernel32",CharSet=CharSet.Ansi,SetLastError=true)]static extern IntPtr GetProcAddress(IntPtr module,string name);
 [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]static extern bool GetModuleHandleExW(uint flags,IntPtr address,out IntPtr module);
 [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]static extern uint GetModuleFileNameW(IntPtr module,System.Text.StringBuilder path,int length);
 [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]static extern IntPtr LoadLibraryExW(string path,IntPtr reserved,uint flags);
 [DllImport("kernel32",SetLastError=true)]static extern bool FreeLibrary(IntPtr module);
 [DllImport("kernel32",SetLastError=true)]static extern bool ReadProcessMemory(IntPtr h,IntPtr at,byte[] data,UIntPtr size,out UIntPtr read);
 [DllImport("kernel32",SetLastError=true)]static extern bool WriteProcessMemory(IntPtr h,IntPtr at,byte[] data,UIntPtr size,out UIntPtr written);
 [DllImport("kernel32",SetLastError=true)]static extern IntPtr VirtualAllocEx(IntPtr h,IntPtr at,UIntPtr size,uint allocation,uint protect);
 [DllImport("kernel32",SetLastError=true)]static extern bool VirtualFreeEx(IntPtr h,IntPtr at,UIntPtr size,uint release);
 [DllImport("kernel32",SetLastError=true)]static extern IntPtr CreateRemoteThread(IntPtr h,IntPtr attributes,UIntPtr stack,IntPtr start,IntPtr arg,uint flags,out uint tid);
 [DllImport("kernel32",SetLastError=true)]static extern uint WaitForSingleObject(IntPtr h,uint milliseconds);
 [DllImport("kernel32",SetLastError=true)]static extern bool GetExitCodeThread(IntPtr h,out uint code);
 static void Require(bool ok,string what){if(!ok)throw new InvalidOperationException(what+" (Win32 "+Marshal.GetLastWin32Error()+")");}
 public static string Hash(string path){using(var s=File.OpenRead(path))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static bool Same(string a,string b){return String.Equals(System.IO.Path.GetFullPath(a),System.IO.Path.GetFullPath(b),StringComparison.OrdinalIgnoreCase);}
 public static Module[] Modules(uint pid){
  IntPtr h=CreateToolhelp32Snapshot(0x18,pid);Require(h!=new IntPtr(-1),"模块快照失败");var result=new List<Module>();
  try{var e=new Entry();e.size=(uint)Marshal.SizeOf(e);Require(Module32FirstW(h,ref e),"模块读取失败");do{result.Add(new Module{Address=e.address.ToInt64(),Size=e.imageSize,Path=e.path});}while(Module32NextW(h,ref e));Require(Marshal.GetLastWin32Error()==18,"模块枚举不完整");return result.ToArray();}finally{CloseHandle(h);}
 }
 static string Identity(IntPtr h){var s=new System.Text.StringBuilder(32768);uint n=32768;Require(QueryFullProcessImageNameW(h,0,s,ref n),"无法核对游戏进程");return s.ToString();}
 static IntPtr Open(uint pid,uint rights,string game){IntPtr h=OpenProcess(rights,false,pid);Require(h!=IntPtr.Zero,"无法访问游戏，请以与游戏相同权限运行启动器");try{Require(Same(Identity(h),game),"进程身份不符");return h;}catch{CloseHandle(h);throw;}}
 static byte[] Read(IntPtr h,long at,int count){var b=new byte[count];UIntPtr n;Require(ReadProcessMemory(h,new IntPtr(at),b,(UIntPtr)count,out n)&&n.ToUInt64()==(ulong)count,"运行中数据读取失败");return b;}
 static bool Equal(byte[] a,byte[] b,int from){if(a.Length!=b.Length)return false;for(int i=from;i<a.Length;i++)if(a[i]!=b[i])return false;return true;}
 static Module Find(Module[] modules,string path){Module answer=null;foreach(var m in modules)if(Same(m.Path,path)){Require(answer==null,"模块路径不唯一");answer=m;}Require(answer!=null,"未找到目标模块");return answer;}
 static bool SteamChain(IntPtr h,long remote,byte[] raw,byte[] local,Module[] modules,string steam){
  if(raw[0]!=0xe9||!Equal(raw,local,5))return false;
  long bridge=remote+5+BitConverter.ToInt32(raw,1);var b=Read(h,bridge,14);long target;
  if(b[0]==0xff&&b[1]==0x25&&BitConverter.ToInt32(b,2)==0)target=BitConverter.ToInt64(b,6);
  else if(b[0]==0xe9){for(int i=5;i<14;i++)if(b[i]!=0)return false;target=bridge+5+BitConverter.ToInt32(b,1);}else return false;
  string path=System.IO.Path.Combine(steam,"gameoverlayrenderer64.dll");
  foreach(var m in modules)if(Same(m.Path,path)&&target==m.Address+0xad730&&m.Size>0xad750){
   if(Hash(path)!="59057f983ae6f02b7eb2495bf65e0430129dd81dff8d9628c764bd1a07e23fee")return false;
   return Equal(Read(h,target,32),Hex("48895c2410574883ec50803df7310e0000488bd9746d488b7c2458488bd14c8bc7".Substring(0,64)),0);
  }return false;
 }
 public static byte[] Hex(string text){var b=new byte[text.Length/2];for(int i=0;i<b.Length;i++)b[i]=Convert.ToByte(text.Substring(i*2,2),16);return b;}
 static IntPtr Loader(IntPtr h,Module[] modules,string steam){
  IntPtr fn=GetProcAddress(GetModuleHandleW("kernel32.dll"),"LoadLibraryW"),owner;Require(fn!=IntPtr.Zero,"Windows 加载器不可用");Require(GetModuleHandleExW(6,fn,out owner),"无法核对加载器模块");
  var path=new System.Text.StringBuilder(32768);Require(GetModuleFileNameW(owner,path,path.Capacity)!=0,"加载器路径读取失败");var m=Find(modules,path.ToString());long offset=fn.ToInt64()-owner.ToInt64();Require(offset>=0&&offset+32<m.Size,"加载器地址越界");long remote=m.Address+offset;
  var local=new byte[32];Marshal.Copy(fn,local,0,32);var raw=Read(h,remote,32);Require(Equal(raw,local,0)||SteamChain(h,remote,raw,local,modules,steam),"检测到未适配的加载器修改，已停止");return new IntPtr(remote);
 }
 public static void CheckSite(uint pid,string game,long imageBase,long rva,string hex){var expected=Hex(hex);IntPtr h=Open(pid,0x1010,game);try{Require(Equal(Read(h,imageBase+rva,expected.Length),expected,0),"已有其他模块占用功能入口，请下次正常启动游戏后使用此包");}finally{CloseHandle(h);}}
 public static void PreflightLoader(uint pid,string game,string steam){IntPtr h=Open(pid,0x1010,game);try{Loader(h,Modules(pid),steam);}finally{CloseHandle(h);}}
 public static void Load(uint pid,string game,string steam,string dll,string marker){
  IntPtr h=Open(pid,0x43a,game),buffer=IntPtr.Zero,thread=IntPtr.Zero;bool started=false,finished=false;
  try{
   var modules=Modules(pid);foreach(var m in modules)Require(!String.Equals(System.IO.Path.GetFileName(m.Path),System.IO.Path.GetFileName(dll),StringComparison.OrdinalIgnoreCase),"同名模块已经加载");
   var fn=Loader(h,modules,steam);var bytes=System.Text.Encoding.Unicode.GetBytes(System.IO.Path.GetFullPath(dll)+"\0");buffer=VirtualAllocEx(h,IntPtr.Zero,(UIntPtr)bytes.Length,0x3000,4);Require(buffer!=IntPtr.Zero,"加载路径内存分配失败");UIntPtr n;Require(WriteProcessMemory(h,buffer,bytes,(UIntPtr)bytes.Length,out n)&&n.ToUInt64()==(ulong)bytes.Length,"加载路径写入失败");
   uint tid;thread=CreateRemoteThread(h,IntPtr.Zero,UIntPtr.Zero,fn,buffer,0,out tid);Require(thread!=IntPtr.Zero,"无法创建加载线程");started=true;finished=WaitForSingleObject(thread,10000)==0;
   if(!finished){File.WriteAllText(marker,"PID="+pid+"\n操作结果未确定，请勿重试；下次正常启动游戏后再使用。\n");throw new InvalidOperationException("加载结果未确定，已保留缓冲区并停止；不要重试当前进程。");}
   Find(Modules(pid),dll);
  }finally{if(buffer!=IntPtr.Zero&&(!started||finished))VirtualFreeEx(h,buffer,UIntPtr.Zero,0x8000);if(thread!=IntPtr.Zero)CloseHandle(thread);CloseHandle(h);}
 }
 public static uint Command(uint pid,string game,string dll,string name,string marker){
  if(name!="StartMod"&&name!="StopMod"&&name!="ModState"&&name!="ModActive"&&name!="EnabledFlags")throw new ArgumentException("不支持的命令");
  var remote=Find(Modules(pid),dll);IntPtr local=LoadLibraryExW(dll,IntPtr.Zero,1);Require(local!=IntPtr.Zero,"无法只读映射本地模块");
  IntPtr h=IntPtr.Zero,thread=IntPtr.Zero;
  try{var fn=GetProcAddress(local,name);Require(fn!=IntPtr.Zero,"模块命令缺失");long offset=fn.ToInt64()-local.ToInt64();Require(offset>=0&&offset+24<remote.Size,"模块命令地址越界");var bytes=new byte[24];Marshal.Copy(fn,bytes,0,24);
   h=Open(pid,0x43a,game);Require(Equal(bytes,Read(h,remote.Address+offset,24),0),"模块命令字节不符");uint tid;thread=CreateRemoteThread(h,IntPtr.Zero,UIntPtr.Zero,new IntPtr(remote.Address+offset),IntPtr.Zero,0,out tid);Require(thread!=IntPtr.Zero,"无法调用模块命令");
   if(WaitForSingleObject(thread,10000)!=0){File.WriteAllText(marker,"PID="+pid+"\n命令="+name+"\n结果未确定，请勿重试当前进程。\n");throw new InvalidOperationException("命令执行结果未确定，已停止，请勿重试。");}
   uint result;Require(GetExitCodeThread(thread,out result),"命令结果读取失败");return result;
  }finally{if(thread!=IntPtr.Zero)CloseHandle(thread);if(h!=IntPtr.Zero)CloseHandle(h);FreeLibrary(local);}
 }
}
