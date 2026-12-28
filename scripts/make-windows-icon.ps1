Add-Type -AssemblyName System.Drawing
$size = 256
$bmp = New-Object System.Drawing.Bitmap($size, $size, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.Clear([System.Drawing.Color]::Transparent)
$bg = New-Object System.Drawing.Drawing2D.GraphicsPath
$bg.AddArc(0,0,48,48,180,90); $bg.AddArc(208,0,48,48,270,90); $bg.AddArc(208,208,48,48,0,90); $bg.AddArc(0,208,48,48,90,90); $bg.CloseFigure()
$bgBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(244,247,248))
$g.FillPath($bgBrush,$bg)
$grad = New-Object System.Drawing.Drawing2D.LinearGradientBrush((New-Object System.Drawing.Point(42,38)),(New-Object System.Drawing.Point(208,220)),[System.Drawing.Color]::FromArgb(5,196,103),[System.Drawing.Color]::FromArgb(37,61,148))
$outer = New-Object System.Drawing.Drawing2D.GraphicsPath
$outer.AddLine(58,211,58,61); $outer.AddArc(58,38,30,30,180,90); $outer.AddLine(73,38,132,38); $outer.AddBezier(132,38,163,38,183,53,203,69); $outer.AddLine(176,96,162,83); $outer.AddBezier(162,83,151,73,139,69,122,69); $outer.AddLine(78,69,78,196); $outer.AddLine(92,196,92,157); $outer.AddBezier(92,157,80,152,77,143,77,131); $outer.AddLine(77,111,124,111); $outer.AddLine(124,132); $outer.AddBezier(124,132,124,145,115,154,103,157); $outer.AddLine(103,196); $outer.AddLine(103,211); $outer.AddLine(73,211); $outer.CloseFigure()
$g.FillPath($grad,$outer)
$pen = New-Object System.Drawing.Pen($grad,14); $pen.StartCap='Flat'; $pen.EndCap='Flat'
$g.DrawArc($pen,139,98,42,60,300,120)
$g.DrawArc($pen,158,78,70,100,300,120)
$g.DrawArc($pen,178,58,98,140,300,120)
$g.Dispose()
$icoPath = Join-Path $PWD 'windows/src/PataPlug.WiFi/Assets/pataplug.ico'
New-Item -ItemType Directory -Force (Split-Path $icoPath) | Out-Null
# Windows ICO container with a 256x256 PNG image frame.
$pngStream = New-Object System.IO.MemoryStream
$bmp.Save($pngStream, [System.Drawing.Imaging.ImageFormat]::Png)
$pngBytes = $pngStream.ToArray()
$pngStream.Dispose()
$icoStream = [System.IO.File]::Create($icoPath)
$writer = New-Object System.IO.BinaryWriter($icoStream)
$writer.Write([UInt16]0)       # reserved
$writer.Write([UInt16]1)       # icon resource
$writer.Write([UInt16]1)       # image count
$writer.Write([Byte]0)         # 256px width
$writer.Write([Byte]0)         # 256px height
$writer.Write([Byte]0)         # palette
$writer.Write([Byte]0)         # reserved
$writer.Write([UInt16]1)       # color planes
$writer.Write([UInt16]32)      # bits per pixel
$writer.Write([UInt32]$pngBytes.Length)
$writer.Write([UInt32]22)      # image data offset
$writer.Write($pngBytes)
$writer.Dispose()
$icoStream.Dispose()
$bmp.Dispose()
Write-Host "Generated PataPlug app icon: $icoPath"
