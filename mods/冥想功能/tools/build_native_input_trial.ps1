$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$out=Join-Path $modRoot 'build/native-input-trial'
$zig=Join-Path $modRoot '.venv/Lib/site-packages/ziglang/zig.exe'
$dep=Join-Path $modRoot 'research/third_party/safetyhook-0.6.9'
foreach($game in @(Get-Process -Name CrimsonDesert -ErrorAction SilentlyContinue)) {
    if(@($game.Modules | Where-Object {$_.FileName -eq (Join-Path $out 'NativeInputTrial.dll')}).Count){throw 'Mapped DLL cannot be rebuilt'}
}
$previousGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$previousLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
    New-Item -ItemType Directory -Path $out -Force | Out-Null
    $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache'
    $env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
    & (Join-Path $modRoot '.venv/Scripts/python.exe') (Join-Path $PSScriptRoot 'prepare_native_input_build.py')
    if($LASTEXITCODE -ne 0){throw 'Pinned code generation failed'}
    & $zig cc -std=c11 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis-compile.log')
    if($LASTEXITCODE -ne 0){throw 'Zydis compile failed'}
    & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'safetyhook.obj') *> (Join-Path $out 'hook-compile.log')
    if($LASTEXITCODE -ne 0){throw 'Hook compile failed'}
    foreach($source in @('tests/native_input_tests.cpp','src/native_input_runtime.cpp')) {
        $isRuntime=$source.StartsWith('src/')
        $target=if($isRuntime){'NativeInputTrial.dll'}else{'input_tests.exe'}
        $extra=if($isRuntime){@('-shared','-lbcrypt','-luser32')}else{@()}
        & $zig c++ -std=c++23 -Wall -Wextra -Werror -O2 -g -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $modRoot 'src') (Join-Path $modRoot $source) (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') @extra -o (Join-Path $out $target) *> (Join-Path $out "$target.compile.log")
        if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out "$target.compile.log") -Tail 35;throw 'Compilation failed'}
    }
    & (Join-Path $out 'input_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'tests-results.txt')
    if($LASTEXITCODE -ne 0){throw 'Input tests failed'}
    & $zig c++ -std=c++17 -O2 (Join-Path $modRoot 'tests/native_dll_host.cpp') -o (Join-Path $out 'native_dll_host.exe') *> (Join-Path $out 'host-compile.log')
    if($LASTEXITCODE -ne 0){throw 'Fixture compilation failed'}
    $manifest=@{dll_sha256=(Get-FileHash (Join-Path $out 'NativeInputTrial.dll')).Hash.ToLowerInvariant();fixture_sha256=(Get-FileHash (Join-Path $out 'native_dll_host.exe')).Hash.ToLowerInvariant();game_sha256='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454';purpose='one native end-input call on verified game update; original loop and direction exit observation';game_verified=$false}
    [IO.File]::WriteAllText((Join-Path $out 'BUILD.json'),($manifest|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
    if(-not(Test-Path (Join-Path $out 'NativeInputTrial.ini'))){[IO.File]::WriteAllText((Join-Path $out 'NativeInputTrial.ini'),"[Trial]`nEnabled=1`nExecute=0`nRequestSerial=0`n",[Text.Encoding]::ASCII)}
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$previousGlobal;$env:ZIG_LOCAL_CACHE_DIR=$previousLocal}
