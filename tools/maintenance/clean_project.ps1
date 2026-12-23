$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..')).TrimEnd('\')
$modsRoot = Join-Path $projectRoot 'mods'
$records = [Collections.Generic.List[object]]::new()
function Assert-ProjectPath([string]$candidate) {
    $resolved = (Resolve-Path -LiteralPath $candidate).Path
    if (-not $resolved.StartsWith($modsRoot + '\', [StringComparison]::OrdinalIgnoreCase)) { throw "Outside mods: $resolved" }
    $item = Get-Item -LiteralPath $resolved -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Reparse point: $resolved" }
    return $resolved
}
$directories = [Collections.Generic.List[string]]::new()
foreach ($mod in Get-ChildItem -LiteralPath $modsRoot -Directory) {
    foreach ($name in @('zig-global-cache','zig-local-cache')) {
        $candidate = Join-Path $mod.FullName "build/$name"
        if (Test-Path -LiteralPath $candidate) { $directories.Add($candidate) }
    }
}
foreach ($relative in @('冥想功能/build/source-archive-audit-1.0.0','无限生存与风雨项链零冷却/build/source-rebuild-check','取消收武器警惕状态/verification')) {
    $candidate = Join-Path $modsRoot $relative
    if (Test-Path -LiteralPath $candidate) { $directories.Add($candidate) }
}
foreach ($candidate in $directories) {
    $resolved = Assert-ProjectPath $candidate
    $children = @(Get-ChildItem -LiteralPath $resolved -Recurse -Force)
    if (@($children | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }).Count) { throw "Nested reparse point: $resolved" }
    $size = ($children | Where-Object { -not $_.PSIsContainer } | Measure-Object Length -Sum).Sum
    $records.Add([pscustomobject]@{Path=$resolved;Bytes=$size;Reason='Regenerable cache or duplicate source restoration; original archives and verification reports retained'})
    Remove-Item -LiteralPath $resolved -Recurse -Force
}
foreach ($mod in Get-ChildItem -LiteralPath $modsRoot -Directory) {
    $build = Join-Path $mod.FullName 'build'
    if (-not (Test-Path -LiteralPath $build)) { continue }
    foreach ($file in Get-ChildItem -LiteralPath $build -File -Recurse -Force) {
        if ($file.Extension -notin @('.obj','.o','.pdb') -and $file.Name -notlike '*_tests.exe' -and $file.Name -ne 'release_load_host.exe') { continue }
        $resolved = Assert-ProjectPath $file.FullName
        $records.Add([pscustomobject]@{Path=$resolved;Bytes=$file.Length;Reason='Rebuildable object, debug symbols or test executable; source/results retained'})
        Remove-Item -LiteralPath $resolved -Force
    }
}
$out = Join-Path $projectRoot 'tools/maintenance/cleanup-2026-09-12.json'
$records | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $out -Encoding utf8
[pscustomobject]@{RemovedEntries=$records.Count;FreedMiB=[math]::Round(($records | Measure-Object Bytes -Sum).Sum/1MB,1);Manifest=$out} | ConvertTo-Json
