param(
    [string]$EntityTextureDir = "$PSScriptRoot\..\resource_pack_4xgzEW18\textures\entity"
)

Add-Type -AssemblyName System.Drawing
$basePath = Join-Path $EntityTextureDir "hot_air_balloon.png"
$maskPath = Join-Path $EntityTextureDir "balloon_dye.png"
$base = [System.Drawing.Bitmap]::FromFile((Resolve-Path $basePath))
$mask = [System.Drawing.Bitmap]::FromFile((Resolve-Path $maskPath))
$colors = @("F9FFFE", "F9801D", "C74EBD", "3AB3DA", "FED83D", "80C71F", "F38BAA", "474F52", "9D9D97", "169C9C", "8932B8", "3C44AA", "835432", "5E7C16", "B02E26", "1D1D21")

try {
    for ($i = 0; $i -lt $colors.Count; $i++) {
        $hex = $colors[$i]
        $tr = [Convert]::ToInt32($hex.Substring(0, 2), 16)
        $tg = [Convert]::ToInt32($hex.Substring(2, 2), 16)
        $tb = [Convert]::ToInt32($hex.Substring(4, 2), 16)
        $output = New-Object System.Drawing.Bitmap($base.Width, $base.Height, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
        try {
            for ($x = 0; $x -lt $base.Width; $x++) {
                for ($y = 0; $y -lt $base.Height; $y++) {
                    $pixel = $base.GetPixel($x, $y)
                    $overlay = $mask.GetPixel($x, $y)
                    if ($overlay.A -gt 0 -and $pixel.A -gt 0) {
                        $luma = ($pixel.R + $pixel.G + $pixel.B) / 765.0
                        $factor = 0.45 + 0.55 * $luma
                        $r = [Math]::Min(255, [Math]::Max(0, [int]($tr * $factor)))
                        $g = [Math]::Min(255, [Math]::Max(0, [int]($tg * $factor)))
                        $b = [Math]::Min(255, [Math]::Max(0, [int]($tb * $factor)))
                        $a = [Math]::Min(255, [int]($pixel.A * ($overlay.A / 255.0)))
                        $output.SetPixel($x, $y, [System.Drawing.Color]::FromArgb($a, $r, $g, $b))
                    } else {
                        $output.SetPixel($x, $y, $pixel)
                    }
                }
            }
            $tempPath = Join-Path $EntityTextureDir ("hot_air_balloon_{0}.tmp.png" -f $i)
            $finalPath = Join-Path $EntityTextureDir ("hot_air_balloon_{0}.png" -f $i)
            $output.Save($tempPath, [System.Drawing.Imaging.ImageFormat]::Png)
            Move-Item -Force $tempPath $finalPath
        } finally {
            $output.Dispose()
        }
    }
} finally {
    $base.Dispose()
    $mask.Dispose()
}
