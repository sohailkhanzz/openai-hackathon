param(
    [int]$Port = 5173
)
$ErrorActionPreference = 'Stop'
$trialbridgeRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$trialbridgePython = Join-Path $trialbridgeRoot '.venv\Scripts\python.exe'
$trialbridgeWeb = Join-Path $trialbridgeRoot 'web'
$trialbridgeNpm = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $trialbridgeNpm) {
    $trialbridgePortable = Get-ChildItem -LiteralPath (Join-Path $trialbridgeRoot '.trialbridge\tools') -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -like 'node-v24*' } | Select-Object -First 1
    if ($trialbridgePortable) {
        $env:Path = "$($trialbridgePortable.FullName);$env:Path"
        $trialbridgeNpm = Get-Command npm.cmd
    } else {
        throw 'Install a supported Node.js LTS release or use the portable runtime.'
    }
}
if (-not (Test-Path -LiteralPath $trialbridgePython)) { throw 'Create the Python virtual environment and install requirements-web.txt first.' }
$trialbridgeLogDir = Join-Path $trialbridgeRoot '.trialbridge\logs'
[void][IO.Directory]::CreateDirectory($trialbridgeLogDir)
$trialbridgeApiOwned = $null
try {
    try {
        Invoke-RestMethod 'http://127.0.0.1:8000/api/workspace' -TimeoutSec 3 | Out-Null
    } catch {
        $trialbridgeApiOwned = Start-Process -FilePath $trialbridgePython -WorkingDirectory $trialbridgeRoot -WindowStyle Hidden -PassThru `
          -ArgumentList @('-m','uvicorn','src.web.api:app','--host','127.0.0.1','--port','8000') `
          -RedirectStandardOutput (Join-Path $trialbridgeLogDir 'api.stdout.log') `
          -RedirectStandardError (Join-Path $trialbridgeLogDir 'api.stderr.log')
    }
    Push-Location $trialbridgeWeb
    try {
        if (-not (Test-Path -LiteralPath (Join-Path $trialbridgeWeb 'node_modules'))) {
            & $trialbridgeNpm.Source ci --no-fund --no-audit
            if ($LASTEXITCODE) { exit $LASTEXITCODE }
        }
        & $trialbridgeNpm.Source run dev -- --port $Port --strictPort
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
    } finally { Pop-Location }
} finally {
    if ($trialbridgeApiOwned -and -not $trialbridgeApiOwned.HasExited) {
        Stop-Process -Id $trialbridgeApiOwned.Id
    }
}
