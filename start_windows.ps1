$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendPython = Join-Path $RootDir "backend\venv\Scripts\python.exe"
$BackendApp = Join-Path $RootDir "backend\app.py"
$FrontendDir = Join-Path $RootDir "frontend"

Write-Host "Starting Flask Backend on http://127.0.0.1:5000 ..." -ForegroundColor Cyan
$backendProc = Start-Process -FilePath $BackendPython -ArgumentList $BackendApp -WorkingDirectory $RootDir -PassThru

Start-Sleep -Seconds 3

Write-Host "Starting React Frontend on http://127.0.0.1:5173 ..." -ForegroundColor Cyan
Set-Location $FrontendDir
try {
    npm run dev
} finally {
    if ($backendProc -and !$backendProc.HasExited) {
        Stop-Process -Id $backendProc.Id -Force
    }
}
