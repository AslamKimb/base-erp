$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
New-Item -ItemType Directory -Force .local | Out-Null
$lock = Get-Content dev\versions.json -Raw | ConvertFrom-Json
$missing = @($lock.images | Where-Object { docker image inspect "$($_.repository)@$($_.manifestDigest)" *> $null; $LASTEXITCODE -ne 0 })
if ($missing.Count -gt 0 -and (Get-PSDrive (Get-Location).Drive.Name).Free -lt 6GB) {
    throw 'Base ERP needs at least 6 GiB free before downloading missing images.'
}
if ((Get-PSDrive (Get-Location).Drive.Name).Free -lt 12GB) {
    throw 'Base ERP needs at least 12 GiB free on the project drive: the bench (~7 GiB) is kept there, not on the Docker system drive.'
}
foreach ($image in $lock.images) {
    $reference = "$($image.repository)@$($image.manifestDigest)"
    $raw = docker image inspect $reference 2>$null
    if ($LASTEXITCODE -ne 0) {
        docker pull --platform linux/amd64 $reference
        if ($LASTEXITCODE -ne 0) { throw "Pinned image pull failed: $($image.name)" }
        $raw = docker image inspect $reference
        if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect pulled image' }
    }
    $actual = @($raw | ConvertFrom-Json)[0]
    if ($actual.Architecture -ne 'amd64' -or $actual.Os -ne 'linux' -or $reference -notin $actual.RepoDigests) {
        throw "Pinned image identity mismatch: $($image.name)"
    }
    docker tag $reference $image.localTag
    if ($LASTEXITCODE -ne 0) { throw "Cannot tag $($image.name)" }
    $tagId = docker image inspect $image.localTag --format '{{.Id}}'
    if ($LASTEXITCODE -ne 0 -or $tagId -ne $actual.Id) { throw 'Local image tag mismatch' }
}
$benchTag = ($lock.images | Where-Object name -eq 'bench').localTag
$runtime = @(docker run --rm --user frappe $benchTag bash -lc 'python3.14 --version && node --version && bench --version')
if ($LASTEXITCODE -ne 0 -or $runtime.Count -lt 3 -or $runtime[0] -notmatch '^Python 3\.14\.' -or $runtime[1] -notmatch '^v24\.') {
    throw 'Bench image runtime verification failed. Inspect the image cache before bootstrap.'
}
$runtime | Write-Output
$envPath = Join-Path (Get-Location) '.env'
if (Test-Path -LiteralPath $envPath) {
    $lines = @(Get-Content -LiteralPath $envPath | Where-Object { $_ -notmatch '^(BENCH|MARIADB|REDIS)_IMAGE=' })
    foreach ($key in 'MARIADB_ROOT_PASSWORD','ERP_ADMIN_PASSWORD') {
        if (@($lines | Where-Object { $_ -match "^$key=.+$" }).Count -ne 1) { throw "Invalid existing credential: $key" }
    }
} else {
    $dbSecret = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(24))
    $adminSecret = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(24))
    $lines = @("MARIADB_ROOT_PASSWORD=$dbSecret", "ERP_ADMIN_PASSWORD=$adminSecret")
}
foreach ($image in $lock.images) { $lines += "$($image.name.ToUpper())_IMAGE=$($image.localTag)" }
[IO.File]::WriteAllLines($envPath, $lines, [Text.UTF8Encoding]::new($false))
Write-Output 'Pinned images verified. Credentials preserved in ignored .env.'
