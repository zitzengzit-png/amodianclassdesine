param([string]$ms14, [string]$png)
$app = New-Object -ComObject MultisimInterface.MultisimApp.1
$app.Connect()
$circ = $app.OpenFile($ms14)
$circ.GetCircuitImage(0, $png) | Out-Null
Write-Output ("image saved " + $png)
$app.Disconnect()
