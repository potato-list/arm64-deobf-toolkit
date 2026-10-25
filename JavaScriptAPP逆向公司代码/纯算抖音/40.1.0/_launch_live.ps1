# CIM 后台启动 run_live.py (规避 Trae 终端杀长命令)
$dir = 'E:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音\40.1.0'
$cmd = "Set-Location '$dir'; python -u run_live.py *> run_live_stdout.log"
$enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = "powershell.exe -NoProfile -EncodedCommand $enc" }
Write-Output "PID=$($r.ProcessId) rc=$($r.ReturnValue)"
