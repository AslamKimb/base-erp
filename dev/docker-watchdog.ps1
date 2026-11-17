# Docker watchdog: keeps the base-erp stack alive across Docker Desktop deaths.
#
# Today's session lost ~10 minutes to each of ~12 Docker Desktop deaths. The
# engine dies without an event-log record (known WSL2 classes: standby-resume
# VMBus deadlock microsoft/WSL#41777, DrvFS bind-mount leaks microsoft/WSL#41296),
# so this watcher runs every 2 minutes via Task Scheduler and:
#   1. engine down      -> restart Docker Desktop, wait for the engine
#   2. stack down       -> docker compose up -d
#   3. bind mount broken-> docker compose down + up -d (full recycle)
#   4. site unhealthy   -> wait; report only (no restart churn)
# Healthy runs cost one `docker info` (~1s) and exit.

$ErrorActionPreference = 'Continue'
Set-Location 'D:\Base ERP'
$log = '.local\watchdog.log'
$stamp = { Get-Date -Format 'yyyy-MM-ddTHH:mm:ss' }

function Log($msg) {
	Add-Content -Path $log -Value "$(Invoke-Command -ScriptBlock $stamp) $msg"
	# keep the log small
	if ((Get-Item $log -ErrorAction SilentlyContinue).Length -gt 512KB) {
		Get-Content $log | Select-Object -Last 400 | Set-Content $log
	}
}

function Engine-Alive {
	$null = docker info --format '{{.ServerVersion}}' 2>$null
	return ($LASTEXITCODE -eq 0)
}

function Site-Ready {
	$code = curl.exe -s -o NUL -w '%{http_code}' --max-time 20 http://base-erp.localhost/api/method/ping 2>$null
	return ($code -eq '200')
}

function Stack-Running {
	$state = docker inspect --format '{{.State.Status}} {{.State.Health.Status}}' base-erp-frappe-1 2>$null
	return ($LASTEXITCODE -eq 0 -and $state -match 'running')
}

if (Engine-Alive) {
	if (Stack-Running) {
		if (-not (Site-Ready)) {
			Log 'site not answering yet; sweeping orphaned bench processes'
			# A Docker death orphans `docker compose exec` work inside the container
			# (e.g. a run-tests pre-migrate); an orphaned migrate holds DB locks and
			# keeps the site unresponsive. Orphans have no parent (ppid 0/1); live
			# invocations always have a docker-exec parent, so this cannot kill one.
			docker compose exec -T frappe bash -c 'for p in $(ps -eo pid=,ppid=,args= | awk "(\$2==0 || \$2==1) && /_bench.sh (migrate|run-tests)/ {print \$1}"); do kill -9 $p 2>/dev/null; done; for p in $(ps -eo pid=,ppid=,stat=,args= | awk "\$3 ~ /^D/ && /bench_helper/ {print \$1}"); do kill -9 $p 2>/dev/null; done' 2>$null
			Start-Sleep -Seconds 15
			if (-not (Site-Ready)) { Log 'site still not answering after sweep; no further action' }
		}
		exit 0
	}
	Log 'engine alive but stack down; docker compose up -d'
	docker compose up -d 2>&1 | Out-Null
	# A full Docker restart can leave the D: bind mount broken; if frappe cannot
	# see the workspace, recycle the stack once.
	Start-Sleep -Seconds 20
	$mount = docker compose exec -T frappe bash -c 'test -d /workspace/base-erp/dev && echo ok' 2>$null
	if ($mount -ne 'ok') {
		Log 'bind mount broken; docker compose down + up -d'
		docker compose down 2>&1 | Out-Null
		Start-Sleep -Seconds 5
		docker compose up -d 2>&1 | Out-Null
	}
	exit 0
}

Log 'docker engine down; restarting Docker Desktop'
docker desktop restart 2>&1 | Out-Null
$up = $false
for ($i = 0; $i -lt 60; $i++) {
	Start-Sleep -Seconds 5
	if (Engine-Alive) { $up = $true; break }
}
if (-not $up) { Log 'engine still down after 300s; giving up until next tick'; exit 1 }
Log 'engine back; docker compose up -d'
docker compose up -d 2>&1 | Out-Null
Log 'watchdog recovery complete'
