$ErrorActionPreference = 'Stop'
python -m PyInstaller --clean --noconfirm --onefile --name SportsDashboard --collect-all dash --collect-data plotly --add-data "assets;assets" --add-data "data;data" app.py
if ($LASTEXITCODE) { throw "Build failed" }
& .\dist\SportsDashboard.exe --self-test
if ($LASTEXITCODE) { throw "Dashboard check failed" }
Compress-Archive -Path .\dist\SportsDashboard.exe -DestinationPath .\dist\SportsDashboard.zip -Force
