$ErrorActionPreference = 'Stop'
$tool = Join-Path $PSScriptRoot 'manage.py'
if ($env:PYTHON) { & $env:PYTHON -B -X utf8 $tool install @args }
elseif (Get-Command py -ErrorAction SilentlyContinue) { py -3 -B -X utf8 $tool install @args }
else { python -B -X utf8 $tool install @args }
exit $LASTEXITCODE
