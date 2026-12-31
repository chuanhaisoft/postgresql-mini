param(
    [Parameter(Mandatory = $true)]
    [string]$PackageRoot,
    [Parameter(Mandatory = $true)]
    [string]$PsqlExecutable
)

$ErrorActionPreference = "Stop"
$bin = Join-Path $PackageRoot "bin"
$psql = Join-Path $bin "psql.exe"
$data = Join-Path $env:RUNNER_TEMP "postgresql-mini-data-$PID"
$log = Join-Path $env:RUNNER_TEMP "postgresql-mini-server-$PID.log"
$port = 54000 + ($PID % 1000)
$started = $false

function Invoke-Checked([string]$Executable, [string[]]$Arguments) {
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Executable exited with code $LASTEXITCODE"
    }
}

try {
    Copy-Item $PsqlExecutable $psql
    $env:PATH = "$bin;$env:PATH"
    $env:PGSSLMODE = "disable"

    Invoke-Checked (Join-Path $bin "initdb.exe") @(
        "-D", $data, "--username=postgres", "--auth=trust",
        "--encoding=UTF8", "--locale=C", "--no-sync"
    )
    Invoke-Checked (Join-Path $bin "pg_ctl.exe") @(
        "-D", $data, "-l", $log, "-o", "-h 127.0.0.1 -p $port -F", "-w", "start"
    )
    $started = $true

    Invoke-Checked $psql @(
        "-X", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1", "-p", "$port",
        "-U", "postgres", "-d", "postgres", "-c",
        "CREATE TABLE mini_smoke (value text); INSERT INTO mini_smoke VALUES ('utf8-smoke'); SELECT count(*) FROM mini_smoke;"
    )
    $rowCount = & $psql "-X" "-qtAX" "-v" "ON_ERROR_STOP=1" "-h" "127.0.0.1" "-p" "$port" `
        "-U" "postgres" "-d" "postgres" "-c" "SELECT count(*) FROM mini_smoke;"
    if ($LASTEXITCODE -ne 0 -or ($rowCount -join "").Trim() -ne "1") {
        throw "Expected one row in mini_smoke"
    }
    $encoding = & $psql "-X" "-qtAX" "-v" "ON_ERROR_STOP=1" "-h" "127.0.0.1" "-p" "$port" `
        "-U" "postgres" "-d" "postgres" "-c" "SHOW server_encoding;"
    if ($LASTEXITCODE -ne 0) {
        throw "psql failed while checking server_encoding"
    }
    if (($encoding -join "").Trim() -ne "UTF8") {
        throw "Expected UTF8 database encoding, got $encoding"
    }
    $language = & $psql "-X" "-qtAX" "-v" "ON_ERROR_STOP=1" "-h" "127.0.0.1" "-p" "$port" `
        "-U" "postgres" "-d" "postgres" "-c" "SELECT extname FROM pg_extension WHERE extname = 'plpgsql';"
    if ($LASTEXITCODE -ne 0 -or ($language -join "").Trim() -ne "plpgsql") {
        throw "Expected initdb to install plpgsql"
    }
}
finally {
    $stopFailed = $false
    if ($started) {
        & (Join-Path $bin "pg_ctl.exe") "-D" $data "-m" "fast" "-w" "stop"
        if ($LASTEXITCODE -ne 0) {
            $stopFailed = $true
        }
    }
    Remove-Item $psql -Force -ErrorAction SilentlyContinue
    Remove-Item $data -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item $log -Force -ErrorAction SilentlyContinue
    if ($stopFailed) {
        throw "pg_ctl failed to stop the smoke-test server"
    }
}
