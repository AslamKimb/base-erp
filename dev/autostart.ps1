# Runs at sign-in: starts Docker Desktop and this stack, then waits until the site
# actually answers. Docker Desktop's own "start when you sign in" setting is off on
# this machine, and `docker compose up` does not exist for containers that were
# never created, so both are handled here.
$ErrorActionPreference = 'Stop'
# A failed `docker info` during engine boot is expected; do not turn native
# stderr into a terminating error before the wait loop can run.
$PSNativeCommandUseErrorActionPreference = $false
$project = Split-Path $PSScriptRoot -Parent
$log = Join-Path $project '.local\autostart.log'
$docker = 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'

function Write-Log([string] $message) {
	"$(Get-Date -Format 's') $message" | Add-Content -Path $log -Encoding utf8
}

try {
	Set-Location $project
	if (-not (Get-Process 'Docker Desktop' -ErrorAction SilentlyContinue)) {
		Write-Log 'docker desktop not running; starting it'
		Start-Process 'C:\Program Files\Docker\Docker\Docker Desktop.exe'
	}
	for ($i = 0; $i -lt 120; $i++) {
		if (& $docker info --format '{{.ServerVersion}}' 2>$null) { break }
		Start-Sleep -Seconds 5
	}
	if (-not (& $docker info --format '{{.ServerVersion}}' 2>$null)) {
		Write-Log 'docker engine did not start within 10 minutes'
		exit 1
	}
	Write-Log 'docker engine up; starting stack'
	# compose writes its progress to stderr; keep that from aborting the script.
	$ErrorActionPreference = 'Continue'
	& $docker compose up -d 2>&1 | Add-Content -Path $log -Encoding utf8
	$ErrorActionPreference = 'Stop'
	for ($i = 0; $i -lt 120; $i++) {
		$code = & curl.exe --silent --max-time 3 --output NUL --write-out '%{http_code}' 'http://base-erp.localhost/' 2>$null
		if ($code -eq '200') {
			Write-Log "site ready after $($i * 5)s"
			exit 0
		}
		Start-Sleep -Seconds 5
	}
	Write-Log 'site not ready after 10 minutes; read docker compose logs frappe'
	exit 1
}
catch {
	Write-Log "error: $($_.Exception.Message)"
	exit 1
}
