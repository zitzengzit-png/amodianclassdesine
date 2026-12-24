param([string]$in, [string]$out, [string]$cands, [string]$log)
"start $in" | Out-File -Encoding UTF8 $log
$before = @(Get-Process multisim -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
try {
  $app = New-Object -ComObject MultisimInterface.MultisimApp
  $app.Connect()
  $c = $app.OpenFile($in)
  "opened" | Out-File -Encoding UTF8 -Append $log
  foreach ($line in Get-Content $cands) {
    if (-not $line.Trim()) { continue }
    $f = $line.Split('|')
    # name|section|db|group|family|model
    try {
      $r = $c.ReplaceComponent($f[0], $f[1], [int]$f[2], $f[3], $f[4], $f[5], "")
      ($f[0] + ' <- db' + $f[2] + ' ' + $f[3] + '/' + $f[4] + '/' + $f[5] + ' => [' + $r + ']') | Out-File -Encoding UTF8 -Append $log
    } catch {
      ($f[0] + ' <- db' + $f[2] + ' ' + $f[3] + '/' + $f[4] + '/' + $f[5] + ' => ERR ' + $_.Exception.Message) | Out-File -Encoding UTF8 -Append $log
    }
  }
  $c.SaveAs($out)
  "saved $out" | Out-File -Encoding UTF8 -Append $log
  ($c.EnumComponents(0) -join ', ') | Out-File -Encoding UTF8 -Append $log
  $app.Disconnect()
} catch {
  ("ERR: " + $_.Exception.Message) | Out-File -Encoding UTF8 -Append $log
}
foreach ($i in 1..2) { Get-Process multisim -ErrorAction SilentlyContinue | Where-Object { $before -notcontains $_.Id } | Stop-Process -Force; Start-Sleep 1 }
"done" | Out-File -Encoding UTF8 -Append $log
