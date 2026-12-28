$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

$iconPath = Join-Path $PSScriptRoot '..\windows\src\PataPlug.WiFi\Assets\pataplug.ico'
$assetDir = Join-Path $PSScriptRoot '..\windows\packaging\Assets'
if (-not (Test-Path $iconPath)) { throw "PataPlug icon not found: $iconPath" }
New-Item -ItemType Directory -Force $assetDir | Out-Null

$icon = New-Object System.Drawing.Icon($iconPath, 256, 256)
$source = $icon.ToBitmap()
try {
    $targets = @{
        'StoreLogo.png' = @(50, 50)
        'Square44x44Logo.png' = @(44, 44)
        'Square150x150Logo.png' = @(150, 150)
        'Wide310x150Logo.png' = @(310, 150)
        'SplashScreen.png' = @(620, 300)
    }
    foreach ($entry in $targets.GetEnumerator()) {
        $width, $height = $entry.Value
        $bitmap = New-Object System.Drawing.Bitmap($width, $height, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
        $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
        try {
            $graphics.Clear([System.Drawing.Color]::FromArgb(244,247,248))
            $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
            $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
            $scale = [Math]::Min(($width * 0.78) / $source.Width, ($height * 0.78) / $source.Height)
            $drawWidth = [int]($source.Width * $scale)
            $drawHeight = [int]($source.Height * $scale)
            $x = [int](($width - $drawWidth) / 2)
            $y = [int](($height - $drawHeight) / 2)
            $graphics.DrawImage($source, $x, $y, $drawWidth, $drawHeight)
            $outPath = Join-Path $assetDir $entry.Key
            $bitmap.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
        }
        finally {
            $graphics.Dispose()
            $bitmap.Dispose()
        }
    }
}
finally {
    $source.Dispose()
    $icon.Dispose()
}
Write-Host "Generated MSIX visual assets in $assetDir"
