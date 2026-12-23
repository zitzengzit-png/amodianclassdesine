param([string]$dir)
$app = New-Object -ComObject MultisimInterface.MultisimApp.1
$app.Connect()
foreach ($f in Get-ChildItem -Path $dir -Filter '*.ms14') {
  $path = $f.FullName
  $net = [System.IO.Path]::ChangeExtension($path, '.netlist.txt')
  try {
    $circ = $app.OpenFile($path)
    $c = @($circ.EnumComponents(0))
    $circ.ReportNetlist(1, 0, $net) | Out-Null
    Write-Output ("FILE " + $f.Name + " comps=" + $c.Count)
  } catch {
    Write-Output ("FILE " + $f.Name + " ERR " + $_.Exception.Message)
  }
}
$app.Disconnect()
