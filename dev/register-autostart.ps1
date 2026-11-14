# Registers the sign-in task that starts Docker Desktop and this stack. Idempotent.
$project = Split-Path $PSScriptRoot -Parent
$script = Join-Path $PSScriptRoot 'autostart.ps1'
$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}"' -f $script)
$trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 20) -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName 'BaseERP Autostart' -Action $action -Trigger $trigger -Settings $settings `
	-Description 'Starts Docker Desktop and the Base ERP stack at sign-in, then waits until the site answers.' -Force | Out-Null
Get-ScheduledTask -TaskName 'BaseERP Autostart' | Select-Object TaskName, State
