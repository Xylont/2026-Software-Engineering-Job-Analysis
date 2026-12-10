<#
.SYNOPSIS
  Serve this folder on http://localhost:8765 and open dashboard.html.

.DESCRIPTION
  The dashboard loads analysis/output/dashboard_data.json at run time. Browsers refuse that
  read for a page opened straight from disk (file://), so it is served locally instead, with
  Python's built-in web server (the same one serve_dashboard.py and serve_dashboard.sh use).
  Only this computer can reach it. Stop with Ctrl+C.

.EXAMPLE
  .\serve_dashboard.ps1
  .\serve_dashboard.ps1 -Port 9000
  powershell -ExecutionPolicy Bypass -File serve_dashboard.ps1     (if scripts are blocked)
#>
param(
    [int]$Port = 8765,
    [switch]$NoBrowser
)

$Root = $PSScriptRoot
$Data = Join-Path $Root 'analysis\output\dashboard_data.json'
$Url  = "http://localhost:$Port/dashboard.html"

if (-not (Test-Path -LiteralPath $Data -PathType Leaf)) {
    Write-Host "$Data is missing. Run: python analysis\analyze_jobs.py" -ForegroundColor Red
    exit 1
}

# Find a working Python 3 (the Windows Store placeholder named "python" fails this test).
$Python = $null
foreach ($candidate in 'python', 'py', 'python3') {
    if (Get-Command $candidate -ErrorAction SilentlyContinue) {
        & $candidate -c "import http.server" 2>$null
        if ($LASTEXITCODE -eq 0) { $Python = $candidate; break }
    }
}
if (-not $Python) {
    Write-Host 'Python 3 was not found on PATH (tried python, py, python3).' -ForegroundColor Red
    exit 1
}

Write-Host "Serving $Root"
Write-Host "Open $Url  (Ctrl+C to stop)"
if (-not $NoBrowser) { Start-Process $Url }

& $Python -m http.server $Port --bind 127.0.0.1 --directory $Root
