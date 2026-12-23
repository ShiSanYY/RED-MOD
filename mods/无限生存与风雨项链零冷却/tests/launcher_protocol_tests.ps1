$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$out=Join-Path $modRoot 'build/release-1.0.0'
Add-Type -Path (Join-Path $modRoot 'src/Launcher.cs')
$ownProcess=[Diagnostics.Process]::GetCurrentProcess()
$ownPath=$ownProcess.MainModule.FileName
$ownPid=[uint32]$ownProcess.Id
$marker=Join-Path $out 'fixture-uncertain.txt'
if(Test-Path -LiteralPath $marker){throw 'Previous fixture outcome uncertain'}
foreach($name in @('SurvivalResources.dll','SurvivalProtection.dll')){
 $dllPath=Join-Path $out $name
 [SurvivalHost]::PreflightLoader($ownPid,$ownPath,'E:\Steam')
 [SurvivalHost]::Load($ownPid,$ownPath,'E:\Steam',$dllPath,$marker)
 if([SurvivalHost]::Command($ownPid,$ownPath,$dllPath,'ModState',$marker) -ne 0){throw 'DLL initialized without explicit start'}
 if([SurvivalHost]::Command($ownPid,$ownPath,$dllPath,'StartMod',$marker) -ne 3){throw 'Wrong host not rejected'}
 if([SurvivalHost]::Command($ownPid,$ownPath,$dllPath,'ModActive',$marker) -ne 0){throw 'Wrong host activated'}
 if([SurvivalHost]::Command($ownPid,$ownPath,$dllPath,'StopMod',$marker) -ne 0){throw 'Stop failed'}
}
'Windows loader and command protocol passed in owned PowerShell fixture; both DLLs refused non-game host; no game process modified.' | Tee-Object -FilePath (Join-Path $out 'launcher-protocol-result.txt')
