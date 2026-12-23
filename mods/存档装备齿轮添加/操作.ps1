param([ValidateSet('prepare','apply','verify')][string]$Action='prepare',[switch]$OpenArmorTwo)
$ErrorActionPreference='Stop'
$modRoot=$PSScriptRoot
$python=(Get-Command python -ErrorAction Stop).Source
$env:PYTHONIOENCODING='utf-8'
switch($Action){
 'prepare' { & $python (Join-Path $modRoot 'tools/prepare.py') }
 'apply' {
   $extraArgs=@()
   if($OpenArmorTwo){$extraArgs+='--open-armor-two'}
   & $python (Join-Path $modRoot 'tools/apply_once.py') --selection (Join-Path $modRoot 'research/SELECTION.json') --apply @extraArgs
 }
 'verify' { & $python (Join-Path $modRoot 'tools/verify_result.py') }
}
if($LASTEXITCODE -ne 0){throw '操作未通过；请保留错误信息，不要重复强制执行。'}
