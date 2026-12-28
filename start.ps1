# start.ps1: starts my whole TV Tracker (database, API, website) with one command
$root = "C:\Users\rotem\Documents\tv-tracker"
Set-Location $root

# 1) Docker Desktop: open it if it isn't running, then wait until it answers
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Starting Docker Desktop..."
    Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
    do {
        Start-Sleep -Seconds 3
        docker info *> $null
    } until ($LASTEXITCODE -eq 0)
}
Write-Host "Docker is running."

# 2) The database container, then wait until Postgres accepts connections
docker compose up -d
do {
    Start-Sleep -Seconds 2
    docker compose exec db pg_isready -U tv *> $null
} until ($LASTEXITCODE -eq 0)
Write-Host "Database is ready."

# 3) The API in its own window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root'; .\.venv\Scripts\Activate.ps1; uvicorn backend.app.main:app --reload"

# 4) The website in its own window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm run dev"

# 5) Give them a few seconds, then open the site
Start-Sleep -Seconds 6
Start-Process "http://localhost:5173"
Write-Host "All started. Close the two new windows to stop the API and the website."