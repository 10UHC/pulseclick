# Builds dist\PulseClick.exe
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
python -m pip install --upgrade pyinstaller
if ($LASTEXITCODE) { exit $LASTEXITCODE }
# Leave out unused parts of Python to keep the download small.
$exclude = @("ssl", "_ssl", "_hashlib", "lzma", "_lzma", "bz2", "_bz2", "decimal", "_decimal", "_pydecimal", "_zstd", "unicodedata", "socket", "_socket", "select", "pyexpat") | ForEach-Object { "--exclude-module", $_ }
python -m PyInstaller --noconfirm --clean --onefile --windowed --name PulseClick --paths . --icon assets\icon.ico --add-data "assets\icon.ico;assets" @exclude pulseclick\__main__.py
exit $LASTEXITCODE
