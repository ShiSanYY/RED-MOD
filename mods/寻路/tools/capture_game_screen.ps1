param([string]$Name = 'GAME-SCREEN-CLOSED')
if ($Name -notmatch '^[A-Za-z0-9-]+$') { throw 'Invalid screenshot name.' }
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class XunLuScreen {
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr window, out uint pid);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr window, out Rect rectangle);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr window, ref Point point);
  [StructLayout(LayoutKind.Sequential)] public struct Rect { public int Left, Top, Right, Bottom; }
  [StructLayout(LayoutKind.Sequential)] public struct Point { public int X, Y; }
}
'@
$game = Get-Process CrimsonDesert -ErrorAction Stop | Select-Object -First 1
$window = [XunLuScreen]::GetForegroundWindow()
$pidOfWindow = [uint32]0
[void][XunLuScreen]::GetWindowThreadProcessId($window, [ref]$pidOfWindow)
if ($pidOfWindow -ne $game.Id) { throw 'Game is not foreground; no screenshot captured.' }
$rectangle = New-Object XunLuScreen+Rect
if (-not [XunLuScreen]::GetClientRect($window, [ref]$rectangle)) { throw 'No game client rectangle.' }
$origin = New-Object XunLuScreen+Point
if (-not [XunLuScreen]::ClientToScreen($window, [ref]$origin)) { throw 'No game screen origin.' }
$width = $rectangle.Right - $rectangle.Left
$height = $rectangle.Bottom - $rectangle.Top
if ($width -lt 640 -or $height -lt 480 -or $width -gt 10000 -or $height -gt 10000) { throw 'Invalid game size.' }
$bitmap = New-Object System.Drawing.Bitmap($width, $height)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
try {
  $graphics.CopyFromScreen($origin.X, $origin.Y, 0, 0, $bitmap.Size)
  $out = Join-Path (Split-Path $PSScriptRoot -Parent) "research/standalone-2976/$Name.png"
  $bitmap.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
  $preview = New-Object System.Drawing.Bitmap(1280, 720)
  $previewGraphics = [System.Drawing.Graphics]::FromImage($preview)
  try {
    $previewGraphics.DrawImage($bitmap, 0, 0, 1280, 720)
    $preview.Save((Join-Path (Split-Path $PSScriptRoot -Parent) "research/standalone-2976/$Name-PREVIEW.jpg"), [System.Drawing.Imaging.ImageFormat]::Jpeg)
  } finally {
    $previewGraphics.Dispose()
    $preview.Dispose()
  }
  Write-Output ("screen {0}x{1} saved" -f $width, $height)
} finally {
  $graphics.Dispose()
  $bitmap.Dispose()
}
