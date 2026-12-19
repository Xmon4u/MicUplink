$ErrorActionPreference='Stop'
python -m PyInstaller --noconfirm --onefile --windowed --icon MicUplink.ico --add-data "MicUplink.ico;." --add-data "mark.png;." --distpath "dist" MicUplink.py *> pack.log
if ($LASTEXITCODE){Get-Content pack.log -Tail 12;throw "Build failed"}

