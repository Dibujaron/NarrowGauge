# Saves a PNG of the Railroader window without focusing it (PrintWindow), for what Hostler can't see:
# boot dialogs before mods load, or a game where Hostler isn't running.
#   powershell -File tools/wincap.ps1 [out.png]
param([string]$Out = (Join-Path $env:TEMP "hostler\window.png"))
$src = @'
using System; using System.Runtime.InteropServices; using System.Drawing;
public static class HostlerWinCap {
  [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
  [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] struct RECT { public int L, T, R, B; }
  public static Bitmap Cap(IntPtr h) {
    RECT r; GetClientRect(h, out r);
    var b = new Bitmap(Math.Max(1, r.R - r.L), Math.Max(1, r.B - r.T));
    using (var g = Graphics.FromImage(b)) { var dc = g.GetHdc(); PrintWindow(h, dc, 3); g.ReleaseHdc(dc); }
    return b;
  }
}
'@
Add-Type -TypeDefinition $src -ReferencedAssemblies System.Drawing
$p = Get-Process Railroader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Write-Error "Railroader is not running"; exit 1 }
New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
$bmp = [HostlerWinCap]::Cap($p.MainWindowHandle)
$bmp.Save($Out)
"$Out $($bmp.Width)x$($bmp.Height)"
