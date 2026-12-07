# Converts raw .xls to .xlsx copies (macros force-disabled, read-only, no link updates). Originals untouched.
$root = Split-Path $PSScriptRoot -Parent
$out = Join-Path $root 'converted'
$xl = New-Object -ComObject Excel.Application
$xl.Visible = $false; $xl.DisplayAlerts = $false; $xl.AutomationSecurity = 3; $xl.EnableEvents = $false
try {
  foreach ($f in Get-ChildItem (Join-Path $root 'raw') -Recurse -Filter *.xls | Where-Object { $_.Extension -eq '.xls' }) {
    $d = Join-Path $out $f.Directory.Name
    if (-not (Test-Path $d)) { New-Item -ItemType Directory $d | Out-Null }
    $t = Join-Path $d ($f.BaseName + '.xlsx')
    if (Test-Path $t) { continue }
    try { $wb = $xl.Workbooks.Open($f.FullName, 0, $true); $wb.SaveAs($t, 51); $wb.Close($false) }
    catch { "FAILED $($f.FullName): $($_.Exception.Message)" }
  }
} finally { $xl.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($xl) }
"converted total: " + (Get-ChildItem $out -Recurse -Filter *.xlsx).Count
