Add-Type -AssemblyName System.Drawing
$ErrorActionPreference = 'Stop'
$items = @(Get-Content -LiteralPath (Join-Path $PSScriptRoot 'district-index.json') -Raw | ConvertFrom-Json)
$font = [System.Drawing.Font]::new('Segoe UI', 18, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$ink = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(237,229,212))
$card = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(34,42,43))
$label = [System.Drawing.StringFormat]::new()
$label.Alignment = [System.Drawing.StringAlignment]::Center
$label.LineAlignment = [System.Drawing.StringAlignment]::Center
try {
    $cardsPerPage = 12
    for ($start=0; $start -lt $items.Count; $start+=$cardsPerPage) {
        $page = [Math]::Floor($start / $cardsPerPage) + 1
        $count = [Math]::Min($cardsPerPage, $items.Count-$start)
        $rows = [Math]::Ceiling($count/4)
        $canvas = [System.Drawing.Bitmap]::new(1180, (12+294*$rows))
        $g = [System.Drawing.Graphics]::FromImage($canvas)
        try {
            $g.Clear([System.Drawing.Color]::FromArgb(19,24,25))
            $g.InterpolationMode=[System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
            $g.TextRenderingHint=[System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
            for ($i=0; $i -lt $count; $i++) {
                $item=$items[$start+$i]
                $x=12+($i%4)*292
                $y=12+[Math]::Floor($i/4)*294
                $g.FillRectangle($card,$x,$y,280,282)
                $image=[System.Drawing.Image]::FromFile((Join-Path $PSScriptRoot $item.image))
                try {
                    $g.DrawImage($image,[System.Drawing.Rectangle]::new($x+15,$y+1,250,250))
                } finally {
                    $image.Dispose()
                }
                $g.DrawString($item.name,$font,$ink,[System.Drawing.RectangleF]::new($x,$y+244,280,34),$label)
            }
            $canvas.Save((Join-Path $PSScriptRoot "district-review-$page.png"),[System.Drawing.Imaging.ImageFormat]::Png)
        } finally {
            $g.Dispose()
            $canvas.Dispose()
        }
    }
} finally {
    $font.Dispose()
    $label.Dispose()
    $ink.Dispose()
    $card.Dispose()
}

