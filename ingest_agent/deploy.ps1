cd D:\git\nominalingestapp
git pull

cd ingest_agent

# Activate conda environment
conda activate nominalingestapp

# Find running agent process
$proc = Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "*NominalIngestAgent.py*" }
if ($proc) {
    Write-Host "Gracefully stopping running ingest agent (PID $($proc.Id))..."
    Stop-Process -Id $proc.Id -Force:$false
    # Wait indefinitely for process to exit
    while (Get-Process -Id $proc.Id -ErrorAction SilentlyContinue) {
        Start-Sleep -Seconds 1
    }
}

# Install/update dependencies
pip install --upgrade pip
pip install -r requirements.txt

Start-Sleep -Seconds 5

# Start the ingest agent
Start-Process python NominalIngestAgent.py