$ErrorActionPreference='Stop'
$projectRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..')).TrimEnd('\')
$records=[Collections.Generic.List[object]]::new()
function Inside([string]$candidate,[switch]$MustExist){
 $absolute=[IO.Path]::GetFullPath($candidate)
 if(-not $absolute.StartsWith($projectRoot+'\',[StringComparison]::OrdinalIgnoreCase)){throw "Outside project: $absolute"}
 if($MustExist){
  $absolute=(Resolve-Path -LiteralPath $absolute).Path
  if(-not $absolute.StartsWith($projectRoot+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Resolved path outside project'}
  if((Get-Item -LiteralPath $absolute -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse point refused'}
 }
 return $absolute
}
foreach($mod in Get-ChildItem -LiteralPath (Join-Path $projectRoot 'mods') -Directory){
 $dist=Join-Path $mod.FullName 'dist'
 if(Test-Path -LiteralPath $dist){
  $history=Inside (Join-Path $dist '历史版本-2760')
  foreach($item in @(Get-ChildItem -LiteralPath $dist -Force)){
   if($item.Name -eq '历史版本-2760' -or $item.Name -like '*-2850-candidate-*' -or $item.Name -eq 'THIRD_PARTY_NOTICES.txt'){continue}
   $source=Inside $item.FullName -MustExist
   if($item.PSIsContainer -and @(Get-ChildItem -LiteralPath $source -Force -Recurse | Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count){throw 'Nested reparse point refused'}
   New-Item -ItemType Directory -Path $history -Force | Out-Null
   $destination=Inside (Join-Path $history $item.Name)
   if(Test-Path -LiteralPath $destination){throw 'History destination exists'}
   Move-Item -LiteralPath $source -Destination $destination
   $records.Add(@{Action='move historical release';Source=$source;Destination=$destination})
  }
 }
}
$cancelled=Inside (Join-Path $projectRoot 'mods/背部盾牌隐藏') -MustExist
if(@(Get-ChildItem -LiteralPath $cancelled -Recurse -Force | Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count){throw 'Nested reparse point refused'}
$archive=Inside (Join-Path $projectRoot 'archive/已取消-背部盾牌隐藏-研究.zip') -MustExist
$manifest=Get-Content -LiteralPath (Join-Path $projectRoot 'archive/已取消-背部盾牌隐藏-校验.json') -Raw | ConvertFrom-Json
if((Get-FileHash -LiteralPath $archive).Hash.ToLowerInvariant() -ne $manifest.archive_sha256){throw 'Archive checksum differs'}
foreach($entry in $manifest.files){
 $source=Inside (Join-Path $cancelled $entry.path) -MustExist
 if((Get-FileHash -LiteralPath $source).Hash.ToLowerInvariant() -ne $entry.sha256){throw "Archived source differs: $source"}
}
Remove-Item -LiteralPath $cancelled -Recurse -Force
$records.Add(@{Action='remove cancelled expanded project after archive verification';Source=$cancelled;Destination=$archive})
foreach($name in @('开启免装弹.cmd','关闭免装弹.cmd')){
 $source=Inside (Join-Path $projectRoot "mods/火枪免装弹/$name") -MustExist
 $history=Inside (Join-Path $projectRoot 'mods/火枪免装弹/research/历史测试入口')
 New-Item -ItemType Directory -Path $history -Force | Out-Null
 $destination=Inside (Join-Path $history $name)
 Move-Item -LiteralPath $source -Destination $destination
 $records.Add(@{Action='remove legacy launcher from main view';Source=$source;Destination=$destination})
}
$records | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'organization-2026-09-12.json') -Encoding utf8
Write-Output 'Four active mods remain; old releases separated and cancelled project archived.'
