Set-Location $PSScriptRoot

& .\.venv\Scripts\Activate.ps1

Get-Content .\.env | ForEach-Object {
    $line = $_.Trim()
    if (-not $line -or $line.StartsWith("#")) { return }
    $i = $line.IndexOf("=")
    if ($i -lt 1) { return }
    $name = $line.Substring(0, $i).Trim()
    $value = $line.Substring($i + 1).Trim()
    [System.Environment]::SetEnvironmentVariable($name, $value, "Process")
}

if (-not $env:REFLEX_SECRET_KEY) {
    Write-Host "ERROR: REFLEX_SECRET_KEY missing from .env"
    Read-Host "Press Enter to close"
    exit 1
}

Write-Host ("REFLEX_SECRET_KEY loaded (" + $env:REFLEX_SECRET_KEY.Length + " chars)")
reflex run
