$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$out=Join-Path $modRoot 'build/test-0.3.7'
New-Item -ItemType Directory -Path $out,(Join-Path $modRoot 'research/runtime') -Force | Out-Null
$zig=Join-Path (Split-Path -Parent $modRoot) '冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
$oldGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$oldLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache'
 $env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
 $dependency=Join-Path $modRoot 'build/dependency'
 New-Item -ItemType Directory -Path $dependency -Force | Out-Null
 $shared=Join-Path (Split-Path -Parent (Split-Path -Parent $modRoot)) 'tools/patch-coordination/build'
 foreach($name in @('safetyhook.hpp','safetyhook.cpp','process_patch_guard.hpp','Zydis.h','PATCH.json','hook.obj')) { Copy-Item -LiteralPath (Join-Path $shared "standard/$name") -Destination $dependency -Force }
 Copy-Item -LiteralPath (Join-Path $shared 'zydis.obj') -Destination $dependency -Force
 $flags=@('-std=c++23','-O2','-UNDEBUG','-Wall','-Wextra','-Werror','-DZYDIS_STATIC_BUILD','-I',(Join-Path $modRoot 'src'),'-I',$dependency)
 & $zig c++ @flags (Join-Path $modRoot 'tests/policy_tests.cpp') -o (Join-Path $out 'policy_tests.exe') *> (Join-Path $out 'policy-compile.log')
 if($LASTEXITCODE){Get-Content (Join-Path $out 'policy-compile.log') -Tail 25;throw 'Policy compile failed'}
 & (Join-Path $out 'policy_tests.exe') | Tee-Object -FilePath (Join-Path $out 'policy-results.txt')
 if($LASTEXITCODE){throw 'Policy tests failed'}
 & $zig c++ @flags (Join-Path $modRoot 'tests/auto_tests.cpp') -o (Join-Path $out 'auto_tests.exe') *> (Join-Path $out 'auto-compile.log')
 if($LASTEXITCODE){Get-Content (Join-Path $out 'auto-compile.log') -Tail 25;throw 'Auto compile failed'}
 & (Join-Path $out 'auto_tests.exe') | Tee-Object -FilePath (Join-Path $out 'auto-results.txt')
 if($LASTEXITCODE){throw 'Auto tests failed'}
 & $zig c++ @flags (Join-Path $modRoot 'tests/learning_tests.cpp') -o (Join-Path $out 'learning_tests.exe') *> (Join-Path $out 'learning-compile.log')
 if($LASTEXITCODE){Get-Content (Join-Path $out 'learning-compile.log') -Tail 25;throw 'Learning compile failed'}
 & (Join-Path $out 'learning_tests.exe') | Tee-Object -FilePath (Join-Path $out 'learning-results.txt')
 if($LASTEXITCODE){throw 'Learning scope tests failed'}
 & $zig c++ @flags (Join-Path $modRoot 'tests/element_tests.cpp') -o (Join-Path $out 'element_tests.exe') *> (Join-Path $out 'element-compile.log')
 if($LASTEXITCODE){Get-Content (Join-Path $out 'element-compile.log') -Tail 25;throw 'Element compile failed'}
 & (Join-Path $out 'element_tests.exe') | Tee-Object -FilePath (Join-Path $out 'element-results.txt')
 if($LASTEXITCODE){throw 'Element tests failed'}
 & $zig c++ @flags (Join-Path $modRoot 'tests/completion_tests.cpp') -o (Join-Path $out 'completion_tests.exe') *> (Join-Path $out 'completion-compile.log')
 if($LASTEXITCODE){Get-Content (Join-Path $out 'completion-compile.log') -Tail 25;throw 'Completion compile failed'}
 & (Join-Path $out 'completion_tests.exe') | Tee-Object -FilePath (Join-Path $out 'completion-results.txt')
 if($LASTEXITCODE){throw 'Completion tests failed'}
 & $zig c++ @flags -shared (Join-Path $modRoot 'src/runtime.cpp') (Join-Path $dependency 'hook.obj') (Join-Path $dependency 'zydis.obj') -lbcrypt -luser32 -o (Join-Path $out 'JiNeng.asi') *> (Join-Path $out 'runtime-compile.log')
 if($LASTEXITCODE){Get-Content (Join-Path $out 'runtime-compile.log') -Tail 25;throw 'Runtime compile failed'}
 & $zig c++ @flags -municode (Join-Path $modRoot 'tests/load_host.cpp') -o (Join-Path $out 'load_host.exe') *> (Join-Path $out 'host-compile.log')
 if($LASTEXITCODE){Get-Content (Join-Path $out 'host-compile.log') -Tail 25;throw 'Host compile failed'}
 & (Join-Path $out 'load_host.exe') (Join-Path $out 'JiNeng.asi') | Tee-Object -FilePath (Join-Path $out 'host-results.txt')
 if($LASTEXITCODE){throw 'Host rejection failed'}
 Get-FileHash -LiteralPath (Join-Path $out 'JiNeng.asi')
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$oldGlobal;$env:ZIG_LOCAL_CACHE_DIR=$oldLocal}
