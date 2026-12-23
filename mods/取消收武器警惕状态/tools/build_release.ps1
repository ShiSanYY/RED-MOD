param(
 [string]$ZigPath = '',
 [string]$Version = '1.0.0'
)
$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
if($Version -notmatch '^\d+\.\d+\.\d+$'){throw 'Version must be numeric major.minor.patch'}
if(!$ZigPath){$ZigPath=Join-Path (Split-Path -Parent $modRoot) '冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'}
$zig=(Resolve-Path -LiteralPath $ZigPath).Path
$out=Join-Path $modRoot "build/release-$Version"
$dep=Join-Path $modRoot 'vendor/safetyhook-0.6.9'
$src=Join-Path $modRoot 'src/release'
if(Test-Path -LiteralPath (Join-Path $out 'PUBLISHED.json')){throw 'Published build is immutable. Use a new version.'}
$savedGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$savedLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 New-Item -ItemType Directory -Path $out -Force | Out-Null
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache'
 $env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
 & $zig cc -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis-compile.log')
 if($LASTEXITCODE -ne 0){throw 'Zydis compilation failed'}
 & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'hook.obj') *> (Join-Path $out 'hook-compile.log')
 if($LASTEXITCODE -ne 0){throw 'SafetyHook compilation failed'}
 $common=@('-std=c++23','-O2','-Wall','-Wextra','-Werror','-DZYDIS_STATIC_BUILD','-I',$dep,'-I',$src)
 $objects=@((Join-Path $out 'zydis.obj'),(Join-Path $out 'hook.obj'),(Join-Path $src 'native_bridge.S'))
 foreach($test in @('bridge_tests','release_policy_tests')) {
  $extra=@();if($test -eq 'bridge_tests'){$extra=@((Join-Path $modRoot 'tests/bridge_fixture.S'))}
  & $zig c++ @common (Join-Path $modRoot "tests/$test.cpp") @extra @objects -lbcrypt -o (Join-Path $out "$test.exe") *> (Join-Path $out "$test-compile.log")
  if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out "$test-compile.log") -Tail 30;throw "$test compilation failed"}
  & (Join-Path $out "$test.exe") | Tee-Object -FilePath (Join-Path $out "$test-result.txt")
  if($LASTEXITCODE -ne 0){throw "$test failed"}
 }
 & $zig c++ @common -shared (Join-Path $src 'sheathed_alert.cpp') @objects -lbcrypt -o (Join-Path $out 'CrimsonSheathedMovement.asi') *> (Join-Path $out 'asi-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'asi-compile.log') -Tail 30;throw 'ASI compilation failed'}
 & $zig c++ -std=c++23 -O2 -Wall -Wextra -Werror -municode (Join-Path $modRoot 'tests/release_host.cpp') -o (Join-Path $out 'release_host.exe') *> (Join-Path $out 'host-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'host-compile.log') -Tail 30;throw 'Host compilation failed'}
 $inputs=@()
 foreach($folder in @('src/release','vendor','tests')) {
  foreach($item in Get-ChildItem -LiteralPath (Join-Path $modRoot $folder) -File -Recurse) {
   $inputs+=@{path=$item.FullName.Substring($modRoot.Length+1).Replace('\','/');sha256=(Get-FileHash -LiteralPath $item.FullName).Hash.ToLowerInvariant()}
  }
 }
 $inputs+=@{path='tools/build_release.ps1';sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}
 $manifest=@{version=$Version;asi_sha256=(Get-FileHash -LiteralPath (Join-Path $out 'CrimsonSheathedMovement.asi')).Hash.ToLowerInvariant();zig_version=(& $zig version);zig_sha256=(Get-FileHash -LiteralPath $zig).Hash.ToLowerInvariant();game_version='1.0.0.2760';game_sha256='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454';tests_passed=@('bridge_tests','release_policy_tests');inputs=$inputs}
 [IO.File]::WriteAllText((Join-Path $out 'BUILD.json'),($manifest|ConvertTo-Json -Depth 6),[Text.UTF8Encoding]::new($false))
 Write-Output "Built $out with production tests passed."
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$savedGlobal;$env:ZIG_LOCAL_CACHE_DIR=$savedLocal}
