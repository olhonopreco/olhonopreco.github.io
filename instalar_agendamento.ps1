# Faz o robo rodar sozinho a cada 2 horas (ele mesmo so posta entre 8h e 22h).
# Rode UMA vez, depois de preencher o config.json:  powershell -ExecutionPolicy Bypass -File instalar_agendamento.ps1
$pasta = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = (Get-Command pythonw -ErrorAction SilentlyContinue).Source
if (-not $py) { $py = (Get-Command python).Source }
$acao = New-ScheduledTaskAction -Execute $py -Argument "`"$pasta\robo_ofertas.py`"" -WorkingDirectory $pasta
$gatilho = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Hours 2)
$opcoes = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries
Register-ScheduledTask -TaskName "RoboOfertas" -Action $acao -Trigger $gatilho -Settings $opcoes -Force | Out-Null
Write-Host "Pronto! O robo vai rodar a cada 2 horas enquanto o PC estiver ligado."
Write-Host "Para desligar: Unregister-ScheduledTask -TaskName RoboOfertas -Confirm:`$false"
