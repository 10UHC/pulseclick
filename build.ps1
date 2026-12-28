# Builds dist\PulseClick.exe
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
python -m pip install --upgrade pyinstaller
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python -m PyInstaller --noconfirm --clean --onefile --windowed --name PulseClick --paths . pulseclick\__main__.py
exit $LASTEXITCODE
