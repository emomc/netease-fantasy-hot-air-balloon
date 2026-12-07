param(
    [string]$ProjectRoot = "$PSScriptRoot\.."
)

$behaviorItems = Join-Path $ProjectRoot "behavior_pack_Wcy8fx9i\netease_items_beh"
$resourceItems = Join-Path $ProjectRoot "resource_pack_4xgzEW18\netease_items_res"
$itemTextures = Join-Path $ProjectRoot "resource_pack_4xgzEW18\textures\items"

$names = @(
    "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
    "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black"
)
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Write-JsonFile([string]$Path, $Value) {
    $json = $Value | ConvertTo-Json -Depth 10
    [System.IO.File]::WriteAllText($Path, $json + "`n", $utf8NoBom)
}

for ($i = 0; $i -lt $names.Count; $i++) {
    $name = $names[$i]
    $identifier = "emomcemchxrqq:hot_air_balloon_$name"
    $key = "breezy_hot_air_balloon_$name"
    $langKey = "item.$identifier.name"

    $behavior = [ordered]@{
        format_version = "1.10"
        "minecraft:item" = [ordered]@{
            description = [ordered]@{
                identifier = $identifier
                category = "breezy"
            }
            components = [ordered]@{
                "minecraft:display_name" = [ordered]@{ value = $langKey }
                "minecraft:max_stack_size" = 1
                "minecraft:hand_equipped" = $true
            }
        }
    }
    $resource = [ordered]@{
        format_version = "1.10"
        "minecraft:item" = [ordered]@{
            description = [ordered]@{
                identifier = $identifier
                category = "breezy"
            }
            components = [ordered]@{
                "minecraft:icon" = $key
            }
        }
    }
    Write-JsonFile (Join-Path $behaviorItems "hot_air_balloon_$name.json") $behavior
    Write-JsonFile (Join-Path $resourceItems "hot_air_balloon_$name.json") $resource
}

Add-Type -AssemblyName System.Drawing
$basePath = Join-Path $itemTextures "hot_air_balloon.png"
$base = [System.Drawing.Bitmap]::FromFile((Resolve-Path $basePath))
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
                    $max = [Math]::Max($pixel.R, [Math]::Max($pixel.G, $pixel.B))
                    $min = [Math]::Min($pixel.R, [Math]::Min($pixel.G, $pixel.B))
                    $luma = ($pixel.R + $pixel.G + $pixel.B) / 765.0
                    if ($pixel.A -gt 0 -and ($max - $min) -le 36 -and $luma -ge 0.45) {
                        $factor = 0.45 + 0.55 * $luma
                        $r = [Math]::Min(255, [Math]::Max(0, [int]($tr * $factor)))
                        $g = [Math]::Min(255, [Math]::Max(0, [int]($tg * $factor)))
                        $b = [Math]::Min(255, [Math]::Max(0, [int]($tb * $factor)))
                        $output.SetPixel($x, $y, [System.Drawing.Color]::FromArgb($pixel.A, $r, $g, $b))
                    } else {
                        $output.SetPixel($x, $y, $pixel)
                    }
                }
            }
            $name = $names[$i]
            $path = Join-Path $itemTextures "hot_air_balloon_$name.png"
            $output.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
        } finally {
            $output.Dispose()
        }
    }
} finally {
    $base.Dispose()
}
