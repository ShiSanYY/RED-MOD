param([ValidateSet('Start','Stop','Check','SelfTest')][string]$Mode='Start')
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=New-Object System.Text.UTF8Encoding
$packageRoot=$PSScriptRoot
$gamePath='E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe'
$steamPath='E:\Steam'
$gameHash='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454'
$runtimePath=Join-Path $packageRoot '.runtime'
$oldTemp=$env:TEMP;$oldTmp=$env:TMP
$guard=$null;$haveGuard=$false
try {
 if(-not [Environment]::Is64BitProcess){throw '请使用 64 位 Windows PowerShell 启动。'}
 if($packageRoot.StartsWith('E:\Steam\steamapps\common\Crimson Desert',[StringComparison]::OrdinalIgnoreCase)){throw '请将整个 Mod 文件夹放在游戏目录之外。'}
 New-Item -ItemType Directory -Path $runtimePath -Force | Out-Null
 $env:TEMP=$runtimePath;$env:TMP=$runtimePath
 $manifest=Get-Content -LiteralPath (Join-Path $packageRoot 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
 foreach($file in $manifest.files){
  if($file.name -ne [IO.Path]::GetFileName($file.name)){throw '清单路径无效。'}
  $full=Join-Path $packageRoot $file.name
  if((Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLowerInvariant() -ne $file.sha256){throw ('文件校验失败：'+$file.name+'；请重新解压原始包。')}
 }
 Add-Type -Path (Join-Path $packageRoot 'Launcher.cs')
 if($Mode -eq 'SelfTest'){
  $selfModules=[SurvivalHost]::Modules([uint32]$PID)
  if($selfModules.Count -lt 1){throw '本机模块枚举失败。'}
  Write-Output '包文件校验和本机读取自检通过；未访问或修改游戏进程。';exit 0
 }
 $games=@(Get-Process -Name CrimsonDesert -ErrorAction SilentlyContinue)
 if($games.Count -ne 1){throw '请先启动游戏并进入可以操作角色的场景，然后再次点击启动 Mod。'}
 $gamePid=[uint32]$games[0].Id
 $guard=New-Object Threading.Mutex($false,('Local\CrimsonSurvival-'+$gamePid))
 $haveGuard=$guard.WaitOne(0)
 if(-not $haveGuard){throw '另一份启动器正在操作此游戏，请勿同时运行。'}
 $marker=Join-Path $runtimePath ('uncertain-'+$gamePid+'.txt')
 if(Test-Path -LiteralPath $marker){throw '此进程有未确定的操作结果；请等下次正常启动游戏后再使用。'}
 if([SurvivalHost]::Hash($gamePath) -ne $gameHash){throw '游戏版本不匹配，本包仅支持 1.0.0.2760；未修改游戏。'}
 $dlls=@('SurvivalResources.dll','SurvivalProtection.dll')
 $mapped=[SurvivalHost]::Modules($gamePid)
 $legacy=@($mapped | Where-Object {[IO.Path]::GetFileName($_.Path) -match '^(ResourceTrial|ResourceTrace|ResourceDual|ResourceEvaluated|ProtectionTrial|ResourceReleaseCandidate).*\.dll$'})
 if($legacy.Count -gt 0){throw '当前游戏还保留研发测试模块。请在你下次正常重新进入游戏后使用本包；不要覆盖或热卸载测试模块。'}
 foreach($name in $dlls){
  $sameName=@($mapped | Where-Object {[IO.Path]::GetFileName($_.Path) -ieq $name})
  if($sameName.Count -gt 0 -and $sameName[0].Path -ine (Join-Path $packageRoot $name)){throw '另一个目录中的本 Mod 已加载，请使用原目录停用，或等下次正常启动游戏。'}
 }
 if($Mode -eq 'Stop'){
  foreach($name in $dlls){$dllPath=Join-Path $packageRoot $name;if(@($mapped | Where-Object {$_.Path -ieq $dllPath}).Count){$result=[SurvivalHost]::Command($gamePid,$gamePath,$dllPath,'StopMod',$marker);if($result -ne 0){throw ('停用失败：'+$name)}}}
  Write-Output '已停用所有功能。游戏继续运行，模块将在游戏正常退出后释放。';exit 0
 }
 $main=@($mapped | Where-Object {$_.Path -ieq $gamePath})
 if($main.Count -ne 1){throw '游戏模块身份不符。'}
 foreach($name in $dlls){
  if(@($mapped | Where-Object {$_.Path -ieq (Join-Path $packageRoot $name)}).Count -eq 0){
   foreach($site in $manifest.sites | Where-Object {$_.module -eq $name}){[SurvivalHost]::CheckSite($gamePid,$gamePath,$main[0].Address,[Convert]::ToInt64($site.rva,16),$site.bytes)}
  }
 }
 [SurvivalHost]::PreflightLoader($gamePid,$gamePath,$steamPath)
 if($Mode -eq 'Check'){Write-Output '文件、游戏版本、入口和 Windows 加载器检查通过；未加载或启动功能。';exit 0}
 $started=New-Object 'System.Collections.Generic.List[string]'
 try {
  foreach($name in $dlls){
   $dllPath=Join-Path $packageRoot $name
   $fresh=[SurvivalHost]::Modules($gamePid)
   if(@($fresh | Where-Object {$_.Path -ieq $dllPath}).Count -eq 0){[SurvivalHost]::Load($gamePid,$gamePath,$steamPath,$dllPath,$marker)}
   $result=[SurvivalHost]::Command($gamePid,$gamePath,$dllPath,'StartMod',$marker)
   if($result -ne 2){throw ('模块未启动，状态码 '+$result+'：'+$name+'。请确保已进入可操作场景；状态 4/5/6/7 需要下次正常启动游戏后再尝试。')}
   $started.Add($dllPath)
   if([SurvivalHost]::Command($gamePid,$gamePath,$dllPath,'ModActive',$marker) -ne 1){throw '模块未处于启用状态。'}
  }
 } catch {
  $failure=$_
  if(-not (Test-Path -LiteralPath $marker)){foreach($dllPath in $started){try{[SurvivalHost]::Command($gamePid,$gamePath,$dllPath,'StopMod',$marker) | Out-Null}catch{Write-Warning '自动停用结果无法确定，请勿继续重复启动。';break}}}
  throw $failure
 }
 Write-Output 'Mod 已启用，无五分钟限制，可关闭本窗口。默认全部开启。'
 Write-Output '修改 Survival.ini 后，再次点击启动 Mod 可重新读取开关；点击停用 Mod 可停止效果。'
 Write-Output '坠落、溺水、即死和实际角色切换未做游戏内验收；详见使用说明。'
} catch {Write-Host ('未完成：'+$_.Exception.Message) -ForegroundColor Red;exit 1}
finally {if($haveGuard){$guard.ReleaseMutex()};if($guard){$guard.Dispose()};$env:TEMP=$oldTemp;$env:TMP=$oldTmp}
