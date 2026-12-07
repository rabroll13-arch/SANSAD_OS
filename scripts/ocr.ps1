# Offline text recognition with Windows' own engine. Usage: ocr.ps1 <dir of png> ; writes <png>.json (words with positions)
param([string]$Dir)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
[void][Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics,ContentType=WindowsRuntime]
$m = [System.WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | select -First 1
function Wait-Op($op, $t) { $k = $m.MakeGenericMethod($t).Invoke($null, @($op)); $k.Wait(); $k.Result }
[void][Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]
$eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('en-US'))
foreach ($f in Get-ChildItem $Dir -Filter *.png) {
  $out = $f.FullName + '.json'; if (Test-Path $out) { continue }
  try {
    $sf = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile])
    $st = Wait-Op ($sf.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $dec = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($st)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bmp = Wait-Op ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $r = Wait-Op ($eng.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
    $w = @($r.Lines | % { $_.Words } | % { ,@($_.Text, [int]$_.BoundingRect.X, [int]$_.BoundingRect.Y, [int]$_.BoundingRect.Width, [int]$_.BoundingRect.Height) })
    [IO.File]::WriteAllText($out, (ConvertTo-Json -InputObject @{words=$w} -Depth 4 -Compress), (New-Object Text.UTF8Encoding $false)); $st.Dispose()
  } catch { "ERR $($f.Name) $($_.Exception.Message)" }
}
