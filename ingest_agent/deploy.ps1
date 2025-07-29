Set-Location D:\git\nominalingestapp
git pull

Set-Location ingest_agent

# Activate conda environment
conda activate nominalingestapp


# Stop the NominalIngestAgent Windows service if running
if (Get-Service -Name "NominalIngestAgent" -ErrorAction SilentlyContinue) {
    Write-Host "Stopping NominalIngestAgent service..."
    Stop-Service -Name "NominalIngestAgent" -Force
    # Wait for the service to stop
    while ((Get-Service -Name "NominalIngestAgent").Status -ne 'Stopped') {
        Start-Sleep -Seconds 1
    }
}

# Install/update dependencies
pip install --upgrade pip
pip install -r requirements.txt


# Build the PyInstaller executable
Write-Host "Building PyInstaller executable..."
pyinstaller --onefile --hidden-import=win32timezone NominalIngestService.py

# Path to the built executable
$exePath = Join-Path $PWD "dist\NominalIngestService.exe"

# Reinstall the service if not present (idempotent)
if (-not (Get-Service -Name "NominalIngestAgent" -ErrorAction SilentlyContinue)) {
    Write-Host "Installing NominalIngestAgent service..."
    & $exePath install
}

# Start the service
Write-Host "Starting NominalIngestAgent service..."
& $exePath start