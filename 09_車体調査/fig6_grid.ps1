# fig6 (dims_fullACSL1500.jpg) に座標グリッドを重ねて拡大 PNG を作る
Add-Type -AssemblyName System.Drawing

$dir = "C:\Users\hirak\Documents\Strata\Workspace\AI-タンク\09_車体調査"
$src = [System.Drawing.Image]::FromFile("$dir\dims_fullACSL1500.jpg")
$w = $src.Width; $h = $src.Height
Write-Host "src ${w}x${h}"

$zoom = 2
$out = New-Object System.Drawing.Bitmap(($w * $zoom), ($h * $zoom))
$g = [System.Drawing.Graphics]::FromImage($out)
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::NearestNeighbor
$g.DrawImage($src, 0, 0, ($w * $zoom), ($h * $zoom))

$minor = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(70, 0, 120, 255), 1)
$major = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(160, 255, 0, 0), 1)
$font = New-Object System.Drawing.Font("Arial", 8)
$brush = [System.Drawing.Brushes]::Red

# 元画像座標で 25px 小、100px 大のグリッド
for ($x = 0; $x -le $w; $x += 25) {
  $pen = if ($x % 100 -eq 0) { $major } else { $minor }
  $g.DrawLine($pen, ($x * $zoom), 0, ($x * $zoom), ($h * $zoom))
}
for ($y = 0; $y -le $h; $y += 25) {
  $pen = if ($y % 100 -eq 0) { $major } else { $minor }
  $g.DrawLine($pen, 0, ($y * $zoom), ($w * $zoom), ($y * $zoom))
}
foreach ($lx in 0..11) {
  foreach ($ly in 0..6) {
    $gx = $lx * 100; $gy = $ly * 100
    if ($gx -le $w -and $gy -le $h) {
      $g.DrawString("$gx,$gy", $font, $brush, ($gx * $zoom + 2), ($gy * $zoom + 2))
    }
  }
}

# 切り出し: 左ビュー(0..430)、右ビュー(430..1189)。縦は 2 分割
function Save-Crop($bx1, $by1, $bx2, $by2, $name) {
  $cw = ($bx2 - $bx1) * $zoom
  $ch = ($by2 - $by1) * $zoom
  $crop = New-Object System.Drawing.Bitmap($cw, $ch)
  $cg = [System.Drawing.Graphics]::FromImage($crop)
  $cg.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::NearestNeighbor
  $dest = New-Object System.Drawing.Rectangle(0, 0, $cw, $ch)
  $srcrect = New-Object System.Drawing.Rectangle(($bx1 * $zoom), ($by1 * $zoom), $cw, $ch)
  $cg.DrawImage($out, $dest, $srcrect, [System.Drawing.GraphicsUnit]::Pixel)
  $tmp = Join-Path $env:TEMP "$name.png"
  $crop.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
  Move-Item -Force $tmp "$dir\$name.png"
  $cg.Dispose(); $crop.Dispose()
  Write-Host "saved $name ${cw}x${ch}"
}

Save-Crop 0 0 430 340 "fig6_L1"
Save-Crop 0 340 430 677 "fig6_L2"
Save-Crop 430 0 830 677 "fig6_R1"
Save-Crop 830 0 1189 677 "fig6_R2"

$g.Dispose(); $out.Dispose(); $src.Dispose()