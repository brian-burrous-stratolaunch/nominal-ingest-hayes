cd D:\git\nominalingestapp
git pull

cd ingest_agent

# Activate conda environment
conda activate nominalingestapp

# Use a temp file to store the last started agent's PID
$pidFile = "$env:TEMP\nominal_ingest_agent.pid"
if (Test-Path $pidFile) {
    $lastPid = (Get-Content $pidFile | Out-String).Trim()
    if ($lastPid -match '^[0-9]+$') {
        $proc = Get-Process -Id $lastPid -ErrorAction SilentlyContinue
        if ($proc) {
            Write-Host "Gracefully stopping running ingest agent (PID $lastPid)..."
            Stop-Process -Id $lastPid -Force:$false
            while (Get-Process -Id $lastPid -ErrorAction SilentlyContinue) {
                Start-Sleep -Seconds 1
            }
        }
    }
    Remove-Item $pidFile -ErrorAction SilentlyContinue
}

# Install/update dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Start the ingest agent and store its PID
$agentProc = Start-Process python NominalIngestAgent.py -WindowStyle Hidden -NoNewWindow:$false -PassThru
if ($agentProc) {
    $agentProc.Id | Out-File $pidFile -Encoding ascii
}